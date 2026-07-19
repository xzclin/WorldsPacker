"""WorldsPacker setup — 兼容旧版 pip。"""

from setuptools import find_packages, setup

setup(
    name="worlds-packer",
    version="1.0.0",
    description="Worlds 游戏平台 .worlds 格式文件生产打包加密一站式工具",
    packages=find_packages(include=["worlds_packer", "worlds_packer.*"]),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.0",
        "cryptography>=41.0",
    ],
    extras_require={
        "interactive": ["rich>=13.0"],
    },
    entry_points={
        "console_scripts": [
            "worldspacker=worlds_packer.cli:cli",
        ],
    },
)
