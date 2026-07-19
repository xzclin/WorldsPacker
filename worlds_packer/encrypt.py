"""
WorldsPacker — 加密 / 解密模块

支持的加密算法:
  - AES-128-GCM
  - AES-256-GCM
  - ChaCha20-Poly1305

密钥派生使用 PBKDF2-HMAC-SHA256。
整个归档使用同一个密钥（单一盐值），每个文件使用独立 IV。
"""

from __future__ import annotations

import hashlib
import os
from typing import Optional, Tuple

from .constants import (
    ENCRYPTION_AES_128,
    ENCRYPTION_AES_256,
    ENCRYPTION_CHACHA20,
    ENCRYPTION_NONE,
)
from .models import WorldsEncryptionInfo

# ─── 可选加密库 ──────────────────────────────────────────────────────────
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

PBKDF2_ITERATIONS = 600_000
SALT_SIZE = 16
IV_SIZE_AES = 12  # GCM 推荐 12 字节 nonce
IV_SIZE_CHACHA = 12


# ======================================================================
# 密钥派生
# ======================================================================
def derive_key(
    password: str,
    salt: bytes,
    key_length: int = 32,
    iterations: int = PBKDF2_ITERATIONS,
) -> bytes:
    """使用 PBKDF2-HMAC-SHA256 从密码派生密钥。"""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=key_length
    )


# ======================================================================
# 加解密实现
# ======================================================================
class WorldsEncryptor:
    """处理 .worlds 文件的数据加解密。

    整个归档使用统一盐值派生一把密钥，每个文件块使用独立 IV。
    """

    def __init__(self, password: str):
        self.password = password
        self._key: Optional[bytes] = None
        self._salt: bytes = b""
        self._algorithm: int = ENCRYPTION_NONE
        self._key_established: bool = False

    def setup(self, algorithm: int = ENCRYPTION_AES_256) -> WorldsEncryptionInfo:
        """初始化加密上下文：生成盐值并派生密钥。返回加密元信息（含盐值）。"""
        if algorithm == ENCRYPTION_NONE:
            self._key_established = True
            self._algorithm = ENCRYPTION_NONE
            return WorldsEncryptionInfo(algorithm=ENCRYPTION_NONE)

        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError(
                "加密需要 'cryptography' 库。请执行: pip install cryptography"
            )

        self._salt = os.urandom(SALT_SIZE)
        self._algorithm = algorithm
        key_len = 16 if algorithm == ENCRYPTION_AES_128 else 32
        self._key = derive_key(self.password, self._salt, key_len)
        self._key_established = True

        return WorldsEncryptionInfo(
            algorithm=algorithm,
            key_salt=self._salt,
        )

    def setup_from_info(self, info: WorldsEncryptionInfo) -> None:
        """从已有加密元信息（从文件读取）建立解密上下文。"""
        if info.algorithm == ENCRYPTION_NONE:
            self._key_established = True
            self._algorithm = ENCRYPTION_NONE
            return

        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError(
                "解密需要 'cryptography' 库。请执行: pip install cryptography"
            )

        self._salt = info.key_salt
        self._algorithm = info.algorithm
        key_len = 16 if info.algorithm == ENCRYPTION_AES_128 else 32
        self._key = derive_key(self.password, self._salt, key_len)
        self._key_established = True

    # ------------------------------------------------------------------
    # 加密（使用已建立的密钥 + 随机 IV）
    # ------------------------------------------------------------------
    def encrypt_block(
        self, plaintext: bytes
    ) -> Tuple[bytes, WorldsEncryptionInfo]:
        """使用已建立的密钥加密一个数据块，返回 (密文, 该块的加密元信息)。"""
        if not self._key_established:
            raise RuntimeError("请先调用 setup() 建立加密上下文")

        if self._algorithm == ENCRYPTION_NONE:
            return plaintext, WorldsEncryptionInfo(algorithm=ENCRYPTION_NONE)

        if self._algorithm in (ENCRYPTION_AES_128, ENCRYPTION_AES_256):
            iv = os.urandom(IV_SIZE_AES)
            aesgcm = AESGCM(self._key)
            ciphertext = aesgcm.encrypt(iv, plaintext, None)
            info = WorldsEncryptionInfo(
                algorithm=self._algorithm,
                key_salt=self._salt,
                iv=iv,
                auth_tag=ciphertext[-16:],
            )
            return ciphertext, info

        elif self._algorithm == ENCRYPTION_CHACHA20:
            iv = os.urandom(IV_SIZE_CHACHA)
            chacha = ChaCha20Poly1305(self._key)
            ciphertext = chacha.encrypt(iv, plaintext, None)
            info = WorldsEncryptionInfo(
                algorithm=self._algorithm,
                key_salt=self._salt,
                iv=iv,
                auth_tag=ciphertext[-16:],
            )
            return ciphertext, info

        else:
            raise ValueError(f"不支持的加密算法: {self._algorithm}")

    # ------------------------------------------------------------------
    # 解密（使用已建立的密钥 + 块对应的 IV）
    # ------------------------------------------------------------------
    def decrypt_block(
        self, ciphertext: bytes, info: WorldsEncryptionInfo
    ) -> bytes:
        """使用已建立的密钥解密一个数据块。"""
        if not self._key_established:
            raise RuntimeError("请先调用 setup_from_info() 建立解密上下文")

        if info.algorithm == ENCRYPTION_NONE:
            return ciphertext

        if info.algorithm in (ENCRYPTION_AES_128, ENCRYPTION_AES_256):
            aesgcm = AESGCM(self._key)
            return aesgcm.decrypt(info.iv, ciphertext, None)

        elif info.algorithm == ENCRYPTION_CHACHA20:
            chacha = ChaCha20Poly1305(self._key)
            return chacha.decrypt(info.iv, ciphertext, None)

        else:
            raise ValueError(f"不支持的加密算法: {info.algorithm}")

    # ------------------------------------------------------------------
    # 旧接口兼容（单块加密，每次派生新密钥）
    # ------------------------------------------------------------------
    def encrypt_data(
        self, plaintext: bytes, algorithm: int = ENCRYPTION_AES_256
    ) -> Tuple[bytes, WorldsEncryptionInfo]:
        """旧接口 — 单块加密（每次派生新密钥）。"""
        if not self._key_established:
            info = self.setup(algorithm)
            return self.encrypt_block(plaintext)
        return self.encrypt_block(plaintext)

    def decrypt_data(
        self, ciphertext: bytes, info: WorldsEncryptionInfo
    ) -> bytes:
        """旧接口 — 单块解密。"""
        if not self._key_established:
            self.setup_from_info(info)
        return self.decrypt_block(ciphertext, info)
