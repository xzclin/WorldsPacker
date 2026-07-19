# Copyright (C) 2026 xzclin
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""
WorldsPacker 鈥?鏍稿績鎵撳寘 / 瑙ｅ寘寮曟搸

璐熻矗锛?
  - 閬嶅巻鐩綍锛屽皢鎵€鏈夋枃浠舵墦鍖呬负涓€涓?.worlds 鏂囦欢
  - 浠?.worlds 鏂囦欢涓В鍖呰繕鍘熺洰褰曠粨鏋?
  - 鏀寔鍘嬬缉 + 鍔犲瘑缁勫悎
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
# 鍘嬬缉 / 瑙ｅ帇缂╁伐鍏?
# ======================================================================
def compress_block(data: bytes, algorithm: int) -> bytes:
    """鎸夋寚瀹氱畻娉曞帇缂╂暟鎹潡銆?""
    if algorithm == COMPRESSION_NONE:
        return data
    elif algorithm == COMPRESSION_ZLIB:
        return zlib.compress(data, level=6)
    elif algorithm == COMPRESSION_LZMA:
        return lzma.compress(data, preset=6)
    elif algorithm == COMPRESSION_BZ2:
        if not HAS_BZ2:
            raise RuntimeError("bz2 妯″潡涓嶅彲鐢?)
        return bz2.compress(data, compresslevel=9)
    else:
        raise ValueError(f"涓嶆敮鎸佺殑鍘嬬缉绠楁硶: {algorithm}")


def decompress_block(data: bytes, algorithm: int, unpacked_size: int) -> bytes:
    """瑙ｅ帇缂╂暟鎹潡銆?""
    if algorithm == COMPRESSION_NONE:
        return data
    elif algorithm == COMPRESSION_ZLIB:
        return zlib.decompress(data)
    elif algorithm == COMPRESSION_LZMA:
        return lzma.decompress(data)
    elif algorithm == COMPRESSION_BZ2:
        if not HAS_BZ2:
            raise RuntimeError("bz2 妯″潡涓嶅彲鐢?)
        return bz2.decompress(data)
    else:
        raise ValueError(f"涓嶆敮鎸佺殑鍘嬬缉绠楁硶: {algorithm}")


# ======================================================================
# WorldsPacker
# ======================================================================
class WorldsPacker:
    """鏍稿績鎵撳寘鍣ㄣ€?""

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
    # 鎵撳寘: 鐩綍 鈫?.worlds
    # ==================================================================
    def pack(self, source_dir: str, output_file: str) -> WorldsHeader:
        """
        灏?source_dir 鎵撳寘涓?.worlds 鏂囦欢銆?

        杩斿洖鍐欏叆鐨?WorldsHeader銆?
        """
        source = Path(source_dir).resolve()
        if not source.is_dir():
            raise NotADirectoryError(f"婧愯矾寰勪笉鏄洰褰? {source_dir}")

        # 1) 鏀堕泦鎵€鏈夋枃浠跺叆鍙?
        entries: List[WorldsEntry] = []
        file_data_map: Dict[int, bytes] = {}  # index 鈫?鍘熷鏂囦欢鏁版嵁
        self._collect_entries(source, source, entries, file_data_map)

        # 2) 鍒濆鍖栧姞瀵嗕笂涓嬫枃锛堟暣涓綊妗ｄ娇鐢ㄥ悓涓€鎶婂瘑閽ワ級
        if self.encryption != ENCRYPTION_NONE and self._encryptor:
            self._encryptor.setup(self.encryption)

        # 3) 棰勫鐞嗭細瀵规瘡涓枃浠舵暟鎹墽琛屽帇缂╁拰鍔犲瘑锛堜粛鍦ㄥ唴瀛樹腑锛?
        total_unpacked = 0
        packed_blocks: List[Optional[bytes]] = []  # 姣忎釜鏂囦欢鐨勬墦鍖呭悗鏁版嵁
        entry_enc_infos: List[Optional[WorldsEncryptionInfo]] = []

        for idx, entry in enumerate(entries):
            if entry.is_directory:
                packed_blocks.append(None)
                entry_enc_infos.append(None)
                continue

            raw_data = file_data_map[idx]
            entry.unpacked_size = len(raw_data)
            total_unpacked += len(raw_data)

            # 鍘嬬缉
            entry.compression = self.compression
            packed = compress_block(raw_data, self.compression)
            entry.packed_size = len(packed)
            entry.checksum = compute_checksum(raw_data)

            # 鍔犲瘑 (瀵瑰帇缂╁悗鏁版嵁鍔犲瘑)
            if self.encryption != ENCRYPTION_NONE and self._encryptor:
                packed, enc_info = self._encryptor.encrypt_block(packed)
                entry.encryption = self.encryption
                entry.packed_size = len(packed)
                entry_enc_infos.append(enc_info)
            else:
                entry_enc_infos.append(None)

            packed_blocks.append(packed)

        # 4) 鍐欏叆鏂囦欢
        header = WorldsHeader(
            compression=self.compression,
            encryption=self.encryption,
            entry_count=len(entries),
            timestamp=make_timestamp(),
        )

        with open(output_file, "wb") as f:
            # 澶撮儴鍗犱綅锛岀◢鍚庡洖濉?
            f.write(header.to_bytes())

            # 鍏ュ彛琛?
            for entry in entries:
                f.write(entry.to_bytes())

            data_start = f.tell()

            # 鍐欏叆姣忎釜鏁版嵁鍧楋細鍏堝啓 IV锛?2 瀛楄妭锛夛紝鍐嶅啓瀵嗘枃
            for idx, packed in enumerate(packed_blocks):
                entry = entries[idx]
                enc_info = entry_enc_infos[idx]
                if packed is None:
                    continue
                entry.offset = f.tell()
                if enc_info is not None:
                    # 鍐欏叆璇ュ潡鐨?IV
                    f.write(enc_info.iv)
                f.write(packed)

            data_end = f.tell()

            # 鍐欏叆鍏ㄥ眬鍔犲瘑鍏冧俊鎭紙浠呭惈鐩愬€硷級
            if self.encryption != ENCRYPTION_NONE and self._encryptor:
                global_info = WorldsEncryptionInfo(
                    algorithm=self.encryption,
                    key_salt=self._encryptor._salt,
                )
                f.write(global_info.to_bytes())

            # 鍥炲～澶撮儴
            header.total_unpacked_size = total_unpacked
            header.total_packed_size = data_end - data_start
            f.seek(0)
            f.write(header.to_bytes())

            # 鍥炲～鍏ュ彛琛紙offset 瀛楁宸叉洿鏂帮級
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
        """閫掑綊鏀堕泦鏂囦欢鍏ュ彛銆?""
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
    # 瑙ｅ寘: .worlds 鈫?鐩綍
    # ==================================================================
    def unpack(self, world_file: str, output_dir: str) -> WorldsHeader:
        """
        灏?.worlds 鏂囦欢瑙ｅ寘鍒?output_dir銆?

        杩斿洖璇诲彇鐨?WorldsHeader銆?
        """
        world_path = Path(world_file).resolve()
        if not world_path.is_file():
            raise FileNotFoundError(f"鏂囦欢涓嶅瓨鍦? {world_file}")

        out = Path(output_dir).resolve()
        out.mkdir(parents=True, exist_ok=True)

        with open(world_path, "rb") as f:
            # 1) 璇诲ご閮?
            header_data = f.read(HEADER_SIZE)
            header = WorldsHeader.from_bytes(header_data)
            header.validate()

            # 2) 璇诲叆鍙ｈ〃
            entries: List[WorldsEntry] = []
            for _ in range(header.entry_count):
                entry_data = f.read(ENTRY_HEADER_SIZE)
                entries.append(WorldsEntry.from_bytes(entry_data))

            # 3) 灏濊瘯璇诲熬閮ㄥ姞瀵嗕俊鎭紝骞跺缓绔嬭В瀵嗕笂涓嬫枃
            if header.encryption != ENCRYPTION_NONE and self._encryptor:
                f.seek(-WorldsEncryptionInfo.SERIALIZED_SIZE, os.SEEK_END)
                enc_raw = f.read(WorldsEncryptionInfo.SERIALIZED_SIZE)
                global_enc_info = WorldsEncryptionInfo.from_bytes(enc_raw)
                self._encryptor.setup_from_info(global_enc_info)

            # 4) 杩樺師姣忎釜鍏ュ彛
            for entry in entries:
                target = (out / entry.name).resolve()
                if entry.is_directory:
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                # 纭繚鐖剁洰褰曞瓨鍦?
                target.parent.mkdir(parents=True, exist_ok=True)

                # 璇绘暟鎹細鍏堣 IV锛堝鍔犲瘑锛夛紝鍐嶈瀵嗘枃
                f.seek(entry.offset)
                iv: Optional[bytes] = None
                if entry.encryption != ENCRYPTION_NONE:
                    iv = f.read(12)
                raw_packed = f.read(entry.packed_size)

                # 瑙ｅ瘑
                data = raw_packed
                if entry.encryption != ENCRYPTION_NONE and self._encryptor:
                    block_info = WorldsEncryptionInfo(
                        algorithm=entry.encryption,
                        iv=iv or b"",
                    )
                    data = self._encryptor.decrypt_block(data, block_info)

                # 瑙ｅ帇缂?
                unpacked = decompress_block(
                    data, entry.compression, entry.unpacked_size
                )

                target.write_bytes(unpacked)
                # 杩樺師鏉冮檺
                target.chmod(entry.mode)

        return header

    # ==================================================================
    # 淇℃伅鏌ョ湅
    # ==================================================================
    def info(self, world_file: str) -> dict:
        """璇诲彇 .worlds 鏂囦欢淇℃伅锛岃繑鍥炲瓧鍏搞€?""
        world_path = Path(world_file).resolve()
        if not world_path.is_file():
            raise FileNotFoundError(f"鏂囦欢涓嶅瓨鍦? {world_file}")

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

