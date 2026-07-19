"""
WorldsPacker — 数据模型定义

定义 .worlds 二进制格式的:
  - 文件头部 (WorldsHeader)
  - 文件入口 (WorldsEntry)
  - 加密信息 (WorldsEncryptionInfo)
"""

from __future__ import annotations

import io
import os
import struct
import time
from dataclasses import dataclass, field
from typing import BinaryIO, List, Optional

from .constants import (
    COMPRESSION_NONE,
    ENCRYPTION_NONE,
    ENTRY_HEADER_SIZE,
    ENTRY_TYPE_DIRECTORY,
    ENTRY_TYPE_FILE,
    HEADER_SIZE,
    WORLDS_MAGIC,
    WORLDS_VERSION_MAJOR,
    WORLDS_VERSION_MINOR,
)


# ======================================================================
# 文件头部
# ======================================================================
@dataclass
class WorldsHeader:
    """.worlds 文件头部 — 固定 64 字节"""

    magic: bytes = WORLDS_MAGIC                     # 4B
    version_major: int = WORLDS_VERSION_MAJOR       # 1B
    version_minor: int = WORLDS_VERSION_MINOR       # 1B
    compression: int = COMPRESSION_NONE             # 1B
    encryption: int = ENCRYPTION_NONE               # 1B
    entry_count: int = 0                            # 4B, uint32 LE
    total_unpacked_size: int = 0                    # 8B, uint64 LE
    total_packed_size: int = 0                      # 8B, uint64 LE
    timestamp: int = 0                              # 8B, uint64 LE (Unix ns)
    flags: int = 0                                  # 4B, uint32 LE
    reserved: bytes = field(default_factory=lambda: b"\x00" * 24)  # 24B

    @classmethod
    def from_bytes(cls, data: bytes) -> "WorldsHeader":
        """从原始字节解析头部。"""
        (
            magic,
            ver_maj,
            ver_min,
            comp,
            enc,
            entry_count,
            total_unpacked,
            total_packed,
            ts,
            flags,
        ) = struct.unpack_from("<4sBBBB I QQ Q I", data, 0)
        reserved = data[40:64]
        return cls(
            magic=magic,
            version_major=ver_maj,
            version_minor=ver_min,
            compression=comp,
            encryption=enc,
            entry_count=entry_count,
            total_unpacked_size=total_unpacked,
            total_packed_size=total_packed,
            timestamp=ts,
            flags=flags,
            reserved=reserved,
        )

    def to_bytes(self) -> bytes:
        """将头部序列化为 64 字节。"""
        return struct.pack(
            "<4sBBBB I QQ Q I 24s",
            self.magic,
            self.version_major,
            self.version_minor,
            self.compression,
            self.encryption,
            self.entry_count,
            self.total_unpacked_size,
            self.total_packed_size,
            self.timestamp,
            self.flags,
            self.reserved,
        )

    def validate(self) -> None:
        """校验头部合法性。"""
        if self.magic != WORLDS_MAGIC:
            raise ValueError(
                f"无效魔数: {self.magic!r}，期望 {WORLDS_MAGIC!r}"
            )

    @property
    def version(self) -> str:
        return f"{self.version_major}.{self.version_minor}"


