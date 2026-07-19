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
WorldsPacker 鈥?浜や簰寮?CLI 寮曞妯″紡

涓撲负灏忕櫧璁捐鐨勫偦鐡滃紡鎿嶄綔鐣岄潰锛岀敱 rich 寮哄姏椹卞姩銆?
鐩存帴杩愯 worldspacker 涓嶅姞浠讳綍鍙傛暟鍗冲彲杩涘叆鏈ā寮忋€?
"""

from __future__ import annotations

import os
import sys
import shutil
from pathlib import Path
from typing import Optional

# 鈹€鈹€鈹€ Windows GBK 缂栫爜鍏煎 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
if sys.platform == "win32":
    import io
    for _stream_name in ("stdin", "stdout", "stderr"):
        _stream = getattr(sys, _stream_name, None)
        if _stream is not None and hasattr(_stream, "buffer"):
            setattr(
                sys, _stream_name,
                io.TextIOWrapper(
                    _stream.buffer, encoding="utf-8", errors="replace"
                ),
            )

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text
from rich import box

from . import __version__
from .constants import (
    COMPRESSION_NONE,
    COMPRESSION_ZLIB,
    COMPRESSION_LZMA,
    COMPRESSION_BZ2,
    ENCRYPTION_NONE,
    ENCRYPTION_AES_128,
    ENCRYPTION_AES_256,
    ENCRYPTION_CHACHA20,
)
from .packer import WorldsPacker

console = Console(emoji=False, safe_box=True, highlight=False)


# ======================================================================
# 宸ュ叿鍑芥暟
# ======================================================================
def _fmt_size(size: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size:.1f} PiB"


def _find_worlds_files() -> list[Path]:
    """鎵弿褰撳墠鐩綍涓嬫墍鏈?.worlds 鏂囦欢銆?""
    return sorted(Path.cwd().glob("*.worlds"))


def _find_directories() -> list[Path]:
    """鎵弿褰撳墠鐩綍涓嬫墍鏈夊瓙鐩綍锛堟帓闄ら殣钘忕洰褰曪級銆?""
    return sorted(
        p for p in Path.cwd().iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def _clear_screen():
    """娓呭睆銆?""
    os.system("cls" if os.name == "nt" else "clear")


