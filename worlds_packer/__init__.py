"""
WorldsPacker —— Worlds 游戏平台 .worlds 格式文件生产打包加密一站式工具。

提供 CLI 命令行工具，支持：
- 将目录打包为 .worlds 格式
- 解包 .worlds 格式为目录
- 加密 / 解密 .worlds 文件
- 查看 .worlds 文件信息
"""

__version__ = "1.0.0"
__author__ = "WorldsPacker Team"

from .models import WorldsHeader, WorldsEntry, WorldsEncryptionInfo
from .packer import WorldsPacker
from .encrypt import WorldsEncryptor