# ======================================================================
# 文件入口（每个文件/目录一条）
# ======================================================================
@dataclass
class WorldsEntry:
    """文件入口 — 固定 128 字节"""

    entry_type: int = ENTRY_TYPE_FILE               # 1B
    compression: int = COMPRESSION_NONE             # 1B
    encryption: int = ENCRYPTION_NONE               # 1B
    reserved_1: int = 0                             # 1B
    unpacked_size: int = 0                          # 8B, uint64 LE
    packed_size: int = 0                            # 8B, uint64 LE
    offset: int = 0                                 # 8B, uint64 LE — 数据区偏移
    checksum: int = 0                               # 8B, uint64 LE — xxHash / CRC64
    mode: int = 0o644                               # 2B, 文件权限
    name_length: int = 0                            # 2B, uint16 LE
    name: str = ""                                  # 变长，最大 64 字节 (含 \0)
    reserved_2: bytes = field(default_factory=lambda: b"\x00" * 24)  # 24B

    @classmethod
    def from_bytes(cls, data: bytes) -> "WorldsEntry":
        """从 128 字节解析入口。"""
        (
            etype,
            comp,
            enc,
            r1,
            unpacked,
            packed,
            offset,
            checksum,
            mode,
            name_len,
        ) = struct.unpack_from("<BBBB QQQQ H H", data, 0)
        name_bytes = data[40:104]  # 固定字段共 40 字节，之后 64 字节为文件名
        # 以 \0 截断
        null_pos = name_bytes.find(b"\x00")
        if null_pos >= 0:
            name = name_bytes[:null_pos].decode("utf-8", errors="replace")
        else:
            name = name_bytes.decode("utf-8", errors="replace").rstrip("\x00")
        reserved_2 = data[104:128]
        return cls(
            entry_type=etype,
            compression=comp,
            encryption=enc,
            reserved_1=r1,
            unpacked_size=unpacked,
            packed_size=packed,
            offset=offset,
            checksum=checksum,
            mode=mode,
            name_length=name_len,
            name=name,
            reserved_2=reserved_2,
        )

    def to_bytes(self) -> bytes:
        """序列化为 128 字节。"""
        name_encoded = self.name.encode("utf-8")[:63]
        name_bytes = name_encoded + b"\x00" * (64 - len(name_encoded))
        return struct.pack(
            "<BBBB QQQQ H H 64s 24s",
            self.entry_type,
            self.compression,
            self.encryption,
            self.reserved_1,
            self.unpacked_size,
            self.packed_size,
            self.offset,
            self.checksum,
            self.mode,
            self.name_length or len(name_encoded),
            name_bytes,
            self.reserved_2,
        )

    @property
    def is_directory(self) -> bool:
        return self.entry_type == ENTRY_TYPE_DIRECTORY

    @property
    def is_file(self) -> bool:
        return self.entry_type == ENTRY_TYPE_FILE


# ======================================================================
# 加密信息 (写在数据区尾部)
# ======================================================================
@dataclass
class WorldsEncryptionInfo:
    """加密元信息 — 写入数据区末尾"""

    algorithm: int = 0                              # 1B
    key_salt: bytes = b""                           # 16B
    iv: bytes = b""                                 # 16B (AES) / 12B (ChaCha20)
    auth_tag: bytes = b""                           # 16B (GCM / ChaCha20-Poly1305)
    padding: int = 0                                # 1B

    # 序列化后的总长度
    SERIALIZED_SIZE = 50

    def to_bytes(self) -> bytes:
        """序列化为 50 字节。"""
        salt = self.key_salt.ljust(16, b"\x00")[:16]
        iv = self.iv.ljust(16, b"\x00")[:16]
        tag = self.auth_tag.ljust(16, b"\x00")[:16]
        return struct.pack(
            "<B 16s 16s 16s B",
            self.algorithm,
            salt,
            iv,
            tag,
            self.padding,
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "WorldsEncryptionInfo":
        """从 50 字节解析。"""
        alg, salt, iv, tag, pad = struct.unpack_from(
            "<B 16s 16s 16s B", data, 0
        )
        return cls(
            algorithm=alg,
            key_salt=salt.rstrip(b"\x00"),
            iv=iv.rstrip(b"\x00"),
            auth_tag=tag.rstrip(b"\x00"),
            padding=pad,
        )


# ======================================================================
# 辅助函数
# ======================================================================
def make_timestamp() -> int:
    """返回当前 Unix 时间戳（纳秒精度）。"""
    return time.time_ns()


def compute_checksum(data: bytes) -> int:
    """计算数据的 64 位校验和（内置 hash + 截断）。"""
    return hash(data) & 0xFFFFFFFFFFFFFFFF
