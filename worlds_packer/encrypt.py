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
WorldsPacker 鈥?鍔犲瘑 / 瑙ｅ瘑妯″潡

鏀寔鐨勫姞瀵嗙畻娉?
  - AES-128-GCM
  - AES-256-GCM
  - ChaCha20-Poly1305

瀵嗛挜娲剧敓浣跨敤 PBKDF2-HMAC-SHA256銆?
鏁翠釜褰掓。浣跨敤鍚屼竴涓瘑閽ワ紙鍗曚竴鐩愬€硷級锛屾瘡涓枃浠朵娇鐢ㄧ嫭绔?IV銆?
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

# 鈹€鈹€鈹€ 鍙€夊姞瀵嗗簱 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

PBKDF2_ITERATIONS = 600_000
SALT_SIZE = 16
IV_SIZE_AES = 12  # GCM 鎺ㄨ崘 12 瀛楄妭 nonce
IV_SIZE_CHACHA = 12


# ======================================================================
# 瀵嗛挜娲剧敓
# ======================================================================
def derive_key(
    password: str,
    salt: bytes,
    key_length: int = 32,
    iterations: int = PBKDF2_ITERATIONS,
) -> bytes:
    """浣跨敤 PBKDF2-HMAC-SHA256 浠庡瘑鐮佹淳鐢熷瘑閽ャ€?""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=key_length
    )


# ======================================================================
# 鍔犺В瀵嗗疄鐜?
# ======================================================================
class WorldsEncryptor:
    """澶勭悊 .worlds 鏂囦欢鐨勬暟鎹姞瑙ｅ瘑銆?

    鏁翠釜褰掓。浣跨敤缁熶竴鐩愬€兼淳鐢熶竴鎶婂瘑閽ワ紝姣忎釜鏂囦欢鍧椾娇鐢ㄧ嫭绔?IV銆?
    """

    def __init__(self, password: str):
        self.password = password
        self._key: Optional[bytes] = None
        self._salt: bytes = b""
        self._algorithm: int = ENCRYPTION_NONE
        self._key_established: bool = False

    def setup(self, algorithm: int = ENCRYPTION_AES_256) -> WorldsEncryptionInfo:
        """鍒濆鍖栧姞瀵嗕笂涓嬫枃锛氱敓鎴愮洂鍊煎苟娲剧敓瀵嗛挜銆傝繑鍥炲姞瀵嗗厓淇℃伅锛堝惈鐩愬€硷級銆?""
        if algorithm == ENCRYPTION_NONE:
            self._key_established = True
            self._algorithm = ENCRYPTION_NONE
            return WorldsEncryptionInfo(algorithm=ENCRYPTION_NONE)

        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError(
                "鍔犲瘑闇€瑕?'cryptography' 搴撱€傝鎵ц: pip install cryptography"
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
        """浠庡凡鏈夊姞瀵嗗厓淇℃伅锛堜粠鏂囦欢璇诲彇锛夊缓绔嬭В瀵嗕笂涓嬫枃銆?""
        if info.algorithm == ENCRYPTION_NONE:
            self._key_established = True
            self._algorithm = ENCRYPTION_NONE
            return

        if not HAS_CRYPTOGRAPHY:
            raise RuntimeError(
                "瑙ｅ瘑闇€瑕?'cryptography' 搴撱€傝鎵ц: pip install cryptography"
            )

        self._salt = info.key_salt
        self._algorithm = info.algorithm
        key_len = 16 if info.algorithm == ENCRYPTION_AES_128 else 32
        self._key = derive_key(self.password, self._salt, key_len)
        self._key_established = True

    # ------------------------------------------------------------------
    # 鍔犲瘑锛堜娇鐢ㄥ凡寤虹珛鐨勫瘑閽?+ 闅忔満 IV锛?
    # ------------------------------------------------------------------
    def encrypt_block(
        self, plaintext: bytes
    ) -> Tuple[bytes, WorldsEncryptionInfo]:
        """浣跨敤宸插缓绔嬬殑瀵嗛挜鍔犲瘑涓€涓暟鎹潡锛岃繑鍥?(瀵嗘枃, 璇ュ潡鐨勫姞瀵嗗厓淇℃伅)銆?""
        if not self._key_established:
            raise RuntimeError("璇峰厛璋冪敤 setup() 寤虹珛鍔犲瘑涓婁笅鏂?)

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
            raise ValueError(f"涓嶆敮鎸佺殑鍔犲瘑绠楁硶: {self._algorithm}")

    # ------------------------------------------------------------------
    # 瑙ｅ瘑锛堜娇鐢ㄥ凡寤虹珛鐨勫瘑閽?+ 鍧楀搴旂殑 IV锛?
    # ------------------------------------------------------------------
    def decrypt_block(
        self, ciphertext: bytes, info: WorldsEncryptionInfo
    ) -> bytes:
        """浣跨敤宸插缓绔嬬殑瀵嗛挜瑙ｅ瘑涓€涓暟鎹潡銆?""
        if not self._key_established:
            raise RuntimeError("璇峰厛璋冪敤 setup_from_info() 寤虹珛瑙ｅ瘑涓婁笅鏂?)

        if info.algorithm == ENCRYPTION_NONE:
            return ciphertext

        if info.algorithm in (ENCRYPTION_AES_128, ENCRYPTION_AES_256):
            aesgcm = AESGCM(self._key)
            return aesgcm.decrypt(info.iv, ciphertext, None)

        elif info.algorithm == ENCRYPTION_CHACHA20:
            chacha = ChaCha20Poly1305(self._key)
            return chacha.decrypt(info.iv, ciphertext, None)

        else:
            raise ValueError(f"涓嶆敮鎸佺殑鍔犲瘑绠楁硶: {info.algorithm}")

    # ------------------------------------------------------------------
    # 鏃ф帴鍙ｅ吋瀹癸紙鍗曞潡鍔犲瘑锛屾瘡娆℃淳鐢熸柊瀵嗛挜锛?
    # ------------------------------------------------------------------
    def encrypt_data(
        self, plaintext: bytes, algorithm: int = ENCRYPTION_AES_256
    ) -> Tuple[bytes, WorldsEncryptionInfo]:
        """鏃ф帴鍙?鈥?鍗曞潡鍔犲瘑锛堟瘡娆℃淳鐢熸柊瀵嗛挜锛夈€?""
        if not self._key_established:
            info = self.setup(algorithm)
            return self.encrypt_block(plaintext)
        return self.encrypt_block(plaintext)

    def decrypt_data(
        self, ciphertext: bytes, info: WorldsEncryptionInfo
    ) -> bytes:
        """鏃ф帴鍙?鈥?鍗曞潡瑙ｅ瘑銆?""
        if not self._key_established:
            self.setup_from_info(info)
        return self.decrypt_block(ciphertext, info)