# ======================================================================
# 娆㈣繋鐣岄潰
# ======================================================================
def show_welcome():
    """鏄剧ず娆㈣繋妯箙銆?""
    _clear_screen()
    welcome = Panel(
        Text.from_markup(
            "[bold cyan][W] WorldsPacker[/] [yellow]v" + __version__ + "[/]\n\n"
            "[white]Worlds 娓告垙骞冲彴 路 .worlds 鏍煎紡鏂囦欢\n"
            "鐢熶骇 路 鎵撳寘 路 鍔犲瘑 路 涓€绔欏紡宸ュ叿[/]\n\n"
            "[dim][!] 杈撳叆鏁板瓧閫夋嫨鍔熻兘锛岄殢鏃惰緭鍏?[bold]q[/] 閫€鍑篬/]"
        ),
        box=box.ROUNDED,
        border_style="cyan",
        padding=(1, 4),
        title="[bold]>> 娆㈣繋浣跨敤[/]",
    )
    console.print(welcome)
    console.print()


# ======================================================================
# 涓昏彍鍗?
# ======================================================================
def show_main_menu() -> str:
    """鏄剧ず涓昏彍鍗曪紝杩斿洖鐢ㄦ埛閫夋嫨銆?""
    worlds_files = _find_worlds_files()
    dirs = _find_directories()

    menu = Table(box=box.SIMPLE, border_style="bright_blue", padding=(0, 2))
    menu.add_column("[bold]缂栧彿[/]", style="yellow", width=6)
    menu.add_column("[bold]鍔熻兘[/]", style="cyan", width=20)
    menu.add_column("[bold]璇存槑[/]", style="white")

    menu.add_row(" 1", "[P]  鎵撳寘", "灏嗘父鎴忕洰褰曟墦鍖呬负 .worlds 鏂囦欢")
    menu.add_row(" 2", "[X]  瑙ｅ寘", "灏?.worlds 鏂囦欢瑙ｅ寘鍒扮洰褰?)
    menu.add_row(" 3", "[E]  鍔犲瘑", "鍔犲瘑宸叉湁鐨?.worlds 鏂囦欢")
    menu.add_row(" 4", "[D]  瑙ｅ瘑", "瑙ｅ瘑宸叉湁鐨?.worlds 鏂囦欢")
    menu.add_row(" 5", "[i]  鏌ョ湅淇℃伅", "鏌ョ湅 .worlds 鏂囦欢鐨勮缁嗕俊鎭?)
    menu.add_row("", "", "")
    menu.add_row(" q", "[red]閫€鍑篬/]", "閫€鍑虹▼搴?)

    console.print(Panel(menu, title="[bold][M] 涓昏彍鍗昜/]", border_style="bright_blue"))

    # 濡傛灉褰撳墠鐩綍鏈?.worlds 鏂囦欢锛屾彁绀?
    if worlds_files:
        console.print(
            f"\n[dim][*] 褰撳墠鐩綍鍙戠幇 [yellow]{len(worlds_files)}[/] 涓?.worlds 鏂囦欢[/]"
        )
    if dirs:
        console.print(f"[dim][D] 褰撳墠鐩綍鏈?[yellow]{len(dirs)}[/] 涓瓙鐩綍[/]")

    console.print()
    return Prompt.ask("[bold]-> 璇烽€夋嫨鎿嶄綔[/]", default="1")


# ======================================================================
# 姝ラ寮曞锛氶€夋嫨鐩綍 / 鏂囦欢
# ======================================================================
def _pick_directory(prompt_text: str = "璇烽€夋嫨瑕佹墦鍖呯殑鐩綍") -> Optional[Path]:
    """璁╃敤鎴蜂粠褰撳墠鐩綍鐨勫瓙鐩綍涓€夋嫨锛屾垨鎵嬪姩杈撳叆璺緞銆?""
    dirs = _find_directories()

    console.print(f"\n[bold]{prompt_text}[/]")

    if dirs:
        table = Table(box=box.SIMPLE, border_style="green")
        table.add_column("缂栧彿", style="yellow", width=6)
        table.add_column("鐩綍鍚?, style="cyan")
        table.add_column("澶у皬", justify="right")
        for i, d in enumerate(dirs, 1):
            # 浼扮畻鐩綍澶у皬
            total_size = sum(
                f.stat().st_size for f in d.rglob("*") if f.is_file()
            )
            table.add_row(str(i), d.name, _fmt_size(total_size))
        console.print(table)
        console.print("[dim]涔熷彲浠ョ洿鎺ヨ緭鍏ヨ矾寰刐/]")

    choice = Prompt.ask(
        "[bold]-> 杈撳叆缂栧彿鎴栬矾寰刐/]",
        default="1" if dirs else "",
    )

    # 灏濊瘯鍖归厤缂栧彿
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(dirs):
            return dirs[idx]

    # 浣滀负璺緞澶勭悊
    p = Path(choice).resolve()
    if p.is_dir():
        return p
    console.print(f"[red]x 璺緞涓嶅瓨鍦ㄦ垨涓嶆槸鐩綍: {choice}[/]")
    return None


def _pick_worlds_file(
    prompt_text: str = "璇烽€夋嫨 .worlds 鏂囦欢",
    must_exist: bool = True,
) -> Optional[Path]:
    """璁╃敤鎴蜂粠褰撳墠鐩綍鐨?.worlds 鏂囦欢涓€夋嫨锛屾垨鎵嬪姩杈撳叆璺緞銆?""
    files = _find_worlds_files()

    console.print(f"\n[bold]{prompt_text}[/]")

    if files:
        table = Table(box=box.SIMPLE, border_style="green")
        table.add_column("缂栧彿", style="yellow", width=6)
        table.add_column("鏂囦欢鍚?, style="cyan")
        table.add_column("澶у皬", justify="right")
        for i, f in enumerate(files, 1):
            table.add_row(str(i), f.name, _fmt_size(f.stat().st_size))
        console.print(table)
        console.print("[dim]涔熷彲浠ョ洿鎺ヨ緭鍏ヨ矾寰刐/]")

    choice = Prompt.ask(
        "[bold]-> 杈撳叆缂栧彿鎴栬矾寰刐/]",
        default="1" if files else "",
    )

    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(files):
            return files[idx]

    p = Path(choice).resolve()
    if must_exist and not p.is_file():
        console.print(f"[red]x 鏂囦欢涓嶅瓨鍦? {choice}[/]")
        return None
    if not p.name.endswith(".worlds"):
        console.print("[red]x 鏂囦欢鎵╁睍鍚嶅繀椤讳负 .worlds[/]")
        return None
    return p


def _pick_output_path(default_name: str = "output.worlds") -> Path:
    """璁╃敤鎴疯緭鍏ヨ緭鍑鸿矾寰勩€?""
    console.print(f"\n[bold][-] 璇锋寚瀹氳緭鍑烘枃浠惰矾寰刐/]")
    path = Prompt.ask(
        "[bold]-> 璺緞[/]",
        default=default_name,
    )
    p = Path(path).resolve()
    if p.exists():
        if not Confirm.ask(f"[yellow][!] 鏂囦欢宸插瓨鍦? {p.name}锛屾槸鍚﹁鐩栵紵[/]"):
            return _pick_output_path(default_name)
    return p


def _pick_compression() -> int:
    """璁╃敤鎴烽€夋嫨鍘嬬缉绠楁硶銆?""
    console.print(f"\n[bold][P] 閫夋嫨鍘嬬缉绠楁硶[/]")
    table = Table(box=box.SIMPLE, border_style="green")
    table.add_column("缂栧彿", style="yellow", width=6)
    table.add_column("绠楁硶", style="cyan", width=12)
    table.add_column("璇存槑", style="white")
    table.add_row("1", "none", "涓嶅帇缂╋紙閫熷害蹇紝浣撶Н澶э級")
    table.add_row("2", "zlib  [*]", "鍧囪　鍘嬬缉锛岄€熷害涓庝綋绉吋椤?[green]* 鎺ㄨ崘[/]")
    table.add_row("3", "lzma", "楂樺帇缂╂瘮锛岄€熷害杈冩參")
    table.add_row("4", "bz2", "杈冮珮鍘嬬缉姣旓紝閫熷害涓€鑸?)
    console.print(table)

    choices = {
        "1": COMPRESSION_NONE,
        "2": COMPRESSION_ZLIB,
        "3": COMPRESSION_LZMA,
        "4": COMPRESSION_BZ2,
    }
    choice = Prompt.ask("[bold]-> 璇烽€夋嫨[/]", default="2")
    return choices.get(choice.strip(), COMPRESSION_ZLIB)


def _pick_encryption() -> tuple[int, Optional[str]]:
    """璁╃敤鎴烽€夋嫨鍔犲瘑绠楁硶鍜屽瘑鐮併€?""
    console.print(f"\n[bold][E] 閫夋嫨鍔犲瘑绠楁硶[/]")
    table = Table(box=box.SIMPLE, border_style="green")
    table.add_column("缂栧彿", style="yellow", width=6)
    table.add_column("绠楁硶", style="cyan", width=16)
    table.add_column("璇存槑", style="white")
    table.add_row("1", "none", "涓嶅姞瀵?)
    table.add_row("2", "aes-128  [*]", "AES-128-GCM 鍔犲瘑 [green]* 鎺ㄨ崘[/]")
    table.add_row("3", "aes-256", "AES-256-GCM 鍔犲瘑锛堟洿楂樺畨鍏ㄦ€э級")
    table.add_row("4", "chacha20", "ChaCha20-Poly1305 鍔犲瘑")
    console.print(table)

    choice = Prompt.ask("[bold]-> 璇烽€夋嫨[/]", default="1")
    enc_map = {
        "1": ENCRYPTION_NONE,
        "2": ENCRYPTION_AES_128,
        "3": ENCRYPTION_AES_256,
        "4": ENCRYPTION_CHACHA20,
    }
    enc_code = enc_map.get(choice, ENCRYPTION_NONE)

    if enc_code == ENCRYPTION_NONE:
        return enc_code, None

    console.print()
    password = Prompt.ask("[bold][*] 璇疯緭鍏ュ姞瀵嗗瘑鐮乕/]", password=True)
    password2 = Prompt.ask("[bold][*] 璇峰啀娆¤緭鍏ュ瘑鐮佺‘璁/]", password=True)

    if password != password2:
        console.print("[red]x 涓ゆ瀵嗙爜涓嶄竴鑷达紝璇烽噸鏂拌缃甗/]")
        return _pick_encryption()

    if not password:
        console.print("[red]x 瀵嗙爜涓嶈兘涓虹┖[/]")
        return _pick_encryption()

    return enc_code, password


def _pick_password(prompt_text: str = "[*] 璇疯緭鍏ヨВ瀵嗗瘑鐮?) -> Optional[str]:
    """璁╃敤鎴疯緭鍏ュ瘑鐮侊紙瑙ｅ瘑鐢級銆?""
    password = Prompt.ask(f"[bold]{prompt_text}[/]", password=True)
    return password if password else None


# ======================================================================
# 杩涘害鎸囩ず鍣?
# ======================================================================
def _run_with_spinner(message: str, func, *args, **kwargs):
    """鍦?spinner 鍔ㄧ敾涓墽琛屽嚱鏁般€?""
    with Progress(
        SpinnerColumn(spinner_name="dots"),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=False,
    ) as progress:
        task = progress.add_task(f"[cyan]{message}...", total=None)
        try:
            result = func(*args, **kwargs)
            progress.update(task, description=f"[green]v {message} 瀹屾垚[/]")
            return result
        except Exception as e:
            progress.update(task, description=f"[red]x {message} 澶辫触[/]")
            raise e


# ======================================================================
# 鍚勫姛鑳藉紩瀵兼祦绋?
# ======================================================================

# 鈹€鈹€鈹€ 1. 鎵撳寘 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
def guided_pack():
    """寮曞寮忔墦鍖呮祦绋嬨€?""
    show_welcome()
    console.print(
        Panel(
            "[bold][P] 鎵撳寘鍚戝[/]\n\n"
            "鏈悜瀵煎皢甯︿綘瀹屾垚浠ヤ笅姝ラ锛歕n"
            "  [1] 閫夋嫨瑕佹墦鍖呯殑娓告垙鐩綍\n"
            "  [2] 閫夋嫨鍘嬬缉绠楁硶\n"
            "  [3] 閫夋嫨鍔犲瘑鏂瑰紡\n"
            "  [4] 纭骞舵墽琛孿n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    # 姝ラ 1锛氶€夋嫨婧愮洰褰?
    source = _pick_directory("[D] 姝ラ 1/4锛氶€夋嫨瑕佹墦鍖呯殑娓告垙鐩綍")
    if not source:
        return

    # 姝ラ 2锛氶€夋嫨杈撳嚭璺緞
    output = _pick_output_path(f"{source.name}.worlds")

    # 姝ラ 3锛氶€夋嫨鍘嬬缉
    compression = _pick_compression()

    # 姝ラ 4锛氶€夋嫨鍔犲瘑
    encryption, password = _pick_encryption()

    # 纭鎽樿
    console.print()
    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("椤圭洰", style="yellow", width=16)
    summary.add_column("鍊?, style="white")
    summary.add_row("[bold]鎿嶄綔[/]", "[P] 鎵撳寘")
    summary.add_row("[bold]婧愮洰褰昜/]", str(source))
    summary.add_row("[bold]杈撳嚭鏂囦欢[/]", str(output))
    summary.add_row("[bold]鍘嬬缉[/]", ["none", "zlib", "lzma", "bz2"][compression])
    summary.add_row(
        "[bold]鍔犲瘑[/]",
        ["none", "aes-128", "aes-256", "chacha20"][encryption]
        + (" [dim](宸茶缃瘑鐮?[/]" if password else ""),
    )
    console.print(Panel(summary, title="[bold][i] 鎿嶄綔纭[/]"))

    if not Confirm.ask("[bold]>> 纭鎵ц锛焄/]", default=True):
        console.print("[yellow]宸插彇娑圼/]")
        return

    # 鎵ц
    try:
        packer = WorldsPacker(
            compression=compression, encryption=encryption, password=password
        )

        with Progress(
            SpinnerColumn(spinner_name="earth"),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task(
                "[cyan]姝ｅ湪鎵撳寘...", total=None
            )

            header = packer.pack(str(source), str(output))
            progress.update(
                task,
                description=f"[green]v 鎵撳寘瀹屾垚锛乕/]",
            )

        # 缁撴灉灞曠ず
        result = Table(box=box.SIMPLE, border_style="green")
        result.add_column("鎸囨爣", style="yellow", width=16)
        result.add_column("鏁板€?, style="white")
        result.add_row("[F] 鍏ュ彛鏁?, str(header.entry_count))
        result.add_row("[P] 鍘熷澶у皬", _fmt_size(header.total_unpacked_size))
        result.add_row("[P] 鎵撳寘澶у皬", _fmt_size(header.total_packed_size))
        ratio = (
            (1 - header.total_packed_size / max(header.total_unpacked_size, 1))
            * 100
        )
        result.add_row("[%] 鍘嬬缉鐜?, f"[green]{ratio:.1f}%[/]")
        result.add_row("[@] 杈撳嚭璺緞", str(output))

        console.print()
        console.print(Panel(result, title="[bold green]鉁?鎿嶄綔鎴愬姛[/]"))
        console.print(f"\n[dim][!] 鎻愮ず: 浣跨敤 [bold]worldspacker info {output.name}[/] 鏌ョ湅璇︾粏淇℃伅[/]")

    except Exception as e:
        console.print(f"\n[red]x 鎵撳寘澶辫触: {e}[/]")


# 鈹€鈹€鈹€ 2. 瑙ｅ寘 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
def guided_unpack():
    """寮曞寮忚В鍖呮祦绋嬨€?""
    show_welcome()
    console.print(
        Panel(
            "[bold][X] 瑙ｅ寘鍚戝[/]\n\n"
            "灏?.worlds 鏂囦欢瑙ｅ寘涓烘櫘閫氭枃浠跺す銆俓n"
            "濡傛灉鏈夊姞瀵嗭紝闇€瑕佹彁渚涘瘑鐮併€俓n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    # 姝ラ 1锛氶€夋嫨鏂囦欢
    worlds_file = _pick_worlds_file("[D] 姝ラ 1/3锛氶€夋嫨瑕佽В鍖呯殑 .worlds 鏂囦欢")
    if not worlds_file:
        return

    # 姝ラ 2锛氶€夋嫨杈撳嚭鐩綍
    default_out = worlds_file.stem  # 鍘绘帀 .worlds 鍚庣紑
    console.print(f"\n[bold][D] 姝ラ 2/3锛氶€夋嫨瑙ｅ寘杈撳嚭鐩綍[/]")
    output_dir = Prompt.ask("[bold]-> 杈撳嚭鐩綍[/]", default=default_out)
    out_path = Path(output_dir).resolve()

    if out_path.exists():
        if not Confirm.ask(
            f"[yellow][!] 鐩綍宸插瓨鍦? {out_path.name}锛屽彲鑳借鐩栧凡鏈夋枃浠讹紝缁х画锛焄/]"
        ):
            return

    # 姝ラ 3锛氬瘑鐮侊紙濡傛灉闇€瑕侊級
    password = None
    # 鍏堝揩閫熸鏌ユ槸鍚﹂渶瑕佸瘑鐮?
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))
    needs_password = hdr.encryption != ENCRYPTION_NONE

    if needs_password:
        console.print(f"\n[bold][*] 姝ラ 3/3锛氳緭鍏ヨВ瀵嗗瘑鐮乕/]")
        console.print(f"[yellow][i] 璇ユ枃浠朵娇鐢ㄤ簡鍔犲瘑绠楁硶[/]")
        password = _pick_password()
    else:
        console.print(f"\n[green][i] 鏂囦欢鏈姞瀵嗭紝鏃犻渶瀵嗙爜[/]")

    # 纭
    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("椤圭洰", style="yellow", width=16)
    summary.add_column("鍊?, style="white")
    summary.add_row("[bold]鎿嶄綔[/]", "[X] 瑙ｅ寘")
    summary.add_row("[bold]婧愭枃浠禰/]", str(worlds_file))
    summary.add_row("[bold]杈撳嚭鐩綍[/]", str(out_path))
    summary.add_row("[bold]鍔犲瘑[/]", "鏄?[dim](宸叉彁渚涘瘑鐮?[/]" if needs_password else "鍚?)
    console.print(Panel(summary, title="[bold][i] 鎿嶄綔纭[/]"))

    if not Confirm.ask("[bold]>> 纭鎵ц锛焄/]", default=True):
        console.print("[yellow]宸插彇娑圼/]")
        return

    # 鎵ц
    try:
        packer = WorldsPacker(password=password)

        with Progress(
            SpinnerColumn(spinner_name="earth"),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]姝ｅ湪瑙ｅ寘...", total=None)
            header = packer.unpack(str(worlds_file), str(out_path))
            progress.update(task, description="[green]v 瑙ｅ寘瀹屾垚锛乕/]")

        result = Table(box=box.SIMPLE, border_style="green")
        result.add_column("鎸囨爣", style="yellow", width=16)
        result.add_column("鏁板€?, style="white")
        result.add_row("[F] 鍏ュ彛鏁?, str(header.entry_count))
        result.add_row("[P] 鍘熷澶у皬", _fmt_size(header.total_unpacked_size))
        result.add_row("[@] 杈撳嚭鐩綍", str(out_path))
        console.print()
        console.print(Panel(result, title="[bold green]鉁?瑙ｅ寘鎴愬姛[/]"))

    except Exception as e:
        console.print(f"\n[red]x 瑙ｅ寘澶辫触: {e}[/]")
        if "tag" in str(e).lower():
            console.print(
                "[yellow][!] 鎻愮ず: 瀵嗙爜閿欒鎴栨枃浠跺凡鎹熷潖锛岃妫€鏌ュ瘑鐮佹槸鍚︽纭甗/]"
            )


# 鈹€鈹€鈹€ 3. 鍔犲瘑 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
def guided_encrypt():
    """寮曞寮忓姞瀵嗘祦绋嬨€?""
    show_welcome()
    console.print(
        Panel(
            "[bold][E] 鍔犲瘑鍚戝[/]\n\n"
            "瀵瑰凡鏈夌殑 .worlds 鏂囦欢杩涜鍔犲瘑淇濇姢銆俓n"
            "鍔犲瘑鍚庝細瑕嗙洊鍘熸枃浠舵垨鍙﹀瓨涓烘柊鏂囦欢銆俓n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 姝ラ 1/3锛氶€夋嫨瑕佸姞瀵嗙殑 .worlds 鏂囦欢")
    if not worlds_file:
        return

    # 妫€鏌ユ槸鍚﹀凡鍔犲瘑
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))

    if hdr.encryption != ENCRYPTION_NONE:
        console.print("[yellow][!] 璇ユ枃浠跺凡鍔犲瘑锛屽啀娆″姞瀵嗗皢濂椾笂涓€灞傚姞瀵哰/]")
        if not Confirm.ask("[bold]鏄惁缁х画锛焄/]"):
            return

    # 閫夋嫨绠楁硶鍜屽瘑鐮?
    encryption, password = _pick_encryption()
    if encryption == ENCRYPTION_NONE:
        console.print("[red]x 璇烽€夋嫨鏈夋晥鐨勫姞瀵嗙畻娉昜/]")
        return

    # 杈撳嚭璺緞
    default_out = str(worlds_file.parent / f"{worlds_file.stem}_encrypted.worlds")
    output = _pick_output_path(default_out)

    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("椤圭洰", style="yellow", width=16)
    summary.add_column("鍊?, style="white")
    summary.add_row("[bold]鎿嶄綔[/]", "[E] 鍔犲瘑")
    summary.add_row("[bold]婧愭枃浠禰/]", str(worlds_file))
    summary.add_row("[bold]杈撳嚭鏂囦欢[/]", str(output))
    summary.add_row("[bold]鍔犲瘑绠楁硶[/]", ["none", "aes-128", "aes-256", "chacha20"][encryption])
    console.print(Panel(summary, title="[bold][i] 鎿嶄綔纭[/]"))

    if not Confirm.ask("[bold]>> 纭鎵ц锛焄/]", default=True):
        console.print("[yellow]宸插彇娑圼/]")
        return

    try:
        import tempfile

        with Progress(
            SpinnerColumn(spinner_name="earth"),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]姝ｅ湪鍔犲瘑...", total=None)

            packer = WorldsPacker(password=password)
            with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
                header = packer.unpack(str(worlds_file), tmpdir)
                packer2 = WorldsPacker(
                    compression=header.compression,
                    encryption=encryption,
                    password=password,
                )
                packer2.pack(tmpdir, str(output))

            progress.update(task, description="[green]v 鍔犲瘑瀹屾垚锛乕/]")

        console.print(f"\n[bold green]鉁?鍔犲瘑鎴愬姛: {output}[/]")
        console.print(f"[dim][*] 璇风墷璁版偍鐨勫瘑鐮侊紝涓㈠け鍚庢棤娉曟仮澶嶏紒[/]")

    except Exception as e:
        console.print(f"\n[red]x 鍔犲瘑澶辫触: {e}[/]")


# 鈹€鈹€鈹€ 4. 瑙ｅ瘑 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
def guided_decrypt():
    """寮曞寮忚В瀵嗘祦绋嬨€?""
    show_welcome()
    console.print(
        Panel(
            "[bold][D] 瑙ｅ瘑鍚戝[/]\n\n"
            "瀵瑰凡鍔犲瘑鐨?.worlds 鏂囦欢杩涜瑙ｅ瘑銆俓n"
            "闇€瑕佹彁渚涙纭殑鍔犲瘑瀵嗙爜銆俓n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 姝ラ 1/3锛氶€夋嫨瑕佽В瀵嗙殑 .worlds 鏂囦欢")
    if not worlds_file:
        return

    # 妫€鏌ユ槸鍚﹀凡鍔犲瘑
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))

    if hdr.encryption == ENCRYPTION_NONE:
        console.print("[green][i] 璇ユ枃浠舵湭鍔犲瘑锛屾棤闇€瑙ｅ瘑[/]")
        return

    # 瀵嗙爜
    password = _pick_password()
    if not password:
        return

    # 杈撳嚭璺緞
    default_out = str(worlds_file.parent / f"{worlds_file.stem}_decrypted.worlds")
    output = _pick_output_path(default_out)

    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("椤圭洰", style="yellow", width=16)
    summary.add_column("鍊?, style="white")
    summary.add_row("[bold]鎿嶄綔[/]", "[D] 瑙ｅ瘑")
    summary.add_row("[bold]婧愭枃浠禰/]", str(worlds_file))
    summary.add_row("[bold]杈撳嚭鏂囦欢[/]", str(output))
    console.print(Panel(summary, title="[bold][i] 鎿嶄綔纭[/]"))

    if not Confirm.ask("[bold]>> 纭鎵ц锛焄/]", default=True):
        console.print("[yellow]宸插彇娑圼/]")
        return

    try:
        import tempfile

        with Progress(
            SpinnerColumn(spinner_name="earth"),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]姝ｅ湪瑙ｅ瘑...", total=None)

            packer = WorldsPacker(password=password)
            with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
                header = packer.unpack(str(worlds_file), tmpdir)
                packer2 = WorldsPacker(
                    compression=header.compression,
                    encryption=ENCRYPTION_NONE,
                    password=None,
                )
                packer2.pack(tmpdir, str(output))

            progress.update(task, description="[green]v 瑙ｅ瘑瀹屾垚锛乕/]")

        console.print(f"\n[bold green]鉁?瑙ｅ瘑鎴愬姛: {output}[/]")

    except Exception as e:
        console.print(f"\n[red]x 瑙ｅ瘑澶辫触: {e}[/]")
        if "tag" in str(e).lower():
            console.print("[yellow][!] 鎻愮ず: 瀵嗙爜閿欒锛岃閲嶈瘯[/]")


# 鈹€鈹€鈹€ 5. 鏌ョ湅淇℃伅 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
def guided_info():
    """寮曞寮忔煡鐪嬩俊鎭€?""
    show_welcome()
    console.print(
        Panel(
            "[bold][i] 淇℃伅鏌ョ湅[/]\n\n"
            "鏌ョ湅 .worlds 鏂囦欢鐨勮缁嗕俊鎭紝\n"
            "鍖呮嫭鏂囦欢鍒楄〃銆佸帇缂╂瘮銆佸姞瀵嗘柟寮忕瓑銆俓n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 璇烽€夋嫨瑕佹煡鐪嬬殑 .worlds 鏂囦欢")
    if not worlds_file:
        return

    try:
        packer = WorldsPacker()

        with Progress(
            SpinnerColumn(spinner_name="dots"),
            TextColumn("[cyan]姝ｅ湪璇诲彇鏂囦欢淇℃伅...[/]"),
            console=console,
            transient=True,
        ) as progress:
            progress.add_task("", total=None)
            meta = packer.info(str(worlds_file))

        # 鈹€鈹€ 鍩烘湰淇℃伅闈㈡澘 鈹€鈹€
        info_table = Table(box=box.ROUNDED, border_style="cyan")
        info_table.add_column("灞炴€?, style="yellow", width=18)
        info_table.add_column("鍊?, style="white")
        info_table.add_row("[bold]鏂囦欢璺緞[/]", meta["file_path"])
        info_table.add_row("[bold]鏂囦欢澶у皬[/]", _fmt_size(meta["file_size"]))
        info_table.add_row("[bold]鏍煎紡鐗堟湰[/]", f"v{meta['version']}")
        info_table.add_row("[bold]鍘嬬缉绠楁硶[/]", meta["compression"])
        info_table.add_row("[bold]鍔犲瘑绠楁硶[/]", meta["encryption"])
        info_table.add_row("[bold]鍏ュ彛鏁伴噺[/]", str(meta["entry_count"]))
        info_table.add_row("[bold]鍘熷鎬诲ぇ灏廩/]", _fmt_size(meta["total_unpacked_size"]))
        info_table.add_row("[bold]鎵撳寘鎬诲ぇ灏廩/]", _fmt_size(meta["total_packed_size"]))

        console.print()
        console.print(Panel(info_table, title="[bold][F] 鏂囦欢姒傝[/]"))

        # 鈹€鈹€ 鏂囦欢鍒楄〃 鈹€鈹€
        if meta["files"]:
            file_table = Table(
                box=box.SIMPLE,
                border_style="blue",
                header_style="bold cyan",
            )
            file_table.add_column("", width=4)
            file_table.add_column("鏂囦欢鍚?, style="white", no_wrap=True)
            file_table.add_column("鍘熷澶у皬", justify="right")
            file_table.add_column("鎵撳寘澶у皬", justify="right")
            file_table.add_column("鍘嬬缉姣?, justify="right")
            file_table.add_column("鍘嬬缉", justify="center")
            file_table.add_column("鍔犲瘑", justify="center")

            for f in meta["files"]:
                icon = "[D]" if f["type"] == "dir" else "[F]"
                ratio = _fmt_ratio(f["unpacked_size"], f["packed_size"])
                comp = "[P]" if f["compression"] != "none" else "鈥?
                enc = "[E]" if f["encryption"] != "none" else "鈥?
                file_table.add_row(
                    icon,
                    f["name"],
                    _fmt_size(f["unpacked_size"]),
                    _fmt_size(f["packed_size"]),
                    ratio,
                    comp,
                    enc,
                )

            console.print()
            console.print(Panel(file_table, title="[bold][X] 鏂囦欢鍒楄〃[/]"))

        # 鈹€鈹€ 鍘嬬缉鏁堢巼 鈹€鈹€
        if meta["total_unpacked_size"] > 0:
            ratio = (
                (1 - meta["total_packed_size"] / meta["total_unpacked_size"]) * 100
            )
            saved = meta["total_unpacked_size"] - meta["total_packed_size"]
            console.print()
            console.print(
                Panel(
                    f"[bold green][%] 鍘嬬缉鏁堢巼: {ratio:.1f}%[/]  "
                    f"鑺傜渷浜?[yellow]{_fmt_size(saved)}[/] 绌洪棿",
                    border_style="green",
                )
            )

    except Exception as e:
        console.print(f"\n[red]x 璇诲彇淇℃伅澶辫触: {e}[/]")


# ======================================================================
# 鍏ュ彛
# ======================================================================
def run_interactive():
    """杩愯浜や簰寮?CLI銆?""
    try:
        while True:
            show_welcome()
            choice = show_main_menu()

            if choice.lower() in ("q", "quit", "exit"):
                console.print("\n[cyan][bye] 鎰熻阿浣跨敤 WorldsPacker锛屽啀瑙侊紒[/]")
                break

            try:
                if choice == "1":
                    guided_pack()
                elif choice == "2":
                    guided_unpack()
                elif choice == "3":
                    guided_encrypt()
                elif choice == "4":
                    guided_decrypt()
                elif choice == "5":
                    guided_info()
                else:
                    console.print("[red]x 鏃犳晥閫夋嫨锛岃閲嶆柊杈撳叆[/]")

            except KeyboardInterrupt:
                console.print("\n[yellow][!] 鎿嶄綔宸插彇娑圼/]")
            except Exception as e:
                console.print(f"\n[red]x 鍙戠敓閿欒: {e}[/]")

            if choice.lower() not in ("q", "quit", "exit"):
                console.print()
                Confirm.ask("[dim]鎸?Enter 杩斿洖涓昏彍鍗?..[/]", default=True)

    except KeyboardInterrupt:
        console.print("\n\n[cyan][bye] 鎰熻阿浣跨敤 WorldsPacker锛屽啀瑙侊紒[/]")

