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
WorldsPacker 鈥?CLI 鍛戒护琛屽叆鍙?

鎻愪緵浠ヤ笅瀛愬懡浠?
  pack      灏嗙洰褰曟墦鍖呬负 .worlds 鏂囦欢
  unpack    瑙ｅ寘 .worlds 鏂囦欢鍒扮洰褰?
  encrypt   鍔犲瘑 .worlds 鏂囦欢
  decrypt   瑙ｅ瘑 .worlds 鏂囦欢
  info      鏌ョ湅 .worlds 鏂囦欢淇℃伅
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

# 鈹€鈹€鈹€ 灏濊瘯鍔犺浇浜や簰妯″紡 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
try:
    from .interactive import run_interactive

    HAS_INTERACTIVE = True
except ImportError:
    HAS_INTERACTIVE = False


# 鈹€鈹€鈹€ 鍘嬬缉绠楁硶閫夐」 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
COMPRESSION_OPTIONS = {
    "none": COMPRESSION_NONE,
    "zlib": COMPRESSION_ZLIB,
    "lzma": COMPRESSION_LZMA,
    "bz2": COMPRESSION_BZ2,
}

# 鈹€鈹€鈹€ 鍔犲瘑绠楁硶閫夐」 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
ENCRYPTION_OPTIONS = {
    "none": ENCRYPTION_NONE,
    "aes-128": ENCRYPTION_AES_128,
    "aes-256": ENCRYPTION_AES_256,
    "chacha20": ENCRYPTION_CHACHA20,
}


