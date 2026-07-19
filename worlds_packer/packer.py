"""
WorldsPacker — 核心打包 / 解包引擎

负责：
  - 遍历目录，将所有文件打包为一个 .worlds 文件
  - 从 .worlds 文件中解包还原目录结构
  - 支持压缩 + 加密组合
"""

from __future__ import annotations

import io
import lzma
import os
import struct
import zlib
from pathlib import Path
from typing import BinaryIO, Dict, List, Optional, Set, Tuple

from .constants import (
    COMPRESSION_BZ2,
    COMPRESSION_LZMA,
    COMPRESSION_NONE,
    COMPRESSION_ZLIB,
    DEFAULT_BLOCK_SIZE,
    ENCRYPTION_NONE,
    ENTRY_HEADER_SIZE,
    ENTRY_TYPE_DIRECTORY,
    ENTRY_TYPE_FILE,
    HEADER_SIZE,
)
from .encrypt import WorldsEncryptor
from .models import (
    WorldsEncryptionInfo,
    WorldsEntry,
    WorldsHeader,
    compute_checksum,
    make_timestamp,
)

try:
    import bz2

    HAS_BZ2 = True
except ImportError:
    HAS_BZ2 = False


# ======================================================================
# 压缩 / 解压缩工具
# ======================================================================
def compress_block(data: bytes, algorithm: int) -> bytes:
    """按指定算法压缩数据块。"""
    if algorithm == COMPRESSION_NONE:
        return data
    elif algorithm == COMPRESSION_ZLIB:
        return zlib.compress(data, level=6)
    elif algorithm == COMPRESSION_LZMA:
        return lzma.compress(data, preset=6)
    elif algorithm == COMPRESSION_BZ2:
        if not HAS_BZ2:
            raise RuntimeError("bz2 模块不可用")
        return bz2.compress(data, compresslevel=9)
    else:
        raise ValueError(f"不支持的压缩算法: {algorithm}")


def decompress_block(data: bytes, algorithm: int, unpacked_size: int) -> bytes:
    """解压缩数据块。"""
    if algorithm == COMPRESSION_NONE:
        return data
    elif algorithm == COMPRESSION_ZLIB:
        return zlib.decompress(data)
    elif algorithm == COMPRESSION_LZMA:
        return lzma.decompress(data)
    elif algorithm == COMPRESSION_BZ2:
        if not HAS_BZ2:
            raise RuntimeError("bz2 模块不可用")
        return bz2.decompress(data)
    else:
        raise ValueError(f"不支持的压缩算法: {algorithm}")


