"""
WorldsPacker — 交互式 CLI 引导模式

专为小白设计的傻瓜式操作界面，由 rich 强力驱动。
直接运行 worldspacker 不加任何参数即可进入本模式。
"""

from __future__ import annotations

import os
import sys
import shutil
from pathlib import Path
from typing import Optional

# ─── Windows GBK 编码兼容 ──────────────────────────────────────────────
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
# 工具函数
# ======================================================================
def _fmt_size(size: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
        size /= 1024
    return f"{size:.1f} PiB"


def _find_worlds_files() -> list[Path]:
    """扫描当前目录下所有 .worlds 文件。"""
    return sorted(Path.cwd().glob("*.worlds"))


def _find_directories() -> list[Path]:
    """扫描当前目录下所有子目录（排除隐藏目录）。"""
    return sorted(
        p for p in Path.cwd().iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def _clear_screen():
    """清屏。"""
    os.system("cls" if os.name == "nt" else "clear")


# ======================================================================
# 欢迎界面
# ======================================================================
def show_welcome():
    """显示欢迎横幅。"""
    _clear_screen()
    welcome = Panel(
        Text.from_markup(
            "[bold cyan][W] WorldsPacker[/] [yellow]v" + __version__ + "[/]\n\n"
            "[white]Worlds 游戏平台 · .worlds 格式文件\n"
            "生产 · 打包 · 加密 · 一站式工具[/]\n\n"
            "[dim][!] 输入数字选择功能，随时输入 [bold]q[/] 退出[/]"
        ),
        box=box.ROUNDED,
        border_style="cyan",
        padding=(1, 4),
        title="[bold]>> 欢迎使用[/]",
    )
    console.print(welcome)
    console.print()


# ======================================================================
# 主菜单
# ======================================================================
def show_main_menu() -> str:
    """显示主菜单，返回用户选择。"""
    worlds_files = _find_worlds_files()
    dirs = _find_directories()

    menu = Table(box=box.SIMPLE, border_style="bright_blue", padding=(0, 2))
    menu.add_column("[bold]编号[/]", style="yellow", width=6)
    menu.add_column("[bold]功能[/]", style="cyan", width=20)
    menu.add_column("[bold]说明[/]", style="white")

    menu.add_row(" 1", "[P]  打包", "将游戏目录打包为 .worlds 文件")
    menu.add_row(" 2", "[X]  解包", "将 .worlds 文件解包到目录")
    menu.add_row(" 3", "[E]  加密", "加密已有的 .worlds 文件")
    menu.add_row(" 4", "[D]  解密", "解密已有的 .worlds 文件")
    menu.add_row(" 5", "[i]  查看信息", "查看 .worlds 文件的详细信息")
    menu.add_row("", "", "")
    menu.add_row(" q", "[red]退出[/]", "退出程序")

    console.print(Panel(menu, title="[bold][M] 主菜单[/]", border_style="bright_blue"))

    # 如果当前目录有 .worlds 文件，提示
    if worlds_files:
        console.print(
            f"\n[dim][*] 当前目录发现 [yellow]{len(worlds_files)}[/] 个 .worlds 文件[/]"
        )
    if dirs:
        console.print(f"[dim][D] 当前目录有 [yellow]{len(dirs)}[/] 个子目录[/]")

    console.print()
    return Prompt.ask("[bold]-> 请选择操作[/]", default="1")


# ======================================================================
# 步骤引导：选择目录 / 文件
# ======================================================================
def _pick_directory(prompt_text: str = "请选择要打包的目录") -> Optional[Path]:
    """让用户从当前目录的子目录中选择，或手动输入路径。"""
    dirs = _find_directories()

    console.print(f"\n[bold]{prompt_text}[/]")

    if dirs:
        table = Table(box=box.SIMPLE, border_style="green")
        table.add_column("编号", style="yellow", width=6)
        table.add_column("目录名", style="cyan")
        table.add_column("大小", justify="right")
        for i, d in enumerate(dirs, 1):
            # 估算目录大小
            total_size = sum(
                f.stat().st_size for f in d.rglob("*") if f.is_file()
            )
            table.add_row(str(i), d.name, _fmt_size(total_size))
        console.print(table)
        console.print("[dim]也可以直接输入路径[/]")

    choice = Prompt.ask(
        "[bold]-> 输入编号或路径[/]",
        default="1" if dirs else "",
    )

    # 尝试匹配编号
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(dirs):
            return dirs[idx]

    # 作为路径处理
    p = Path(choice).resolve()
    if p.is_dir():
        return p
    console.print(f"[red]x 路径不存在或不是目录: {choice}[/]")
    return None


def _pick_worlds_file(
    prompt_text: str = "请选择 .worlds 文件",
    must_exist: bool = True,
) -> Optional[Path]:
    """让用户从当前目录的 .worlds 文件中选择，或手动输入路径。"""
    files = _find_worlds_files()

    console.print(f"\n[bold]{prompt_text}[/]")

    if files:
        table = Table(box=box.SIMPLE, border_style="green")
        table.add_column("编号", style="yellow", width=6)
        table.add_column("文件名", style="cyan")
        table.add_column("大小", justify="right")
        for i, f in enumerate(files, 1):
            table.add_row(str(i), f.name, _fmt_size(f.stat().st_size))
        console.print(table)
        console.print("[dim]也可以直接输入路径[/]")

    choice = Prompt.ask(
        "[bold]-> 输入编号或路径[/]",
        default="1" if files else "",
    )

    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(files):
            return files[idx]

    p = Path(choice).resolve()
    if must_exist and not p.is_file():
        console.print(f"[red]x 文件不存在: {choice}[/]")
        return None
    if not p.name.endswith(".worlds"):
        console.print("[red]x 文件扩展名必须为 .worlds[/]")
        return None
    return p


def _pick_output_path(default_name: str = "output.worlds") -> Path:
    """让用户输入输出路径。"""
    console.print(f"\n[bold][-] 请指定输出文件路径[/]")
    path = Prompt.ask(
        "[bold]-> 路径[/]",
        default=default_name,
    )
    p = Path(path).resolve()
    if p.exists():
        if not Confirm.ask(f"[yellow][!] 文件已存在: {p.name}，是否覆盖？[/]"):
            return _pick_output_path(default_name)
    return p


def _pick_compression() -> int:
    """让用户选择压缩算法。"""
    console.print(f"\n[bold][P] 选择压缩算法[/]")
    table = Table(box=box.SIMPLE, border_style="green")
    table.add_column("编号", style="yellow", width=6)
    table.add_column("算法", style="cyan", width=12)
    table.add_column("说明", style="white")
    table.add_row("1", "none", "不压缩（速度快，体积大）")
    table.add_row("2", "zlib  [*]", "均衡压缩，速度与体积兼顾 [green]* 推荐[/]")
    table.add_row("3", "lzma", "高压缩比，速度较慢")
    table.add_row("4", "bz2", "较高压缩比，速度一般")
    console.print(table)

    choices = {
        "1": COMPRESSION_NONE,
        "2": COMPRESSION_ZLIB,
        "3": COMPRESSION_LZMA,
        "4": COMPRESSION_BZ2,
    }
    choice = Prompt.ask("[bold]-> 请选择[/]", default="2")
    return choices.get(choice.strip(), COMPRESSION_ZLIB)


def _pick_encryption() -> tuple[int, Optional[str]]:
    """让用户选择加密算法和密码。"""
    console.print(f"\n[bold][E] 选择加密算法[/]")
    table = Table(box=box.SIMPLE, border_style="green")
    table.add_column("编号", style="yellow", width=6)
    table.add_column("算法", style="cyan", width=16)
    table.add_column("说明", style="white")
    table.add_row("1", "none", "不加密")
    table.add_row("2", "aes-128  [*]", "AES-128-GCM 加密 [green]* 推荐[/]")
    table.add_row("3", "aes-256", "AES-256-GCM 加密（更高安全性）")
    table.add_row("4", "chacha20", "ChaCha20-Poly1305 加密")
    console.print(table)

    choice = Prompt.ask("[bold]-> 请选择[/]", default="1")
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
    password = Prompt.ask("[bold][*] 请输入加密密码[/]", password=True)
    password2 = Prompt.ask("[bold][*] 请再次输入密码确认[/]", password=True)

    if password != password2:
        console.print("[red]x 两次密码不一致，请重新设置[/]")
        return _pick_encryption()

    if not password:
        console.print("[red]x 密码不能为空[/]")
        return _pick_encryption()

    return enc_code, password


def _pick_password(prompt_text: str = "[*] 请输入解密密码") -> Optional[str]:
    """让用户输入密码（解密用）。"""
    password = Prompt.ask(f"[bold]{prompt_text}[/]", password=True)
    return password if password else None


# ======================================================================
# 进度指示器
# ======================================================================
def _run_with_spinner(message: str, func, *args, **kwargs):
    """在 spinner 动画中执行函数。"""
    with Progress(
        SpinnerColumn(spinner_name="dots"),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=False,
    ) as progress:
        task = progress.add_task(f"[cyan]{message}...", total=None)
        try:
            result = func(*args, **kwargs)
            progress.update(task, description=f"[green]v {message} 完成[/]")
            return result
        except Exception as e:
            progress.update(task, description=f"[red]x {message} 失败[/]")
            raise e


# ======================================================================
# 各功能引导流程
# ======================================================================

# ─── 1. 打包 ──────────────────────────────────────────────────────────
def guided_pack():
    """引导式打包流程。"""
    show_welcome()
    console.print(
        Panel(
            "[bold][P] 打包向导[/]\n\n"
            "本向导将带你完成以下步骤：\n"
            "  [1] 选择要打包的游戏目录\n"
            "  [2] 选择压缩算法\n"
            "  [3] 选择加密方式\n"
            "  [4] 确认并执行\n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    # 步骤 1：选择源目录
    source = _pick_directory("[D] 步骤 1/4：选择要打包的游戏目录")
    if not source:
        return

    # 步骤 2：选择输出路径
    output = _pick_output_path(f"{source.name}.worlds")

    # 步骤 3：选择压缩
    compression = _pick_compression()

    # 步骤 4：选择加密
    encryption, password = _pick_encryption()

    # 确认摘要
    console.print()
    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("项目", style="yellow", width=16)
    summary.add_column("值", style="white")
    summary.add_row("[bold]操作[/]", "[P] 打包")
    summary.add_row("[bold]源目录[/]", str(source))
    summary.add_row("[bold]输出文件[/]", str(output))
    summary.add_row("[bold]压缩[/]", ["none", "zlib", "lzma", "bz2"][compression])
    summary.add_row(
        "[bold]加密[/]",
        ["none", "aes-128", "aes-256", "chacha20"][encryption]
        + (" [dim](已设置密码)[/]" if password else ""),
    )
    console.print(Panel(summary, title="[bold][i] 操作确认[/]"))

    if not Confirm.ask("[bold]>> 确认执行？[/]", default=True):
        console.print("[yellow]已取消[/]")
        return

    # 执行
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
                "[cyan]正在打包...", total=None
            )

            header = packer.pack(str(source), str(output))
            progress.update(
                task,
                description=f"[green]v 打包完成！[/]",
            )

        # 结果展示
        result = Table(box=box.SIMPLE, border_style="green")
        result.add_column("指标", style="yellow", width=16)
        result.add_column("数值", style="white")
        result.add_row("[F] 入口数", str(header.entry_count))
        result.add_row("[P] 原始大小", _fmt_size(header.total_unpacked_size))
        result.add_row("[P] 打包大小", _fmt_size(header.total_packed_size))
        ratio = (
            (1 - header.total_packed_size / max(header.total_unpacked_size, 1))
            * 100
        )
        result.add_row("[%] 压缩率", f"[green]{ratio:.1f}%[/]")
        result.add_row("[@] 输出路径", str(output))

        console.print()
        console.print(Panel(result, title="[bold green]✅ 操作成功[/]"))
        console.print(f"\n[dim][!] 提示: 使用 [bold]worldspacker info {output.name}[/] 查看详细信息[/]")

    except Exception as e:
        console.print(f"\n[red]x 打包失败: {e}[/]")


# ─── 2. 解包 ──────────────────────────────────────────────────────────
def guided_unpack():
    """引导式解包流程。"""
    show_welcome()
    console.print(
        Panel(
            "[bold][X] 解包向导[/]\n\n"
            "将 .worlds 文件解包为普通文件夹。\n"
            "如果有加密，需要提供密码。\n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    # 步骤 1：选择文件
    worlds_file = _pick_worlds_file("[D] 步骤 1/3：选择要解包的 .worlds 文件")
    if not worlds_file:
        return

    # 步骤 2：选择输出目录
    default_out = worlds_file.stem  # 去掉 .worlds 后缀
    console.print(f"\n[bold][D] 步骤 2/3：选择解包输出目录[/]")
    output_dir = Prompt.ask("[bold]-> 输出目录[/]", default=default_out)
    out_path = Path(output_dir).resolve()

    if out_path.exists():
        if not Confirm.ask(
            f"[yellow][!] 目录已存在: {out_path.name}，可能覆盖已有文件，继续？[/]"
        ):
            return

    # 步骤 3：密码（如果需要）
    password = None
    # 先快速检查是否需要密码
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))
    needs_password = hdr.encryption != ENCRYPTION_NONE

    if needs_password:
        console.print(f"\n[bold][*] 步骤 3/3：输入解密密码[/]")
        console.print(f"[yellow][i] 该文件使用了加密算法[/]")
        password = _pick_password()
    else:
        console.print(f"\n[green][i] 文件未加密，无需密码[/]")

    # 确认
    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("项目", style="yellow", width=16)
    summary.add_column("值", style="white")
    summary.add_row("[bold]操作[/]", "[X] 解包")
    summary.add_row("[bold]源文件[/]", str(worlds_file))
    summary.add_row("[bold]输出目录[/]", str(out_path))
    summary.add_row("[bold]加密[/]", "是 [dim](已提供密码)[/]" if needs_password else "否")
    console.print(Panel(summary, title="[bold][i] 操作确认[/]"))

    if not Confirm.ask("[bold]>> 确认执行？[/]", default=True):
        console.print("[yellow]已取消[/]")
        return

    # 执行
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
            task = progress.add_task("[cyan]正在解包...", total=None)
            header = packer.unpack(str(worlds_file), str(out_path))
            progress.update(task, description="[green]v 解包完成！[/]")

        result = Table(box=box.SIMPLE, border_style="green")
        result.add_column("指标", style="yellow", width=16)
        result.add_column("数值", style="white")
        result.add_row("[F] 入口数", str(header.entry_count))
        result.add_row("[P] 原始大小", _fmt_size(header.total_unpacked_size))
        result.add_row("[@] 输出目录", str(out_path))
        console.print()
        console.print(Panel(result, title="[bold green]✅ 解包成功[/]"))

    except Exception as e:
        console.print(f"\n[red]x 解包失败: {e}[/]")
        if "tag" in str(e).lower():
            console.print(
                "[yellow][!] 提示: 密码错误或文件已损坏，请检查密码是否正确[/]"
            )


# ─── 3. 加密 ──────────────────────────────────────────────────────────
def guided_encrypt():
    """引导式加密流程。"""
    show_welcome()
    console.print(
        Panel(
            "[bold][E] 加密向导[/]\n\n"
            "对已有的 .worlds 文件进行加密保护。\n"
            "加密后会覆盖原文件或另存为新文件。\n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 步骤 1/3：选择要加密的 .worlds 文件")
    if not worlds_file:
        return

    # 检查是否已加密
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))

    if hdr.encryption != ENCRYPTION_NONE:
        console.print("[yellow][!] 该文件已加密，再次加密将套上一层加密[/]")
        if not Confirm.ask("[bold]是否继续？[/]"):
            return

    # 选择算法和密码
    encryption, password = _pick_encryption()
    if encryption == ENCRYPTION_NONE:
        console.print("[red]x 请选择有效的加密算法[/]")
        return

    # 输出路径
    default_out = str(worlds_file.parent / f"{worlds_file.stem}_encrypted.worlds")
    output = _pick_output_path(default_out)

    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("项目", style="yellow", width=16)
    summary.add_column("值", style="white")
    summary.add_row("[bold]操作[/]", "[E] 加密")
    summary.add_row("[bold]源文件[/]", str(worlds_file))
    summary.add_row("[bold]输出文件[/]", str(output))
    summary.add_row("[bold]加密算法[/]", ["none", "aes-128", "aes-256", "chacha20"][encryption])
    console.print(Panel(summary, title="[bold][i] 操作确认[/]"))

    if not Confirm.ask("[bold]>> 确认执行？[/]", default=True):
        console.print("[yellow]已取消[/]")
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
            task = progress.add_task("[cyan]正在加密...", total=None)

            packer = WorldsPacker(password=password)
            with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
                header = packer.unpack(str(worlds_file), tmpdir)
                packer2 = WorldsPacker(
                    compression=header.compression,
                    encryption=encryption,
                    password=password,
                )
                packer2.pack(tmpdir, str(output))

            progress.update(task, description="[green]v 加密完成！[/]")

        console.print(f"\n[bold green]✅ 加密成功: {output}[/]")
        console.print(f"[dim][*] 请牢记您的密码，丢失后无法恢复！[/]")

    except Exception as e:
        console.print(f"\n[red]x 加密失败: {e}[/]")


# ─── 4. 解密 ──────────────────────────────────────────────────────────
def guided_decrypt():
    """引导式解密流程。"""
    show_welcome()
    console.print(
        Panel(
            "[bold][D] 解密向导[/]\n\n"
            "对已加密的 .worlds 文件进行解密。\n"
            "需要提供正确的加密密码。\n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 步骤 1/3：选择要解密的 .worlds 文件")
    if not worlds_file:
        return

    # 检查是否已加密
    from .models import WorldsHeader
    from .constants import HEADER_SIZE, ENCRYPTION_NONE

    with open(str(worlds_file), "rb") as f:
        hdr = WorldsHeader.from_bytes(f.read(HEADER_SIZE))

    if hdr.encryption == ENCRYPTION_NONE:
        console.print("[green][i] 该文件未加密，无需解密[/]")
        return

    # 密码
    password = _pick_password()
    if not password:
        return

    # 输出路径
    default_out = str(worlds_file.parent / f"{worlds_file.stem}_decrypted.worlds")
    output = _pick_output_path(default_out)

    summary = Table(box=box.ROUNDED, border_style="cyan")
    summary.add_column("项目", style="yellow", width=16)
    summary.add_column("值", style="white")
    summary.add_row("[bold]操作[/]", "[D] 解密")
    summary.add_row("[bold]源文件[/]", str(worlds_file))
    summary.add_row("[bold]输出文件[/]", str(output))
    console.print(Panel(summary, title="[bold][i] 操作确认[/]"))

    if not Confirm.ask("[bold]>> 确认执行？[/]", default=True):
        console.print("[yellow]已取消[/]")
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
            task = progress.add_task("[cyan]正在解密...", total=None)

            packer = WorldsPacker(password=password)
            with tempfile.TemporaryDirectory(prefix="worldspacker_") as tmpdir:
                header = packer.unpack(str(worlds_file), tmpdir)
                packer2 = WorldsPacker(
                    compression=header.compression,
                    encryption=ENCRYPTION_NONE,
                    password=None,
                )
                packer2.pack(tmpdir, str(output))

            progress.update(task, description="[green]v 解密完成！[/]")

        console.print(f"\n[bold green]✅ 解密成功: {output}[/]")

    except Exception as e:
        console.print(f"\n[red]x 解密失败: {e}[/]")
        if "tag" in str(e).lower():
            console.print("[yellow][!] 提示: 密码错误，请重试[/]")


# ─── 5. 查看信息 ──────────────────────────────────────────────────────
def guided_info():
    """引导式查看信息。"""
    show_welcome()
    console.print(
        Panel(
            "[bold][i] 信息查看[/]\n\n"
            "查看 .worlds 文件的详细信息，\n"
            "包括文件列表、压缩比、加密方式等。\n",
            box=box.ROUNDED,
            border_style="green",
        )
    )

    worlds_file = _pick_worlds_file("[D] 请选择要查看的 .worlds 文件")
    if not worlds_file:
        return

    try:
        packer = WorldsPacker()

        with Progress(
            SpinnerColumn(spinner_name="dots"),
            TextColumn("[cyan]正在读取文件信息...[/]"),
            console=console,
            transient=True,
        ) as progress:
            progress.add_task("", total=None)
            meta = packer.info(str(worlds_file))

        # ── 基本信息面板 ──
        info_table = Table(box=box.ROUNDED, border_style="cyan")
        info_table.add_column("属性", style="yellow", width=18)
        info_table.add_column("值", style="white")
        info_table.add_row("[bold]文件路径[/]", meta["file_path"])
        info_table.add_row("[bold]文件大小[/]", _fmt_size(meta["file_size"]))
        info_table.add_row("[bold]格式版本[/]", f"v{meta['version']}")
        info_table.add_row("[bold]压缩算法[/]", meta["compression"])
        info_table.add_row("[bold]加密算法[/]", meta["encryption"])
        info_table.add_row("[bold]入口数量[/]", str(meta["entry_count"]))
        info_table.add_row("[bold]原始总大小[/]", _fmt_size(meta["total_unpacked_size"]))
        info_table.add_row("[bold]打包总大小[/]", _fmt_size(meta["total_packed_size"]))

        console.print()
        console.print(Panel(info_table, title="[bold][F] 文件概览[/]"))

        # ── 文件列表 ──
        if meta["files"]:
            file_table = Table(
                box=box.SIMPLE,
                border_style="blue",
                header_style="bold cyan",
            )
            file_table.add_column("", width=4)
            file_table.add_column("文件名", style="white", no_wrap=True)
            file_table.add_column("原始大小", justify="right")
            file_table.add_column("打包大小", justify="right")
            file_table.add_column("压缩比", justify="right")
            file_table.add_column("压缩", justify="center")
            file_table.add_column("加密", justify="center")

            for f in meta["files"]:
                icon = "[D]" if f["type"] == "dir" else "[F]"
                ratio = _fmt_ratio(f["unpacked_size"], f["packed_size"])
                comp = "[P]" if f["compression"] != "none" else "—"
                enc = "[E]" if f["encryption"] != "none" else "—"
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
            console.print(Panel(file_table, title="[bold][X] 文件列表[/]"))

        # ── 压缩效率 ──
        if meta["total_unpacked_size"] > 0:
            ratio = (
                (1 - meta["total_packed_size"] / meta["total_unpacked_size"]) * 100
            )
            saved = meta["total_unpacked_size"] - meta["total_packed_size"]
            console.print()
            console.print(
                Panel(
                    f"[bold green][%] 压缩效率: {ratio:.1f}%[/]  "
                    f"节省了 [yellow]{_fmt_size(saved)}[/] 空间",
                    border_style="green",
                )
            )

    except Exception as e:
        console.print(f"\n[red]x 读取信息失败: {e}[/]")


# ======================================================================
# 入口
# ======================================================================
def run_interactive():
    """运行交互式 CLI。"""
    try:
        while True:
            show_welcome()
            choice = show_main_menu()

            if choice.lower() in ("q", "quit", "exit"):
                console.print("\n[cyan][bye] 感谢使用 WorldsPacker，再见！[/]")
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
                    console.print("[red]x 无效选择，请重新输入[/]")

            except KeyboardInterrupt:
                console.print("\n[yellow][!] 操作已取消[/]")
            except Exception as e:
                console.print(f"\n[red]x 发生错误: {e}[/]")

            if choice.lower() not in ("q", "quit", "exit"):
                console.print()
                Confirm.ask("[dim]按 Enter 返回主菜单...[/]", default=True)

    except KeyboardInterrupt:
        console.print("\n\n[cyan][bye] 感谢使用 WorldsPacker，再见！[/]")