def _validate_worlds_file(ctx: click.Context, param: click.Parameter, value: str) -> str:
    """鏍￠獙 .worlds 鏂囦欢鎵╁睍鍚嶃€?""
    if not value.endswith(".worlds"):
        raise click.BadParameter("鏂囦欢鎵╁睍鍚嶅繀椤讳负 .worlds", param=param)
    return value


# ======================================================================
# 涓?CLI 缁?
# ======================================================================
@click.group(invoke_without_command=True)
@click.option(
    "-i", "--interactive",
    is_flag=True,
    default=False,
    help="杩涘叆浜や簰寮忓紩瀵兼ā寮?,
)
@click.version_option(version=__version__, prog_name="WorldsPacker")
@click.pass_context
def cli(ctx, interactive):
    """WorldsPacker 鈥?Worlds 娓告垙骞冲彴 .worlds 鏍煎紡鏂囦欢鐢熶骇鎵撳寘鍔犲瘑涓€绔欏紡宸ュ叿銆?

    鐩存帴杩愯锛堜笉鍔犲瓙鍛戒护锛夎嚜鍔ㄨ繘鍏ヤ氦浜掑紡寮曞妯″紡锛屽皬鐧戒篃鑳借交鏉句笂鎵嬨€?
    鍔犲瓙鍛戒护鍙揩閫熸墽琛岋紙閫傚悎楂樻墜锛夈€?
    """
    # 娌℃湁瀛愬懡浠ゆ椂锛岃繘鍏ヤ氦浜掓ā寮?
    if ctx.invoked_subcommand is None:
        if HAS_INTERACTIVE:
            run_interactive()
        else:
            click.echo(
                "浜や簰妯″紡闇€瑕?rich 搴擄紝璇锋墽琛? pip install rich",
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
    help="鍘嬬缉绠楁硶 (榛樿: zlib)",
    show_default=True,
)
@click.option(
    "-e", "--encryption",
    type=click.Choice(list(ENCRYPTION_OPTIONS.keys()), case_sensitive=False),
    default="none",
    help="鍔犲瘑绠楁硶 (榛樿: none)",
    show_default=True,
)
@click.option("-p", "--password", type=str, default=None, help="鍔犲瘑瀵嗙爜")
def pack(source, output, compression, encryption, password):
    """灏?SOURCE 鐩綍鎵撳寘涓?.worlds 鏂囦欢銆?""
    comp_code = COMPRESSION_OPTIONS[compression]
    enc_code = ENCRYPTION_OPTIONS[encryption]

    if enc_code != ENCRYPTION_NONE and not password:
        click.echo("閿欒: 浣跨敤鍔犲瘑鏃跺繀椤绘彁渚?--password 鍙傛暟", err=True)
        sys.exit(1)
    if enc_code == ENCRYPTION_NONE and password:
        click.echo("璀﹀憡: 鎻愪緵浜嗗瘑鐮佷絾鏈惎鐢ㄥ姞瀵?(--encryption none)锛屽瘑鐮佸皢琚拷鐣?, err=True)

    packer = WorldsPacker(compression=comp_code, encryption=enc_code, password=password)
    try:
        header = packer.pack(source, output)
        click.echo(f"鉁?鎵撳寘瀹屾垚: {output}")
        click.echo(f"  路 鍏ュ彛鏁伴噺: {header.entry_count}")
        click.echo(f"  路 鍘熷澶у皬: {_fmt_size(header.total_unpacked_size)}")
        click.echo(f"  路 鎵撳寘澶у皬: {_fmt_size(header.total_packed_size)}")
        ratio = (
            (1 - header.total_packed_size / max(header.total_unpacked_size, 1)) * 100
        )
        click.echo(f"  路 鍘嬬缉鐜? {ratio:.1f}%")
        click.echo(f"  路 鍘嬬缉绠楁硶: {compression}")
        click.echo(f"  路 鍔犲瘑绠楁硶: {encryption}")
    except Exception as e:
        click.echo(f"鉁?鎵撳寘澶辫触: {e}", err=True)
        sys.exit(1)


# ======================================================================
# unpack
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
@click.argument("output_dir", type=click.Path())
@click.option("-p", "--password", type=str, default=None, help="瑙ｅ瘑瀵嗙爜")
def unpack(worlds_file, output_dir, password):
    """灏?.worlds 鏂囦欢瑙ｅ寘鍒?OUTPUT_DIR 鐩綍銆?""
    packer = WorldsPacker(password=password)
    try:
        header = packer.unpack(worlds_file, output_dir)
        click.echo(f"鉁?瑙ｅ寘瀹屾垚: {output_dir}")
        click.echo(f"  路 鍏ュ彛鏁伴噺: {header.entry_count}")
        click.echo(f"  路 鍘熷澶у皬: {_fmt_size(header.total_unpacked_size)}")
        click.echo(f"  路 鎵撳寘澶у皬: {_fmt_size(header.total_packed_size)}")
    except Exception as e:
        click.echo(f"鉁?瑙ｅ寘澶辫触: {e}", err=True)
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
    help="鍔犲瘑绠楁硶 (榛樿: aes-256)",
    show_default=True,
)
@click.option("-p", "--password", type=str, required=True, help="鍔犲瘑瀵嗙爜")
@click.option("-o", "--output", type=click.Path(), default=None, help="杈撳嚭鏂囦欢璺緞锛堥粯璁よ鐩栧師鏂囦欢锛?)
def encrypt(worlds_file, algorithm, password, output):
    """鍔犲瘑宸插瓨鍦ㄧ殑 .worlds 鏂囦欢銆?""
    enc_code = ENCRYPTION_OPTIONS[algorithm]
    output_path = output or worlds_file

    packer = WorldsPacker(encryption=enc_code, password=password)
    try:
        # 鍏堣В鍖呭埌涓存椂鐩綍
        import tempfile
        with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
            header = packer.unpack(worlds_file, tmpdir)
            # 鐢ㄥ姞瀵嗘柟寮忛噸鏂版墦鍖?
            packer2 = WorldsPacker(
                compression=header.compression,
                encryption=enc_code,
                password=password,
            )
            packer2.pack(tmpdir, output_path)

        click.echo(f"鉁?鍔犲瘑瀹屾垚: {output_path}")
        click.echo(f"  路 绠楁硶: {algorithm}")
    except Exception as e:
        click.echo(f"鉁?鍔犲瘑澶辫触: {e}", err=True)
        sys.exit(1)


# ======================================================================
# decrypt
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
@click.option("-p", "--password", type=str, required=True, help="瑙ｅ瘑瀵嗙爜")
@click.option("-o", "--output", type=click.Path(), default=None, help="杈撳嚭鏂囦欢璺緞锛堥粯璁よ鐩栧師鏂囦欢锛?)
def decrypt(worlds_file, password, output):
    """瑙ｅ瘑宸插姞瀵嗙殑 .worlds 鏂囦欢銆?""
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

        click.echo(f"鉁?瑙ｅ瘑瀹屾垚: {output_path}")
    except Exception as e:
        click.echo(f"鉁?瑙ｅ瘑澶辫触: {e}", err=True)
        sys.exit(1)


# ======================================================================
# info
# ======================================================================
@cli.command()
@click.argument("worlds_file", type=click.Path(exists=True, dir_okay=False), callback=_validate_worlds_file)
def info(worlds_file):
    """鏌ョ湅 .worlds 鏂囦欢璇︾粏淇℃伅銆?""
    packer = WorldsPacker()
    try:
        meta = packer.info(worlds_file)
    except Exception as e:
        click.echo(f"鉁?璇诲彇淇℃伅澶辫触: {e}", err=True)
        sys.exit(1)

    click.echo("鈹? * 50)
    click.echo(f"  WorldsPacker 鈥?.worlds 鏂囦欢淇℃伅")
    click.echo("鈹? * 50)
    click.echo(f"  鏂囦欢璺緞:     {meta['file_path']}")
    click.echo(f"  鏂囦欢澶у皬:     {_fmt_size(meta['file_size'])}")
    click.echo(f"  鏍煎紡鐗堟湰:     v{meta['version']}")
    click.echo(f"  鍘嬬缉绠楁硶:     {meta['compression']}")
    click.echo(f"  鍔犲瘑绠楁硶:     {meta['encryption']}")
    click.echo(f"  鍏ュ彛鏁伴噺:     {meta['entry_count']}")
    click.echo(f"  鍘熷鎬诲ぇ灏?   {_fmt_size(meta['total_unpacked_size'])}")
    click.echo(f"  鎵撳寘鎬诲ぇ灏?   {_fmt_size(meta['total_packed_size'])}")
    click.echo(f"  鏃堕棿鎴?       {meta['timestamp']}")
    click.echo("鈹? * 50)

    if meta["files"]:
        click.echo(f"\n  鏂囦欢鍒楄〃:")
        click.echo(f"  {'绫诲瀷':<6} {'鍘嬬缉姣?:<10} {'鍘熷澶у皬':<12} {'鎵撳寘澶у皬':<12} {'鏂囦欢鍚?:<}")
        click.echo(f"  {'-'*4:<6} {'-'*8:<10} {'-'*10:<12} {'-'*10:<12} {'-'*20:<}")
        for f in meta["files"]:
            ftype = "馃搧" if f["type"] == "dir" else "馃搫"
            ratio_str = _fmt_ratio(f["unpacked_size"], f["packed_size"])
            click.echo(
                f"  {ftype:<6} {ratio_str:<10} "
                f"{_fmt_size(f['unpacked_size']):<12} "
                f"{_fmt_size(f['packed_size']):<12} "
                f"{f['name']}"
            )

    click.echo("鈹? * 50)


# ======================================================================
# 杈呭姪宸ュ叿
# ======================================================================
def _fmt_size(size: int) -> str:
    """浜虹被鍙鐨勬枃浠跺ぇ灏忋€?""
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size:.1f} PiB"


def _fmt_ratio(unpacked: int, packed: int) -> str:
    """鏍煎紡鍖栧帇缂╂瘮銆?""
    if unpacked == 0:
        return "   -  "
    ratio = packed / unpacked * 100
    return f"{ratio:.1f}%"


# ======================================================================
# 鍏ュ彛
# ======================================================================
if __name__ == "__main__":
    cli()

