"""UOpenCV の空間フィルタ・エッジ強調 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import validate_sobel_params

if TYPE_CHECKING:
    from .core import UOpenCV


class FilterMixin:
    """空間フィルタ・平滑化・鮮鋭化・微分フィルタを提供する Mixin。"""

    def filter2D(self, kernel, offset: float, comment: str = "-") -> UOpenCV:
        """空間フィルタ処理を行う。

        すべてのチャンネルに同じ畳み込みカーネルを適用します。

        Args:
            kernel (numpy.ndarray): 畳み込み演算のカーネル。
            offset (float): 畳み込み演算後に加算する値 (`delta`)。
            comment (str, optional): 処理履歴に記録するコメント。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            https://pystyle.info/opencv-filtering/ (2022/01/06)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.filter2D` に合わせています。
        """
        self._require_loaded()
        return self._derive(
            cv2.filter2D(self._bitmap, -1, kernel, delta=offset),
            f"filter2D(comment={comment})",
        )

    def blur(self, ksize: int = 3) -> UOpenCV:
        """単純平滑化（平均化フィルタ）を行う。

        Args:
            ksize (int, optional): カーネルサイズ（1 以上の奇数。偶数は +1 補正）。

        Returns:
            UOpenCV: 平滑化後の画像オブジェクト。
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        return self._derive(cv2.blur(self._bitmap, (ksize, ksize)), f"blur(ksize={ksize})")

    def medianBlur(self, ksize: int = 3) -> UOpenCV:
        """メディアンフィルタを適用する。

        Args:
            ksize (int, optional): カーネルサイズ（1 以上の奇数。偶数は +1 補正）。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.medianBlur` に合わせています。
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        return self._derive(cv2.medianBlur(self._bitmap, ksize), f"medianBlur(ksize={ksize})")

    def GaussianBlur(self, ksize: int = 5, sigmaX: float = 3) -> UOpenCV:
        """ガウシアンフィルタを適用する。

        Args:
            ksize (int, optional): カーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            sigmaX (float, optional): X 方向のガウス標準偏差。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.GaussianBlur` に合わせています。
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        return self._derive(
            cv2.GaussianBlur(self._bitmap, (ksize, ksize), sigmaX),
            f"GaussianBlur(ksize={ksize}, sigmaX={sigmaX})",
        )

    def unsharp(self, ksize: int = 7, sigmaX: float = 3, k: float = 1) -> UOpenCV:
        """アンシャープフィルタ（エッジを残した鮮鋭化）を適用する。

        元画像からガウシアン平滑化画像を差し引き、定数 `k` 倍して元画像に加算します。

        Args:
            ksize (int, optional): ガウシアンフィルタのカーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            sigmaX (float, optional): ガウシアンフィルタの標準偏差。
            k (float, optional): 差分画像の強調倍率。

        Returns:
            UOpenCV: 鮮鋭化後の画像オブジェクト。

        Note:
            https://qiita.com/tanaka_benkyo/items/2b4460f1cc0ed6a685eb (2022/02/23)
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        img_mean = cv2.GaussianBlur(self._bitmap, (ksize, ksize), sigmaX)
        result = cv2.addWeighted(self._bitmap, 1.0 + k, img_mean, -k, 0.0)
        return self._derive(
            result,
            f"unsharp(ksize={ksize}, sigmaX={sigmaX}, k={k})",
        )

    def bilateralFilter(self, d: int = 15, sigmaColor: float = 25, sigmaSpace: float = 25) -> UOpenCV:
        """バイラテラルフィルタ（エッジ保持平滑化）を適用する。

        Args:
            d (int, optional): フィルタリングに用いる近傍ピクセル直径。
            sigmaColor (float, optional): 色空間に関する標準偏差。大きいほど異なる色を混合して平滑化します。
            sigmaSpace (float, optional): 座標空間に関する標準偏差。大きいほど遠くの画素まで平滑化に影響します。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.bilateralFilter` に合わせています。
        """
        self._require_loaded()
        return self._derive(
            cv2.bilateralFilter(self._bitmap, d, sigmaColor, sigmaSpace),
            f"bilateralFilter(d={d}, sigmaColor={sigmaColor}, sigmaSpace={sigmaSpace})",
        )

    def edgePreservingFilter(self, flags: int = cv2.RECURS_FILTER, sigma_s: float = 3.0, sigma_r: float = 0.1) -> UOpenCV:
        """エッジを保持しつつ平滑化を行うフィルタを適用する。

        Args:
            flags (int, optional): フィルタ種別（`cv2.RECURS_FILTER` または `cv2.NORMCONV_FILTER`）。
            sigma_s (float, optional): 近接領域のサイズ（0〜200）。
            sigma_r (float, optional): 色空間の平滑化度合い（0〜1）。大きいほど同一色領域が広がります。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            https://qiita.com/shoku-pan/items/454855a8340962eaa05e#%E6%B3%A8%E9%87%88 (2022/05/16)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.edgePreservingFilter` に合わせています。
        """
        self._require_loaded()
        return self._derive(
            cv2.edgePreservingFilter(self._bitmap, flags=flags, sigma_s=sigma_s, sigma_r=sigma_r),
            f"edgePreservingFilter(flags={flags}, sigma_s={sigma_s}, sigma_r={sigma_r})",
        )

    def detailEnhance(self, sigma_s: float = 10, sigma_r: float = 0.15) -> UOpenCV:
        """細部強調フィルタを適用する。

        カラー画像以外は内部で 3 チャンネル化して処理し、元の種別に戻します。

        Args:
            sigma_s (float, optional): 近接領域のサイズ（0〜200）。
            sigma_r (float, optional): 色空間の平滑化度合い（0〜1）。大きいほど同一色領域が広がります。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            https://qiita.com/shoku-pan/items/454855a8340962eaa05e#%E6%B3%A8%E9%87%88 (2022/05/16)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.detailEnhance` に合わせています。
        """
        self._require_loaded()
        bitmap = self._apply_bgr_filter(
            lambda bgr: cv2.detailEnhance(bgr, sigma_s=sigma_s, sigma_r=sigma_r),
            preserve_binary=True,
        )
        return self._derive(bitmap, f"detailEnhance(sigma_s={sigma_s}, sigma_r={sigma_r})")

    def fastNlMeansDenoising(self, h: float = 10, hColor: float = 10, templateWindowSize: int = 7, searchWindowSize: int = 21) -> UOpenCV:
        """ノンローカルミーンフィルタ (Non-Local Means Filter) によるノイズ除去を行う。

        カラー画像では `cv2.fastNlMeansDenoisingColored()`、それ以外では
        `cv2.fastNlMeansDenoising()` を使用します。

        Args:
            h (float, optional): 輝度成分のノイズ除去強度。
            hColor (float, optional): 色成分のノイズ除去強度（カラー画像のみ有効）。
            templateWindowSize (int, optional): 重み計算に用いるテンプレートパッチサイズ（奇数。偶数は +1 補正）。
            searchWindowSize (int, optional): 平均計算に用いる探索ウィンドウサイズ（奇数。偶数は +1 補正）。

        Returns:
            UOpenCV: ノイズ除去後の画像オブジェクト。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.fastNlMeansDenoising` に合わせています。
        """
        self._require_loaded()
        templateWindowSize = self._ensure_odd(templateWindowSize, min_value=1, name="templateWindowSize")
        searchWindowSize = self._ensure_odd(searchWindowSize, min_value=1, name="searchWindowSize")
        if self._kind == "color":
            bitmap = cv2.fastNlMeansDenoisingColored(
                self._bitmap, dst=None, h=h, hColor=hColor, templateWindowSize=templateWindowSize, searchWindowSize=searchWindowSize
            )
        else:
            bitmap = cv2.fastNlMeansDenoising(
                self._bitmap, dst=None, h=h, templateWindowSize=templateWindowSize, searchWindowSize=searchWindowSize
            )
        return self._derive(
            bitmap,
            f"fastNlMeansDenoising(h={h}, hColor={hColor}, templateWindowSize={templateWindowSize}, searchWindowSize={searchWindowSize})",
        )

    def Sobel(self, dx: int = 1, dy: int = 0, ksize: int = 3, offset: float = 128) -> UOpenCV:
        """Sobel フィルタ（1 次微分フィルタ）を適用する。

        `cv2.CV_32F` で微分計算後、`offset` を加算して 0〜255 にクリップします。

        Args:
            dx (int, optional): X 方向の微分次数。
            dy (int, optional): Y 方向の微分次数。
                例: `(1, 0)` で横方向、`(0, 1)` で縦方向、`(1, 1)` で斜め方向の輪郭検出。
            ksize (int, optional): カーネルサイズ（1〜7 の奇数、または Scharr フィルタの `-1` / `cv2.FILTER_SCHARR`）。
            offset (float, optional): 計算結果に加算する値。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            http://whitewell.sakura.ne.jp/OpenCV/py_tutorials/py_imgproc/py_gradients/py_gradients.html (2022/02/01)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.Sobel` に合わせています。
        """
        self._require_loaded()
        dx, dy, ksize = validate_sobel_params(dx, dy, ksize, scharr_ksize=cv2.FILTER_SCHARR)
        sobel = cv2.Sobel(self._bitmap, cv2.CV_32F, dx, dy, ksize=ksize)
        return self._derive(
            np.clip(sobel + offset, 0, 255).astype(np.uint8),
            f"Sobel(dx={dx}, dy={dy}, ksize={ksize}, offset={offset})",
        )

    def Laplacian(self, ksize: int = 3, offset: float = 128) -> UOpenCV:
        """Laplacian フィルタ（2 次微分フィルタ）を適用する。

        `cv2.CV_32F` で微分計算後、`offset` を加算して 0〜255 にクリップします。

        Args:
            ksize (int, optional): カーネルサイズ（1〜31 の奇数。偶数は +1 補正）。
            offset (float, optional): 計算結果に加算する値。

        Returns:
            UOpenCV: フィルタ適用後の画像オブジェクト。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.Laplacian` に合わせています。
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1, max_value=31, name="ksize")
        lap = cv2.Laplacian(self._bitmap, cv2.CV_32F, None, ksize=ksize)
        return self._derive(
            np.clip(lap + offset, 0, 255).astype(np.uint8),
            f"Laplacian(ksize={ksize}, offset={offset})",
        )