# ======================================================================
# WorldsPacker
# ======================================================================
class WorldsPacker:
    """核心打包器。"""

    def __init__(
        self,
        compression: int = COMPRESSION_NONE,
        encryption: int = ENCRYPTION_NONE,
        password: Optional[str] = None,
    ):
        self.compression = compression
        self.encryption = encryption
        self.password = password
        self._encryptor: Optional[WorldsEncryptor] = None

        if password is not None:
            self._encryptor = WorldsEncryptor(password)

    # ==================================================================
    # 打包: 目录 → .worlds
    # ==================================================================
    def pack(self, source_dir: str, output_file: str) -> WorldsHeader:
        """
        将 source_dir 打包为 .worlds 文件。

        返回写入的 WorldsHeader。
        """
        source = Path(source_dir).resolve()
        if not source.is_dir():
            raise NotADirectoryError(f"源路径不是目录: {source_dir}")

        # 1) 收集所有文件入口
        entries: List[WorldsEntry] = []
        file_data_map: Dict[int, bytes] = {}  # index → 原始文件数据
        self._collect_entries(source, source, entries, file_data_map)

        # 2) 初始化加密上下文（整个归档使用同一把密钥）
        if self.encryption != ENCRYPTION_NONE and self._encryptor:
            self._encryptor.setup(self.encryption)

        # 3) 预处理：对每个文件数据执行压缩和加密（仍在内存中）
        total_unpacked = 0
        packed_blocks: List[Optional[bytes]] = []  # 每个文件的打包后数据
        entry_enc_infos: List[Optional[WorldsEncryptionInfo]] = []

        for idx, entry in enumerate(entries):
            if entry.is_directory:
                packed_blocks.append(None)
                entry_enc_infos.append(None)
                continue

            raw_data = file_data_map[idx]
            entry.unpacked_size = len(raw_data)
            total_unpacked += len(raw_data)

            # 压缩
            entry.compression = self.compression
            packed = compress_block(raw_data, self.compression)
            entry.packed_size = len(packed)
            entry.checksum = compute_checksum(raw_data)

            # 加密 (对压缩后数据加密)
            if self.encryption != ENCRYPTION_NONE and self._encryptor:
                packed, enc_info = self._encryptor.encrypt_block(packed)
                entry.encryption = self.encryption
                entry.packed_size = len(packed)
                entry_enc_infos.append(enc_info)
            else:
                entry_enc_infos.append(None)

            packed_blocks.append(packed)

        # 4) 写入文件
        header = WorldsHeader(
            compression=self.compression,
            encryption=self.encryption,
            entry_count=len(entries),
            timestamp=make_timestamp(),
        )

        with open(output_file, "wb") as f:
            # 头部占位，稍后回填
            f.write(header.to_bytes())

            # 入口表
            for entry in entries:
                f.write(entry.to_bytes())

            data_start = f.tell()

            # 写入每个数据块：先写 IV（12 字节），再写密文
            for idx, packed in enumerate(packed_blocks):
                entry = entries[idx]
                enc_info = entry_enc_infos[idx]
                if packed is None:
                    continue
                entry.offset = f.tell()
                if enc_info is not None:
                    # 写入该块的 IV
                    f.write(enc_info.iv)
                f.write(packed)

            data_end = f.tell()

            # 写入全局加密元信息（仅含盐值）
            if self.encryption != ENCRYPTION_NONE and self._encryptor:
                global_info = WorldsEncryptionInfo(
                    algorithm=self.encryption,
                    key_salt=self._encryptor._salt,
                )
                f.write(global_info.to_bytes())

            # 回填头部
            header.total_unpacked_size = total_unpacked
            header.total_packed_size = data_end - data_start
            f.seek(0)
            f.write(header.to_bytes())

            # 回填入口表（offset 字段已更新）
            f.seek(HEADER_SIZE)
            for entry in entries:
                f.write(entry.to_bytes())

        return header

    def _collect_entries(
        self,
        root: Path,
        current: Path,
        entries: List[WorldsEntry],
        file_data_map: Dict[int, bytes],
    ) -> None:
        """递归收集文件入口。"""
        for item in sorted(current.iterdir()):
            rel_path = item.relative_to(root).as_posix()

            if item.is_dir():
                entries.append(
                    WorldsEntry(
                        entry_type=ENTRY_TYPE_DIRECTORY,
                        name=rel_path + "/",
                        mode=item.stat().st_mode & 0o777,
                    )
                )
                self._collect_entries(root, item, entries, file_data_map)

            elif item.is_file():
                data = item.read_bytes()
                entry = WorldsEntry(
                    entry_type=ENTRY_TYPE_FILE,
                    name=rel_path,
                    mode=item.stat().st_mode & 0o777,
                )
                file_data_map[len(entries)] = data
                entries.append(entry)

    # ==================================================================
    # 解包: .worlds → 目录
    # ==================================================================
    def unpack(self, world_file: str, output_dir: str) -> WorldsHeader:
        """
        将 .worlds 文件解包到 output_dir。

        返回读取的 WorldsHeader。
        """
        world_path = Path(world_file).resolve()
        if not world_path.is_file():
            raise FileNotFoundError(f"文件不存在: {world_file}")

        out = Path(output_dir).resolve()
        out.mkdir(parents=True, exist_ok=True)

        with open(world_path, "rb") as f:
            # 1) 读头部
            header_data = f.read(HEADER_SIZE)
            header = WorldsHeader.from_bytes(header_data)
            header.validate()

            # 2) 读入口表
            entries: List[WorldsEntry] = []
            for _ in range(header.entry_count):
                entry_data = f.read(ENTRY_HEADER_SIZE)
                entries.append(WorldsEntry.from_bytes(entry_data))

            # 3) 尝试读尾部加密信息，并建立解密上下文
            if header.encryption != ENCRYPTION_NONE and self._encryptor:
                f.seek(-WorldsEncryptionInfo.SERIALIZED_SIZE, os.SEEK_END)
                enc_raw = f.read(WorldsEncryptionInfo.SERIALIZED_SIZE)
                global_enc_info = WorldsEncryptionInfo.from_bytes(enc_raw)
                self._encryptor.setup_from_info(global_enc_info)

            # 4) 还原每个入口
            for entry in entries:
                target = (out / entry.name).resolve()
                if entry.is_directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                # 确保父目录存在
                target.parent.mkdir(parents=True, exist_ok=True)

                # 读数据：先读 IV（如加密），再读密文
                f.seek(entry.offset)
                iv: Optional[bytes] = None
                if entry.encryption != ENCRYPTION_NONE:
                    iv = f.read(12)
                raw_packed = f.read(entry.packed_size)

                # 解密
                data = raw_packed
                if entry.encryption != ENCRYPTION_NONE and self._encryptor:
                    block_info = WorldsEncryptionInfo(
                        algorithm=entry.encryption,
                        iv=iv or b"",
                    )
                    data = self._encryptor.decrypt_block(data, block_info)

                # 解压缩
                unpacked = decompress_block(
                    data, entry.compression, entry.unpacked_size
                )

                target.write_bytes(unpacked)
                # 还原权限
                target.chmod(entry.mode)

        return header

    # ==================================================================
    # 信息查看
    # ==================================================================
    def info(self, world_file: str) -> dict:
        """读取 .worlds 文件信息，返回字典。"""
        world_path = Path(world_file).resolve()
        if not world_path.is_file():
            raise FileNotFoundError(f"文件不存在: {world_file}")

        with open(world_path, "rb") as f:
            header_data = f.read(HEADER_SIZE)
            header = WorldsHeader.from_bytes(header_data)
            header.validate()

            entries: List[WorldsEntry] = []
            for _ in range(header.entry_count):
                entry_data = f.read(ENTRY_HEADER_SIZE)
                entries.append(WorldsEntry.from_bytes(entry_data))

        from .constants import COMPRESSION_NAMES, ENCRYPTION_NAMES

        file_list = []
        for e in entries:
            file_list.append(
                {
                    "name": e.name,
                    "type": "dir" if e.is_directory else "file",
                    "unpacked_size": e.unpacked_size,
                    "packed_size": e.packed_size,
                    "compression": COMPRESSION_NAMES.get(e.compression, "?"),
                    "encryption": ENCRYPTION_NAMES.get(e.encryption, "?"),
                    "checksum": e.checksum,
                }
            )

        return {
            "file_path": str(world_path),
            "file_size": world_path.stat().st_size,
            "version": header.version,
            "compression": COMPRESSION_NAMES.get(header.compression, "?"),
            "encryption": ENCRYPTION_NAMES.get(header.encryption, "?"),
            "entry_count": header.entry_count,
            "total_unpacked_size": header.total_unpacked_size,
            "total_packed_size": header.total_packed_size,
            "timestamp": header.timestamp,
            "files": file_list,
        }
