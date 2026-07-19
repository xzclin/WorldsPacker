"""
WorldsPacker — 常量与格式魔数定义
"""

# ─── .worlds 文件格式魔数 ───────────────────────────────────────────────
WORLDS_MAGIC = b"WRLD"  # 4 字节文件头标识

# ─── 当前版本号 ──────────────────────────────────────────────────────────
WORLDS_VERSION_MAJOR = 1
WORLDS_VERSION_MINOR = 0

# ─── 压缩算法标识 ──────────────────────────────────────────────────────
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

# ─── 加密算法标识 ──────────────────────────────────────────────────────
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

# ─── 文件入口类型 ──────────────────────────────────────────────────────
ENTRY_TYPE_FILE = 0x01
ENTRY_TYPE_DIRECTORY = 0x02
ENTRY_TYPE_SYMLINK = 0x03

# ─── 默认值 ────────────────────────────────────────────────────────────
DEFAULT_COMPRESSION = COMPRESSION_ZLIB
DEFAULT_ENCRYPTION = ENCRYPTION_AES_256
DEFAULT_BLOCK_SIZE = 1024 * 1024  # 1 MiB 块大小
HEADER_SIZE = 64  # 固定头部长
ENTRY_HEADER_SIZE = 128  # 每个文件入口固定长度
