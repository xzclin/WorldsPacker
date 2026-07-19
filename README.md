# WorldsPacker

**WorldsPacker** 是一款专为 **Worlds 游戏平台** 设计的 `.worlds` 格式文件生产打包加密一站式 CLI 工具。

---

## 🎯 小白友好 — 交互式引导模式

**无需记命令！** 直接运行 `worldspacker` 即可进入图形化的交互菜单：

```bash
worldspacker
```

交互模式会一步一步引导你完成所有操作——选目录、选压缩、设密码，全程菜单化操作，跟手机 App 一样简单。

```
╭──────────────────────── [M] 主菜单 ─────────────────────────╮
│                                                              │
│  1    [P]  打包         将游戏目录打包为 .worlds 文件        │
│  2    [X]  解包         将 .worlds 文件解包到目录           │
│  3    [E]  加密         加密已有的 .worlds 文件              │
│  4    [D]  解密         解密已有的 .worlds 文件              │
│  5    [i]  查看信息     查看 .worlds 文件的详细信息          │
│                                                              │
│  q    退出             退出程序                              │
╰──────────────────────────────────────────────────────────────╯

-> 请选择操作 (1):
```

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 🎮 **交互模式** | 无需记命令，菜单式引导操作 |
| 📦 **打包 (pack)** | 将游戏目录一键打包为 `.worlds` 格式文件 |
| 📂 **解包 (unpack)** | 从 `.worlds` 文件中还原完整目录结构 |
| 🔒 **加密 (encrypt)** | 支持 AES-128-GCM / AES-256-GCM / ChaCha20-Poly1305 |
| 🔓 **解密 (decrypt)** | 使用密码解密已加密的 `.worlds` 文件 |
| 📋 **信息查看 (info)** | 查看 `.worlds` 文件元信息及内部文件列表 |
| 📉 **压缩** | 支持 Zlib / LZMA / BZip2 多种压缩算法 |
| 🔑 **密钥派生** | 采用 PBKDF2-HMAC-SHA256 安全派生密钥 |

---

## ⚡ 下载 & 安装

### 方式一：pip 安装（推荐）

```bash
pip install worldspacker
```

> 如果发布到 PyPI 之前，可以先本地安装已构建好的包：
> ```bash
> pip install dist/worlds_packer-1.0.0-py3-none-any.whl
> ```

### 方式二：从 GitHub 克隆

```bash
git clone https://github.com/你的用户名/worlds-packer.git
cd worlds-packer
pip install -e .
```

### 方式三：直接下载压缩包

<a href="dist/worlds_packer-1.0.0.tar.gz">📦 下载 worlds_packer-1.0.0.tar.gz</a>

下载后解压并安装：

```bash
tar -xzf worlds_packer-1.0.0.tar.gz
cd worlds_packer-1.0.0
pip install .
```

### 方式四：绿色免安装（直接运行）

```bash
# 只需要安装依赖
pip install click cryptography rich

# 用 python -m 运行
python -m worlds_packer --help
```

---

## 🚀 使用指南

### 🎮 交互模式（小白推荐）

不需要记任何参数，直接运行：

```bash
worldspacker
```

然后根据菜单选择操作，按提示一步步完成即可。

### ⌨️ 命令行模式（高手专用）

#### 打包目录为 `.worlds`

```bash
# 基本打包
worldspacker pack ./my_game my_game.worlds

# 使用 Zlib 压缩
worldspacker pack ./my_game my_game.worlds -c zlib

# 使用 LZMA 压缩 + AES-256 加密
worldspacker pack ./my_game my_game.worlds -c lzma -e aes-256 -p "your-password"

# 使用 ChaCha20 加密
worldspacker pack ./my_game my_game.worlds -e chacha20 -p "your-password"
```

### 解包 `.worlds`

```bash
# 解包未加密文件
worldspacker unpack my_game.worlds ./output_dir

# 解包加密文件
worldspacker unpack my_game.worlds ./output_dir -p "your-password"
```

