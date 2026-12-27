"""UOpenCV のヒストグラム変換・LUT 処理 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_positive_int

if TYPE_CHECKING:
    from .core import UOpenCV


class HistogramMixin:
    """ヒストグラム変換およびルックアップテーブル処理を提供する Mixin。"""

    # ヒストグラム変換

    def equalize_hist_clahe(self, clipLimit: float = 40.0, tile: int = 8) -> UOpenCV:
        """コントラスト制限適応ヒストグラム平坦化 (CLAHE) を行う。

        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            clipLimit (float, optional): コントラスト制限の閾値。大きいほどコントラストが強くなります。
            tile (int, optional): グリッド分割サイズ（1 以上）。大きいと大局的、小さいと部分的に平坦化します。

        Returns:
            UOpenCV: 平坦化後の画像オブジェクト。

        Raises:
            ValueError: `tile` が 0 以下の場合。

        Note:
            - https://qiita.com/yoya/items/a11085f90f555b887cf6 (2022/05/10)
            - https://kp-ft.com/717 (2022/05/10)
        """
        self._require_loaded()
        tile = require_positive_int(tile, name="tile")
        clahe = cv2.createCLAHE(clipLimit=clipLimit, tileGridSize=(tile, tile))
        bitmap = self._apply_to_luminance(clahe.apply)
        return self._derive(bitmap, f"equalize_hist_clahe(clipLimit={clipLimit}, tile={tile})")

    def equalizeHist(self) -> UOpenCV:
        """ヒストグラム平坦化を行う。

        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Returns:
            UOpenCV: 平坦化後の画像オブジェクト。

        Note:
            https://qiita.com/yoya/items/a11085f90f555b887cf6 (2022/01/01)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.equalizeHist` に合わせています。
        """
        self._require_loaded()
        bitmap = self._apply_to_luminance(cv2.equalizeHist)
        return self._derive(bitmap, "equalizeHist()")

    def normalize(self, alpha: float = 0, beta: float = 255, norm_type: int = cv2.NORM_MINMAX) -> UOpenCV:
        """ヒストグラム正規化を行う。

        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            alpha (float, optional): `cv2.NORM_MINMAX` では範囲の下界、
                `cv2.NORM_INF` / `cv2.NORM_L1` / `cv2.NORM_L2` では正規化ノルム値。
            beta (float, optional): `cv2.NORM_MINMAX` では範囲の上界（その他のモードでは未使用）。
            norm_type (int, optional): 正規化方式（デフォルト: `cv2.NORM_MINMAX`）。

        Returns:
            UOpenCV: 正規化後の画像オブジェクト。

        Note:
            - http://opencv.jp/opencv-2svn/cpp/operations_on_arrays.html#cv-normalize (2022/01/02)
            - https://www.codetd.com/ja/article/7031167 (2022/01/02)
        """
        self._require_loaded()
        bitmap = self._apply_to_luminance(lambda ch: cv2.normalize(ch, None, alpha, beta, norm_type))
        return self._derive(bitmap, f"normalize(alpha={alpha}, beta={beta}, type={norm_type})")

    def _stretch_histogram(self, min1: float, max1: float, min2: float, max2: float, log_entry: str) -> UOpenCV:
        """ヒストグラム線形変換を輝度チャンネルに適用する内部ヘルパー。

        Args:
            min1 (float): 変換前の輝度下限。
            max1 (float): 変換前の輝度上限。
            min2 (float): 変換後の輝度下限。
            max2 (float): 変換後の輝度上限。
            log_entry (str): 処理履歴に記録する文字列。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ValueError: `max1 == min1` の場合。
        """
        self._require_loaded()
        if max1 == min1:
            raise ValueError(f"パラメータが不適切(max1 = min1)です: min1={min1}, max1={max1}")
        grad = (max2 - min2) / (max1 - min1)
        x = np.arange(256, dtype=np.float32)
        lut = np.clip(grad * (x - min1) + min2, 0, 255).astype(np.uint8)
        bitmap = self._apply_to_luminance(lambda ch: cv2.LUT(ch, lut))
        return self._derive(bitmap, log_entry)

    def expand_histogram(self, min_val: float, max_val: float) -> UOpenCV:
        """ヒストグラム拡張を行う。

        輝度範囲 `[min_val, max_val]` を `[0, 255]` に線形変換します。
        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            min_val (float): 拡張前の輝度下限。
            max_val (float): 拡張前の輝度上限。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ValueError: `max_val == min_val` の場合。

        Note:
            - https://algorithm.joho.info/image-processing/tone-curve/#toc5 (2022/01/04)
            - https://codezine.jp/article/detail/214 (2022/01/04)
        """
        return self._stretch_histogram(
            min_val,
            max_val,
            0.0,
            255.0,
            log_entry=f"expand_histogram(min={min_val}, max={max_val})",
        )

    def stretch_histogram(self, min1: float, max1: float, min2: float = 0.0, max2: float = 255.0) -> UOpenCV:
        """ヒストグラム伸張を行う。

        `grad = (max2 - min2) / (max1 - min1)`、`y' = grad * (y - min1) + min2` の
        LUT を用いて変換します。カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            min1 (float): 変換前の輝度下限。
            max1 (float): 変換前の輝度上限。
            min2 (float, optional): 変換後の輝度下限。
            max2 (float, optional): 変換後の輝度上限。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ValueError: `max1 == min1` の場合。

        Note:
            「デジタル画像処理入門」、酒井幸一、コロナ社、1997、p.17
        """
        return self._stretch_histogram(
            min1,
            max1,
            min2,
            max2,
            log_entry=f"stretch_histogram(min1={min1}, max1={max1}, min2={min2}, max2={max2})",
        )

    def bitwise_not_brightness(self) -> UOpenCV:
        """輝度のみを反転する。

        カラー画像の場合は輝度チャンネル (YUV の Y) のみを反転します。
        カラー画像以外は `bitwise_not()` と同じ結果になります。

        Returns:
            UOpenCV: 輝度反転後の画像オブジェクト。
        """
        self._require_loaded()
        bitmap = self._apply_to_luminance(cv2.bitwise_not)
        return self._derive(bitmap, "bitwise_not_brightness()")

    def bitwise_not(self) -> UOpenCV:
        """ネガポジ反転を行う。

        すべてのチャンネルのビットを反転します。

        Returns:
            UOpenCV: 反転後の画像オブジェクト。
        """
        self._require_loaded()
        return self._derive(cv2.bitwise_not(self._bitmap), "bitwise_not()")

    def convert_histogram_avg_std(self, avg: float = 128, std: float = 32) -> UOpenCV:
        """輝度の平均と標準偏差を指定してヒストグラムを変換する。

        `y' = (y - mean(y)) * std / std(y) + avg` の LUT を用いて変換します。
        入力画像の標準偏差が 0 の場合は全画素を `clip(avg, 0, 255)` に設定します。
        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            avg (float, optional): 変換後の輝度平均。
            std (float, optional): 変換後の輝度標準偏差。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Note:
            https://lp-tech.net/articles/nCvfb (2022/01/04)
        """
        self._require_loaded()

        def _adjust(ch: np.ndarray) -> np.ndarray:
            """単一チャンネルを指定した平均と標準偏差に線形変換する。

            Args:
                ch (numpy.ndarray): 変換対象の 1 チャンネル画像配列。

            Returns:
                numpy.ndarray: 変換後の 1 チャンネル画像配列。
            """
            cur_std = np.std(ch)
            if cur_std == 0:
                return np.full(ch.shape, np.clip(avg, 0, 255), dtype=np.uint8)
            cur_mean = np.mean(ch)
            x = np.arange(256, dtype=np.float32)
            lut = np.clip(((x - cur_mean) * std) / cur_std + avg, 0, 255).astype(np.uint8)
            return cv2.LUT(ch, lut)

        bitmap = self._apply_to_luminance(_adjust)
        return self._derive(bitmap, f"convert_histogram_avg_std(avg={avg}, std={std})")

    def convert_contrast_brightness(self, alpha: float = 1.0, beta: float = 0.0) -> UOpenCV:
        """輝度のコントラストと明るさを変更する。

        `y' = (alpha * (y - 127) + 127) + beta` の LUT を用いて変換します。
        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。

        Args:
            alpha (float, optional): コントラスト係数。`alpha > 1` で強調、`0 < alpha < 1` で低下。
            beta (float, optional): 明るさオフセット。`beta > 0` で明るく、`beta < 0` で暗くなります。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Note:
            - https://algorithm.joho.info/image-processing/tone-curve/#toc3 (2022/01/04)
            - 「Ｃ言語で学ぶ実践画像処理」、井上誠喜ほか、オーム社、1999、p.71
        """
        self._require_loaded()
        x = np.arange(256, dtype=np.float32)
        lut = np.clip(alpha * (x - 127.0) + 127.0 + beta, 0, 255).astype(np.uint8)
        bitmap = self._apply_to_luminance(lambda ch: cv2.LUT(ch, lut))
        return self._derive(bitmap, f"convert_contrast_brightness(alpha={alpha}, beta={beta})")

    def convertScaleAbs(self, alpha: float = 1.0, beta: float = 0) -> UOpenCV:
        """コントラストと明るさを変更する（全チャンネル対象）。

        すべてのチャンネルに対して `dst = |src * alpha + beta|` を計算します。

        Args:
            alpha (float, optional): コントラスト係数。`alpha > 1` で強調、`0 < alpha < 1` で低下。
            beta (float, optional): 明るさオフセット。`beta > 0` で明るく、`beta < 0` で暗くなります。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Note:
            https://qiita.com/sitar-harmonics/items/2dcc27fc959e42ebbc44 (2022/01/03)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.convertScaleAbs` に合わせています。
        """
        self._require_loaded()
        return self._derive(
            cv2.convertScaleAbs(self._bitmap, alpha=alpha, beta=beta),
            f"convertScaleAbs(alpha={alpha}, beta={beta})",
        )

    def lookup_table(self, lut, comment: str = "-") -> UOpenCV:
        """ルックアップテーブル処理を全チャンネルに適用する。

        Args:
            lut (array-like): 長さ 256 のルックアップテーブル（内部で `np.uint8` に変換・検証）。
            comment (str, optional): 処理履歴に記録するコメント（通常はファイル名）。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ValueError: `lut` の要素数が 256 でない場合。
        """
        self._require_loaded()
        lut = self._validate_lut(lut)
        return self._derive(cv2.LUT(self._bitmap, lut), f"lookup_table(comment={comment})")

    def lookup_table_brightness(self, lut, comment: str = "-") -> UOpenCV:
        """ルックアップテーブル処理を輝度チャンネルのみに適用する。

        カラー画像の場合は輝度チャンネル (YUV の Y) のみに適用します。
        カラー画像以外は `lookup_table()` と同じ結果になります。

        Args:
            lut (array-like): 長さ 256 のルックアップテーブル（内部で `np.uint8` に変換・検証）。
            comment (str, optional): 処理履歴に記録するコメント（通常はファイル名）。

        Returns:
            UOpenCV: 変換後の画像オブジェクト。

        Raises:
            ValueError: `lut` の要素数が 256 でない場合。
        """
        self._require_loaded()
        lut = self._validate_lut(lut)
        bitmap = self._apply_to_luminance(lambda ch: cv2.LUT(ch, lut))
        return self._derive(bitmap, f"lookup_table_brightness(comment={comment})")
