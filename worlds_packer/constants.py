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
WorldsPacker 鈥?甯搁噺涓庢牸寮忛瓟鏁板畾涔?
"""

# 鈹€鈹€鈹€ .worlds 鏂囦欢鏍煎紡榄旀暟 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
WORLDS_MAGIC = b"WRLD"  # 4 瀛楄妭鏂囦欢澶存爣璇?

# 鈹€鈹€鈹€ 褰撳墠鐗堟湰鍙?鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
WORLDS_VERSION_MAJOR = 1
WORLDS_VERSION_MINOR = 0

# 鈹€鈹€鈹€ 鍘嬬缉绠楁硶鏍囪瘑 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
COMPRESSION_NONE = 0x00
COMPRESSION_ZLIB = 0x01
COMPRESSION_LZMA = 0x02
COMPRESSION_BZ2 = 0x03

COMPRESSION_NAMES = {
    COMPRESSION_NONE: "none",
    COMPRESSION_ZLIB: "zlib",
    COMPRESSION_LZMA: "lzma",
    COMPRESSION_BZ2: "bz2",
}

# 鈹€鈹€鈹€ 鍔犲瘑绠楁硶鏍囪瘑 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
ENCRYPTION_NONE = 0x00
ENCRYPTION_AES_128 = 0x01
ENCRYPTION_AES_256 = 0x02
ENCRYPTION_CHACHA20 = 0x03

ENCRYPTION_NAMES = {
    ENCRYPTION_NONE: "none",
    ENCRYPTION_AES_128: "aes-128",
    ENCRYPTION_AES_256: "aes-256",
    ENCRYPTION_CHACHA20: "chacha20",
}

# 鈹€鈹€鈹€ 鏂囦欢鍏ュ彛绫诲瀷 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
ENTRY_TYPE_FILE = 0x01
ENTRY_TYPE_DIRECTORY = 0x02
ENTRY_TYPE_SYMLINK = 0x03

# 鈹€鈹€鈹€ 榛樿鍊?鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
DEFAULT_COMPRESSION = COMPRESSION_ZLIB
DEFAULT_ENCRYPTION = ENCRYPTION_AES_256
DEFAULT_BLOCK_SIZE = 1024 * 1024  # 1 MiB 鍧楀ぇ灏?
HEADER_SIZE = 64  # 鍥哄畾澶撮儴闀?
ENTRY_HEADER_SIZE = 128  # 姣忎釜鏂囦欢鍏ュ彛鍥哄畾闀垮害

