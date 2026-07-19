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
WorldsPacker 鈥斺€?Worlds 娓告垙骞冲彴 .worlds 鏍煎紡鏂囦欢鐢熶骇鎵撳寘鍔犲瘑涓€绔欏紡宸ュ叿銆?

鎻愪緵 CLI 鍛戒护琛屽伐鍏凤紝鏀寔锛?
- 灏嗙洰褰曟墦鍖呬负 .worlds 鏍煎紡
- 瑙ｅ寘 .worlds 鏍煎紡涓虹洰褰?
- 鍔犲瘑 / 瑙ｅ瘑 .worlds 鏂囦欢
- 鏌ョ湅 .worlds 鏂囦欢淇℃伅
"""

__version__ = "1.0.0"
__author__ = "WorldsPacker Team"

from .models import WorldsHeader, WorldsEntry, WorldsEncryptionInfo
from .packer import WorldsPacker
from .encrypt import WorldsEncryptor

