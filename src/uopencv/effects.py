"""UOpenCV のアート効果 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_positive_int, validate_int

if TYPE_CHECKING:
    from .core import UOpenCV


class EffectsMixin:
    """油絵風・水彩画風・鉛筆画風・ポスタリゼーションを提供する Mixin。"""

    def oilPainting(self, size: int = 3, dynRatio: int = 5) -> UOpenCV:
        """油絵風の画像に変換する。

        利用には `opencv-contrib-python`（`cv2.xphoto`）が必要です。

        Args:
            size (int, optional): 近接領域のサイズ（1 以上）。
            dynRatio (int, optional): 画像の滑らかさ（1 以上）。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ImportError: `cv2.xphoto` が利用できない場合。
            ValueError: `size` または `dynRatio` が 0 以下の場合。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.xphoto.oilPainting` に合わせています。
        """
        self._require_loaded()
        if not hasattr(cv2, "xphoto"):
            raise ImportError("oilPainting() には opencv-contrib-python が必要です")
        size = require_positive_int(size, name="size")
        dynRatio = require_positive_int(dynRatio, name="dynRatio")
        return self._derive(
            cv2.xphoto.oilPainting(src=self._bitmap, size=size, dynRatio=dynRatio),
            f"oilPainting(size={size}, dynRatio={dynRatio})",
        )

    def stylization(self, sigma_s: float = 60, sigma_r: float = 0.45) -> UOpenCV:
        """水彩画風の画像に変換する。

        カラー画像以外は内部で 3 チャンネル化して処理し、元の種別に戻します。

        Args:
            sigma_s (float, optional): 近接領域のサイズ（0〜200）。
            sigma_r (float, optional): 色空間の平滑化度合い（0〜1）。大きいほど同一色領域が広がります。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Note:
            https://qiita.com/shoku-pan/items/454855a8340962eaa05e#%E6%B3%A8%E9%87%88 (2022/05/16)
        """
        self._require_loaded()
        bitmap = self._apply_bgr_filter(
            lambda bgr: cv2.stylization(src=bgr, dst=None, sigma_s=sigma_s, sigma_r=sigma_r),
            preserve_binary=False,
        )
        return self._derive(bitmap, f"stylization(sigma_s={sigma_s}, sigma_r={sigma_r})")

    def pencilSketch(self, sigma_s: float = 60, sigma_r: float = 0.07, shade_factor: float = 0.1) -> UOpenCV:
        """鉛筆画風の画像に変換する。

        カラー画像の場合はカラー鉛筆画風、それ以外の場合はグレースケールの鉛筆画風を返します。

        Args:
            sigma_s (float, optional): 近接領域のサイズ（0〜200）。
            sigma_r (float, optional): 色空間の平滑化度合い（0〜1）。大きいほど同一色領域が広がります。
            shade_factor (float, optional): 明るさ調整パラメータ（0〜0.1）。小さいほど暗くなります。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Note:
            https://qiita.com/shoku-pan/items/454855a8340962eaa05e#%E6%B3%A8%E9%87%88 (2022/05/16)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.pencilSketch` に合わせています。
        """
        self._require_loaded()

        def _sketch(bgr: np.ndarray) -> np.ndarray:
            """BGR 画像に鉛筆画風変換を適用し、画像種別に応じた結果を返す。

            Args:
                bgr (numpy.ndarray): 入力 BGR 画像配列。

            Returns:
                numpy.ndarray: カラーまたはグレースケールの鉛筆画風画像配列。
            """
            gray_sketch, color_sketch = cv2.pencilSketch(src=bgr, sigma_s=sigma_s, sigma_r=sigma_r, shade_factor=shade_factor)
            return color_sketch if self._kind == "color" else gray_sketch

        bitmap = self._apply_bgr_filter(_sketch, preserve_binary=True)
        return self._derive(
            bitmap,
            f"pencilSketch(sigma_s={sigma_s}, sigma_r={sigma_r}, shade_factor={shade_factor})",
        )

    def posterization(self, n: int = 4) -> UOpenCV:
        """ポスタリゼーション（減色）を行う。

        全チャンネルの階調数を `n` に減色します。

        Args:
            n (int, optional): 減色後の階調数（2〜256 の整数）。

        Returns:
            UOpenCV: 減色後の画像オブジェクト。

        Raises:
            ValueError: `n` が 2〜256 の整数でない場合。

        Note:
            https://qiita.com/ZESSU/items/01b5cefbef7112722f45 (2022/04/21)
        """
        self._require_loaded()
        n = validate_int(n, min_value=2, max_value=256, name="n")
        if n == 256:
            lut = np.arange(256, dtype=np.uint8)
        else:
            lut = ((np.arange(256) * n // 256) * 255 // (n - 1)).astype(np.uint8)
        return self._derive(cv2.LUT(self._bitmap, lut), f"posterization(n={n})")