### 查看文件信息

```bash
worldspacker info my_game.worlds
```

输出示例：
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  WorldsPacker — .worlds 文件信息
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  文件路径:     my_game.worlds
  文件大小:     1.5 MiB
  格式版本:     v1.0
  压缩算法:     zlib
  加密算法:     aes-256
  入口数量:     42
  原始总大小:   12.3 MiB
  打包总大小:   1.5 MiB
  时间戳:       1752873600000000000
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  文件列表:
  类型   压缩比     原始大小      打包大小      文件名
  ────   ────────   ──────────   ──────────   ────────────────────
  📁     -          0 B          0 B          assets/
  📄     12.5%      1.2 MiB      153.6 KiB    assets/logo.png
  📄     45.2%      3.5 MiB      1.6 MiB      assets/map.bin
  ...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 加密/解密已有文件

```bash
# 加密
worldspacker encrypt my_game.worlds -p "your-password" -a aes-256

# 解密
worldspacker decrypt my_game.worlds -p "your-password"

# 输出到新文件
worldspacker encrypt my_game.worlds -p "your-password" -o my_game_encrypted.worlds
```

---

## 📁 .worlds 二进制格式说明

```
┌─────────────────────────────────────────────┐
│  文件头部 (Header) — 64 字节                 │
│  ├─ 魔数        "WRLD" (4B)                 │
│  ├─ 版本        主版本/次版本 (2B)           │
│  ├─ 压缩算法    1B                          │
│  ├─ 加密算法    1B                          │
│  ├─ 入口数量    uint32 (4B)                 │
│  ├─ 原始总大小  uint64 (8B)                 │
│  ├─ 打包总大小  uint64 (8B)                 │
│  ├─ 时间戳      uint64 (8B)                 │
│  ├─ 标志位      uint32 (4B)                 │
│  └─ 保留字段    24B                         │
├─────────────────────────────────────────────┤
│  文件入口表 (Entry Table) — 每个 128 字节     │
│  ├─ 入口类型    1B                          │
│  ├─ 压缩算法    1B                          │
│  ├─ 加密算法    1B                          │
│  ├─ 原始大小    uint64 (8B)                 │
│  ├─ 打包大小    uint64 (8B)                 │
│  ├─ 数据偏移    uint64 (8B)                 │
│  ├─ 校验和      uint64 (8B)                 │
│  ├─ 权限        2B                          │
│  ├─ 名称长度    2B                          │
│  ├─ 文件名      64 字节 (UTF-8)             │
│  └─ 保留字段    20B                         │
├─────────────────────────────────────────────┤
│  数据区 (Data Blocks)                        │
│  └─ 每个文件: [加密数据] / [压缩数据] / [原始] │
├─────────────────────────────────────────────┤
│  加密元信息 (Encryption Info) — 50 字节      │
│  ├─ 算法        1B                          │
│  ├─ 盐值        16B                         │
│  ├─ 初始化向量  16B                         │
│  ├─ 认证标签    16B                         │
│  └─ 填充        1B                          │
└─────────────────────────────────────────────┘
```

---

## 🧪 完整示例

```bash
# 1. 创建测试目录
mkdir -p my_game/assets
echo "hello world" > my_game/readme.txt
echo "game data" > my_game/assets/data.bin

# 2. 打包
worldspacker pack my_game my_game.worlds -c zlib -e aes-256 -p "pass123"

# 3. 查看信息
worldspacker info my_game.worlds

# 4. 解包到新目录
worldspacker unpack my_game.worlds ./my_game_extracted -p "pass123"

# 5. 验证内容一致
diff -r my_game my_game_extracted
```

---

## 📦 依赖

- **Python ≥ 3.10**
- **click** — CLI 框架
- **cryptography** — 加密库（AES-GCM / ChaCha20-Poly1305）

---

## 📄 许可证

MIT License © 2026 WorldsPacker Team
