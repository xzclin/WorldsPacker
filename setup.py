"""WorldsPacker setup — 兼容旧版 pip。"""

from setuptools import find_packages, setup

setup(
    name="worlds-packer",
    version="1.0.0",
    description="Worlds \u6e38\u620f\u5e73\u53f0 .worlds \u683c\u5f0f\u6587\u4ef6\u751f\u4ea7\u6253\u5305\u52a0\u5bc6\u4e00\u7ad9\u5f0f\u5de5\u5177",
    long_description_content_type="text/markdown",
    packages=find_packages(include=["worlds_packer", "worlds_packer.*"]),
    python_requires=">=3.10",
    author="xzclin",
    url="https://github.com/xzclin/WorldsPacker",
    license="GPL-3.0-only",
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
    classifiers=[
        "Development Status :: 4 - Beta",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Topic :: Games/Entertainment",
        "Topic :: System :: Archiving :: Packaging",
        "Topic :: Security :: Cryptography",
    ],
)
