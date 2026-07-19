# 发布到 PyPI 操作指南

## 前置条件

1. 注册 PyPI 账号：https://pypi.org/account/register/
2. 开启二因素认证（2FA）后创建 API Token：https://pypi.org/manage/account/token/
   - Token 权限选择「整个账号」(Entire account)
   - 创建后 **复制保存好**，只显示一次

## 一键发布

```bash
cd e:\worldspacker

# 方式一：使用 API Token（推荐）
$env:TWINE_USERNAME = "__token__"
$env:TWINE_PASSWORD = "pypi-xxxxxx"   # 把你复制的 Token 贴在这里
python -m twine upload dist/*

# 方式二：使用用户名密码
python -m twine upload dist/* -u "你的PyPI用户名" -p "你的PyPI密码"
```

## 验证

```bash
# 等待几分钟后
pip install worlds-packer
worldspacker --help
```

## 发布新版本

修改 `pyproject.toml` 中的 `version`，然后：

```bash
cd e:\worldspacker
python -m build
python -m twine upload dist/*
```
