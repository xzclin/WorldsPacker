"""
WorldsPacker — CLI 命令行入口

提供以下子命令:
  pack      将目录打包为 .worlds 文件
  unpack    解包 .worlds 文件到目录
  encrypt   加密 .worlds 文件
  decrypt   解密 .worlds 文件
  info      查看 .worlds 文件信息
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import click

from . import __version__
from .constants import (
    COMPRESSION_BZ2,
    COMPRESSION_LZMA,
    COMPRESSION_NONE,
    COMPRESSION_ZLIB,
    DEFAULT_COMPRESSION,
    DEFAULT_ENCRYPTION,
    ENCRYPTION_AES_128,
    ENCRYPTION_AES_256,
    ENCRYPTION_CHACHA20,
    ENCRYPTION_NONE,
)
from .packer import WorldsPacker

# ─── 尝试加载交互模式 ────────────────────────────────────────────────────
try:
    from .interactive import run_interactive

    HAS_INTERACTIVE = True
except ImportError:
    HAS_INTERACTIVE = False


# ─── 压缩算法选项 ────────────────────────────────────────────────────────
COMPRESSION_OPTIONS = {
    "none": COMPRESSION_NONE,
    "zlib": COMPRESSION_ZLIB,
    "lzma": COMPRESSION_LZMA,
    "bz2": COMPRESSION_BZ2,
}

# ─── 加密算法选项 ────────────────────────────────────────────────────────
ENCRYPTION_OPTIONS = {
    "none": ENCRYPTION_NONE,
    "aes-128": ENCRYPTION_AES_128,
    "aes-256": ENCRYPTION_AES_256,
    "chacha20": ENCRYPTION_CHACHA20,
}


def _validate_worlds_file(ctx: click.Context, param: click.Parameter, value: str) -> str:
    """校验 .worlds 文件扩展名。"""
    if not value.endswith(".worlds"):
        raise click.BadParameter("文件扩展名必须为 .worlds", param=param)
    return value


# ======================================================================
# 主 CLI 组
# ======================================================================
@click.group(invoke_without_command=True)
@click.option(
    "-i", "--interactive",
    is_flag=True,
    default=False,
    help="进入交互式引导模式",
)
@click.version_option(version=__version__, prog_name="WorldsPacker")
@click.pass_context
def cli(ctx, interactive):
    """WorldsPacker — Worlds 游戏平台 .worlds 格式文件生产打包加密一站式工具。

    直接运行（不加子命令）自动进入交互式引导模式，小白也能轻松上手。
    加子命令可快速执行（适合高手）。
    """
    # 没有子命令时，进入交互模式
    if ctx.invoked_subcommand is None:
        if HAS_INTERACTIVE:
            run_interactive()
        else:
            click.echo(
                "交互模式需要 rich 库，请执行: pip install rich",
                err=True,
            )
            ctx.exit(1)


# ======================================================================
# pack
# ======================================================================
@cli.command()
@click.argument("source", type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.argument("output", type=click.Path(), callback=_validate_worlds_file)
@click.option(
    "-c", "--compression",
    type=click.Choice(list(COMPRESSION_OPTIONS.keys()), case_sensitive=False),
    default="zlib",
    help="压缩算法 (默认: zlib)",
    show_default=True,
)
@click.option(
    "-e", "--encryption",
    type=click.Choice(list(ENCRYPTION_OPTIONS.keys()), case_sensitive=False),
    default="none",
    help="加密算法 (默认: none)",
    show_default=True,
)
@click.option("-p", "--password", type=str, default=None, help="加密密码")
def pack(source, output, compression, encryption, password):
    """将 SOURCE 目录打包为 .worlds 文件。"""
    comp_code = COMPRESSION_OPTIONS[compression]
    enc_code = ENCRYPTION_OPTIONS[encryption]

    if enc_code != ENCRYPTION_NONE and not password:
        click.echo("错误: 使用加密时必须提供 --password 参数", err=True)
        sys.exit(1)
    if enc_code == ENCRYPTION_NONE and password:
        click.echo("警告: 提供了密码但未启用加密 (--encryption none)，密码将被忽略", err=True)

    packer = WorldsPacker(compression=comp_code, encryption=enc_code, password=password)
    try:
        header = packer.pack(source, output)
        click.echo(f"✓ 打包完成: {output}")
        click.echo(f"  · 入口数量: {header.entry_count}")
        click.echo(f"  · 原始大小: {_fmt_size(header.total_unpacked_size)}")
        click.echo(f"  · 打包大小: {_fmt_size(header.total_packed_size)}")
        ratio = (
            (1 - header.total_packed_size / max(header.total_unpacked_size, 1)) * 100
        )
        click.echo(f"  · 压缩率: {ratio:.1f}%")
        click.echo(f"  · 压缩算法: {compression}")
        click.echo(f"  · 加密算法: {encryption}")
    except Exception as e:
        click.echo(f"✗ 打包失败: {e}", err=True)
        sys.exit(1)


# ======================================================================
# unpack
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
@click.argument("output_dir", type=click.Path())
@click.option("-p", "--password", type=str, default=None, help="解密密码")
def unpack(worlds_file, output_dir, password):
    """将 .worlds 文件解包到 OUTPUT_DIR 目录。"""
    packer = WorldsPacker(password=password)
    try:
        header = packer.unpack(worlds_file, output_dir)
        click.echo(f"✓ 解包完成: {output_dir}")
        click.echo(f"  · 入口数量: {header.entry_count}")
        click.echo(f"  · 原始大小: {_fmt_size(header.total_unpacked_size)}")
        click.echo(f"  · 打包大小: {_fmt_size(header.total_packed_size)}")
    except Exception as e:
        click.echo(f"✗ 解包失败: {e}", err=True)
        sys.exit(1)


# ======================================================================
# encrypt
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
@click.option(
    "-a", "--algorithm",
    type=click.Choice(["aes-128", "aes-256", "chacha20"], case_sensitive=False),
    default="aes-256",
    help="加密算法 (默认: aes-256)",
    show_default=True,
)
@click.option("-p", "--password", type=str, required=True, help="加密密码")
@click.option("-o", "--output", type=click.Path(), default=None, help="输出文件路径（默认覆盖原文件）")
def encrypt(worlds_file, algorithm, password, output):
    """加密已存在的 .worlds 文件。"""
    enc_code = ENCRYPTION_OPTIONS[algorithm]
    output_path = output or worlds_file

    packer = WorldsPacker(encryption=enc_code, password=password)
    try:
        # 先解包到临时目录
        import tempfile
        with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
            header = packer.unpack(worlds_file, tmpdir)
            # 用加密方式重新打包
            packer2 = WorldsPacker(
                compression=header.compression,
                encryption=enc_code,
                password=password,
            )
            packer2.pack(tmpdir, output_path)

        click.echo(f"✓ 加密完成: {output_path}")
        click.echo(f"  · 算法: {algorithm}")
    except Exception as e:
        click.echo(f"✗ 加密失败: {e}", err=True)
        sys.exit(1)


# ======================================================================
# decrypt
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
@click.option("-p", "--password", type=str, required=True, help="解密密码")
@click.option("-o", "--output", type=click.Path(), default=None, help="输出文件路径（默认覆盖原文件）")
def decrypt(worlds_file, password, output):
    """解密已加密的 .worlds 文件。"""
    output_path = output or worlds_file

    packer = WorldsPacker(password=password)
    try:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
            header = packer.unpack(worlds_file, tmpdir)
            packer2 = WorldsPacker(
                compression=header.compression,
                encryption=ENCRYPTION_NONE,
                password=None,
            )
            packer2.pack(tmpdir, output_path)

        click.echo(f"✓ 解密完成: {output_path}")
    except Exception as e:
        click.echo(f"✗ 解密失败: {e}", err=True)
        sys.exit(1)


# ======================================================================
# info
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
def info(worlds_file):
    """查看 .worlds 文件详细信息。"""
    packer = WorldsPacker()
    try:
        meta = packer.info(worlds_file)
    except Exception as e:
        click.echo(f"✗ 读取信息失败: {e}", err=True)
        sys.exit(1)

    click.echo("━" * 50)
    click.echo(f"  WorldsPacker — .worlds 文件信息")
    click.echo("━" * 50)
    click.echo(f"  文件路径:     {meta['file_path']}")
    click.echo(f"  文件大小:     {_fmt_size(meta['file_size'])}")
    click.echo(f"  格式版本:     v{meta['version']}")
    click.echo(f"  压缩算法:     {meta['compression']}")
    click.echo(f"  加密算法:     {meta['encryption']}")
    click.echo(f"  入口数量:     {meta['entry_count']}")
    click.echo(f"  原始总大小:   {_fmt_size(meta['total_unpacked_size'])}")
    click.echo(f"  打包总大小:   {_fmt_size(meta['total_packed_size'])}")
    click.echo(f"  时间戳:       {meta['timestamp']}")
    click.echo("━" * 50)

    if meta["files"]:
        click.echo(f"\n  文件列表:")
        click.echo(f"  {'类型':<6} {'压缩比':<10} {'原始大小':<12} {'打包大小':<12} {'文件名':<}")
        click.echo(f"  {'-'*4:<6} {'-'*8:<10} {'-'*10:<12} {'-'*10:<12} {'-'*20:<}")
        for f in meta["files"]:
            ftype = "📁" if f["type"] == "dir" else "📄"
            ratio_str = _fmt_ratio(f["unpacked_size"], f["packed_size"])
            click.echo(
                f"  {ftype:<6} {ratio_str:<10} "
                f"{_fmt_size(f['unpacked_size']):<12} "
                f"{_fmt_size(f['packed_size']):<12} "
                f"{f['name']}"
            )

    click.echo("━" * 50)


# ======================================================================
# 辅助工具
# ======================================================================
def _fmt_size(size: int) -> str:
    """人类可读的文件大小。"""
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size:.1f} PiB"


def _fmt_ratio(unpacked: int, packed: int) -> str:
    """格式化压缩比。"""
    if unpacked == 0:
        return "   -  "
    ratio = packed / unpacked * 100
    return f"{ratio:.1f}%"


# ======================================================================
# 入口
# ======================================================================
if __name__ == "__main__":
    cli()
