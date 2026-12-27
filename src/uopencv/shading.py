"""UOpenCV のシェーディング補正 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

if TYPE_CHECKING:
    from .core import UOpenCV


class ShadingMixin:
    """シェーディング補正処理を提供する Mixin。"""

    def shading_black(self, black_reference: UOpenCV, offset: float = 128.0) -> UOpenCV:
        """黒基準画像を用いたシェーディング補正を行う。

        `処理後画像 = 処理前画像 - 黒基準画像 + offset` を計算します。

        Args:
            black_reference (UOpenCV): 黒基準画像（同じサイズ・チャンネル数）。
            offset (float, optional): 加算するオフセット値。

        Returns:
            UOpenCV: 補正後のカラー画像オブジェクト。

        Note:
            https://emotionexplorer.blog.fc2.com/blog-entry-158.html (2022/01/27)
        """
        self._require_kind("color")
        self._require_same_size(black_reference, check_channels=True, label="黒基準画像")

        before = self._bitmap.astype(dtype=np.float32)  # 実数計算できるようにする
        black = black_reference._bitmap.astype(dtype=np.float32)
        after = before - black + offset  # シェーディング補正

        return self._derive(
            np.clip(after, 0, 255).astype(dtype=np.uint8),
            f"shading_black(black={black_reference.name}, offset={offset})",
        )

    def shading_white_black(self, white_reference: UOpenCV, black_reference: UOpenCV, multi: float = 255.0) -> UOpenCV:
        """白・黒基準画像を用いたシェーディング補正を行う。

        `処理後画像 = (処理前画像 - 黒基準画像) / (白基準画像 - 黒基準画像) * multi` を計算します。

        Args:
            white_reference (UOpenCV): 白基準画像（同じサイズ・チャンネル数）。
            black_reference (UOpenCV): 黒基準画像（同じサイズ・チャンネル数）。
            multi (float, optional): 倍率。

        Returns:
            UOpenCV: 補正後のカラー画像オブジェクト。

        Raises:
            ValueError: 白基準画像と黒基準画像で同じ輝度のピクセルが存在する場合。

        Note:
            「画像処理応用技術」、田中弘、工業調査会、1989、p.110
        """
        self._require_kind("color")
        self._require_same_size(white_reference, check_channels=True, label="白基準画像")
        self._require_same_size(black_reference, check_channels=True, label="黒基準画像")

        before = self._bitmap.astype(dtype=np.float32)  # 実数計算できるようにする
        white = white_reference._bitmap.astype(dtype=np.float32)
        black = black_reference._bitmap.astype(dtype=np.float32)

        diff = white - black
        if np.any(diff == 0):
            raise ValueError("白画像と黒画像で同じ輝度のピクセルがあります")
        after = multi * (before - black) / diff  # シェーディング補正

        return self._derive(
            np.clip(after, 0, 255).astype(dtype=np.uint8),
            f"shading_white_black(white={white_reference.name}, black={black_reference.name}, multi={multi})",
        )

    def shading_unevenness(self, ksize: int = 31) -> UOpenCV:
        """凹凸係数によるシェーディング補正を行う。

        平均化フィルタ画像で元画像を除算し、255 倍してクリップします。

        Args:
            ksize (int, optional): 平滑化カーネルサイズ（1 以上の奇数。偶数は +1 補正）。

        Returns:
            UOpenCV: 補正後の画像オブジェクト。

        Note:
            - https://kakasi.hatenablog.com/entry/2020/03/02/151053 (2022/05/10)
            - https://www.jstage.jst.go.jp/article/iieej/36/3/36_3_204/_article/-char/ja/ (2022/05/10)
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)

        blur = cv2.blur(self._bitmap, (ksize, ksize))  # 平均化処理を行う
        blur = np.clip(blur, 1, None).astype(np.float32)  # 0で割ることはできない
        img = self._bitmap.astype(np.float32) / blur  # float32 で要素ごとの割り算
        img *= 255.0

        return self._derive(
            np.clip(img, 0, 255).astype(np.uint8),
            f"shading_unevenness(ksize={ksize})",
        )

    def shading_blackhat(self, ksize: int = 15) -> UOpenCV:
        """モルフォロジー演算 (BLACKHAT) を用いたシェーディング補正を行う。

        BLACKHAT 演算の結果をネガポジ反転して返します。

        Args:
            ksize (int, optional): 構造要素のカーネルサイズ（1 以上の奇数。偶数は +1 補正）。

        Returns:
            UOpenCV: 補正後の画像オブジェクト。

        Note:
            https://kakasi.hatenablog.com/entry/2020/03/02/151053 (2022/01/28)
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (ksize, ksize))
        img = cv2.morphologyEx(self._bitmap, cv2.MORPH_BLACKHAT, kernel)  # 背景輝度成分の抽出結果を反転してシェーディング補正
        return self._derive(cv2.bitwise_not(img), f"shading_blackhat(ksize={ksize})")
