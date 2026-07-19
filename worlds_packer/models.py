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
WorldsPacker 鈥?鏁版嵁妯″瀷瀹氫箟

瀹氫箟 .worlds 浜岃繘鍒舵牸寮忕殑:
  - 鏂囦欢澶撮儴 (WorldsHeader)
  - 鏂囦欢鍏ュ彛 (WorldsEntry)
  - 鍔犲瘑淇℃伅 (WorldsEncryptionInfo)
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
# 鏂囦欢澶撮儴
# ======================================================================
@dataclass
class WorldsHeader:
    """.worlds 鏂囦欢澶撮儴 鈥?鍥哄畾 64 瀛楄妭"""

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
        """浠庡師濮嬪瓧鑺傝В鏋愬ご閮ㄣ€?""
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
        """灏嗗ご閮ㄥ簭鍒楀寲涓?64 瀛楄妭銆?""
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
        """鏍￠獙澶撮儴鍚堟硶鎬с€?""
        if self.magic != WORLDS_MAGIC:
            raise ValueError(
                f"鏃犳晥榄旀暟: {self.magic!r}锛屾湡鏈?{WORLDS_MAGIC!r}"
            )

    @property
    def version(self) -> str:
        return f"{self.version_major}.{self.version_minor}"


# ======================================================================
# 鏂囦欢鍏ュ彛锛堟瘡涓枃浠?鐩綍涓€鏉★級
# ======================================================================
@dataclass
class WorldsEntry:
    """鏂囦欢鍏ュ彛 鈥?鍥哄畾 128 瀛楄妭"""

    entry_type: int = ENTRY_TYPE_FILE               # 1B
    compression: int = COMPRESSION_NONE             # 1B
    encryption: int = ENCRYPTION_NONE               # 1B
    reserved_1: int = 0                             # 1B
    unpacked_size: int = 0                          # 8B, uint64 LE
    packed_size: int = 0                            # 8B, uint64 LE
    offset: int = 0                                 # 8B, uint64 LE 鈥?鏁版嵁鍖哄亸绉?
    checksum: int = 0                               # 8B, uint64 LE 鈥?xxHash / CRC64
    mode: int = 0o644                               # 2B, 鏂囦欢鏉冮檺
    name_length: int = 0                            # 2B, uint16 LE
    name: str = ""                                  # 鍙橀暱锛屾渶澶?64 瀛楄妭 (鍚?\0)
    reserved_2: bytes = field(default_factory=lambda: b"\x00" * 24)  # 24B

    @classmethod
    def from_bytes(cls, data: bytes) -> "WorldsEntry":
        """浠?128 瀛楄妭瑙ｆ瀽鍏ュ彛銆?""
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
        name_bytes = data[40:104]  # 鍥哄畾瀛楁鍏?40 瀛楄妭锛屼箣鍚?64 瀛楄妭涓烘枃浠跺悕
        # 浠?\0 鎴柇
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
        """搴忓垪鍖栦负 128 瀛楄妭銆?""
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
# 鍔犲瘑淇℃伅 (鍐欏湪鏁版嵁鍖哄熬閮?
# ======================================================================
@dataclass
class WorldsEncryptionInfo:
    """鍔犲瘑鍏冧俊鎭?鈥?鍐欏叆鏁版嵁鍖烘湯灏?""

    algorithm: int = 0                              # 1B
    key_salt: bytes = b""                           # 16B
    iv: bytes = b""                                 # 16B (AES) / 12B (ChaCha20)
    auth_tag: bytes = b""                           # 16B (GCM / ChaCha20-Poly1305)
    padding: int = 0                                # 1B

    # 搴忓垪鍖栧悗鐨勬€婚暱搴?
    SERIALIZED_SIZE = 50

    def to_bytes(self) -> bytes:
        """搴忓垪鍖栦负 50 瀛楄妭銆?""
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
        """浠?50 瀛楄妭瑙ｆ瀽銆?""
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
# 杈呭姪鍑芥暟
# ======================================================================
def make_timestamp() -> int:
    """杩斿洖褰撳墠 Unix 鏃堕棿鎴筹紙绾崇绮惧害锛夈€?""
    return time.time_ns()


def compute_checksum(data: bytes) -> int:
    """璁＄畻鏁版嵁鐨?64 浣嶆牎楠屽拰锛堝唴缃?hash + 鎴柇锛夈€?""
    return hash(data) & 0xFFFFFFFFFFFFFFFF

