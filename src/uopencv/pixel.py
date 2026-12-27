"""UOpenCV の画素アクセス・画像計測・サンプリング Mixin。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import (
    require_finite,
    require_non_negative_int,
    validate_choice,
    validate_coords,
    validate_uint8_channel,
)
from .types import HistogramResult, LineDataResult, ProjectionResult

if TYPE_CHECKING:
    from .core import UOpenCV


class PixelAnalysisMixin:
    """画素アクセス・近傍/ライン計測・ヒストグラム集計・色抽出を提供する Mixin。"""

    def getpixel(self, x: int, y: int) -> np.ndarray | np.generic:
        """指定座標の画素値を取得する。

        FFT 画像 (`_kind == 'fft'`) の場合は複素数データ `_fft_complex[y, x]` を返します。

        Args:
            x (int): X 座標。
            y (int): Y 座標。

        Returns:
            numpy.ndarray | numpy.generic: 指定座標の画素値。
        """
        self._require_loaded()
        x, y = validate_coords(x, y, self.width, self.height)
        if self._kind == "fft":
            self._require_fft()
            return self._fft_complex[y, x].copy()
        val = self._bitmap[y, x]
        return val.copy() if isinstance(val, np.ndarray) else val

    def setpixel(self, x: int, y: int, b: float, g: float = 0, r: float = 0) -> None:
        """指定座標の画素値を設定する。

        画像種別に応じて以下のように格納します:
        - `fft`: `_fft_complex[y, x] = [b, g]`（実部, 虚部）
        - `color`: `_bitmap[y, x] = [b, g, r]`
        - その他（1 チャンネル画像）: `_bitmap[y, x] = b`

        Args:
            x (int): X 座標。
            y (int): Y 座標。
            b (float): B チャンネル値、単チャンネル画素値、または FFT の実部。
            g (float, optional): G チャンネル値、または FFT の虚部。
            r (float, optional): R チャンネル値。
        """
        self._require_loaded()
        x, y = validate_coords(x, y, self.width, self.height)
        if self._kind == "fft":
            self._require_fft()
            b_val = require_finite(b, name="b")
            g_val = require_finite(g, name="g")
            self._fft_complex[y, x] = [b_val, g_val]
        elif self._kind == "color":
            b_val = validate_uint8_channel(b, name="b")
            g_val = validate_uint8_channel(g, name="g")
            r_val = validate_uint8_channel(r, name="r")
            self._bitmap[y, x] = [b_val, g_val, r_val]
        else:
            b_val = validate_uint8_channel(b, name="b")
            self._bitmap[y, x] = b_val

    def get_neighborhood(self, x: int, y: int, radius: int) -> np.ndarray:
        """指定座標を中心とした `(2 * radius + 1) x (2 * radius + 1)` 近傍のデータを取得する。

        画像外にはみ出す領域は 0 で埋められます。
        FFT 画像の場合は `_fft_complex` から抽出します。

        Args:
            x (int): 中心 X 座標。
            y (int): 中心 Y 座標。
            radius (int): 近傍半径（0 以上の整数）。

        Returns:
            numpy.ndarray: 近傍画素データ。2 次元画像は `data[y][x]`、
                3 次元画像は `data[y][x][ch]` でアクセスできます。

        Raises:
            ValueError: `radius` が 0 未満の整数でない場合、または座標が画像範囲外の場合。
        """
        self._require_loaded()
        radius = require_non_negative_int(radius, name="radius")
        x, y = validate_coords(x, y, self.width, self.height)
        if self._kind == "fft":
            self._require_fft()
            src = self._fft_complex
        else:
            src = self._bitmap
        size = 2 * radius + 1
        out_shape = (size, size) if src.ndim == 2 else (size, size, src.shape[2])
        out = np.zeros(out_shape, dtype=src.dtype)

        src_y0 = max(0, y - radius)
        src_y1 = min(self.height, y + radius + 1)
        src_x0 = max(0, x - radius)
        src_x1 = min(self.width, x + radius + 1)

        dst_y0 = src_y0 - (y - radius)
        dst_y1 = dst_y0 + (src_y1 - src_y0)
        dst_x0 = src_x0 - (x - radius)
        dst_x1 = dst_x0 + (src_x1 - src_x0)

        out[dst_y0:dst_y1, dst_x0:dst_x1] = src[src_y0:src_y1, src_x0:src_x1]
        return out

    def get3data(self, x: int, y: int) -> np.ndarray:
        """指定座標を中心とした 3x3 近傍のデータを取得する。

        Args:
            x (int): 中心 X 座標。
            y (int): 中心 Y 座標。

        Returns:
            numpy.ndarray: 3x3 近傍データ。2 次元画像は `data[y][x]`、
                3 次元画像は `data[y][x][B|G|R]` でアクセスできます。
        """
        return self.get_neighborhood(x, y, 1)

    def get7data(self, x: int, y: int) -> np.ndarray:
        """指定座標を中心とした 7x7 近傍のデータを取得する。

        Args:
            x (int): 中心 X 座標。
            y (int): 中心 Y 座標。

        Returns:
            numpy.ndarray: 7x7 近傍データ。2 次元画像は `data[y][x]`、
                3 次元画像は `data[y][x][B|G|R]` でアクセスできます。
        """
        return self.get_neighborhood(x, y, 3)

    def get_line_data(self, bx: int, by: int, ex: int, ey: int) -> LineDataResult:
        """2 点間の線分上の画素データと統計量を取得する。

        Args:
            bx (int): 始点 X 座標。
            by (int): 始点 Y 座標。
            ex (int): 終点 X 座標。
            ey (int): 終点 Y 座標。

        Returns:
            LineDataResult: サンプリング座標、各チャンネルの画素値配列および統計量。
                - 1 チャンネル画像: `value_b`, `stat_b` のみ設定（`*_g`, `*_r` は `None`）
                - FFT 画像: `value_b`（実部）, `value_g`（虚部）を設定（`*_r` は `None`）
                - カラー画像: `value_b`, `value_g`, `value_r` および各統計量を設定

        Raises:
            ValueError: 始点と終点が同じ場合。
        """
        self._require_loaded()
        r = float(np.hypot(ex - bx, ey - by))
        if r == 0.0:
            raise ValueError("始点と終点が同じです")
        n = int(r)

        if self._kind == "fft":
            self._require_fft()
            src = self._fft_complex
        else:
            src = self._bitmap

        xs = np.round(np.linspace(bx, ex, n + 1)).astype(np.intp)
        ys = np.round(np.linspace(by, ey, n + 1)).astype(np.intp)
        in_bounds = (xs >= 0) & (xs < self.width) & (ys >= 0) & (ys < self.height)
        xs = xs[in_bounds]
        ys = ys[in_bounds]

        if len(xs) == 0:
            empty = np.array([])
            empty_stat = self._compute_stats(empty, include_minmax=True)
            if self._kind == "color":
                return LineDataResult(
                    x_axis=xs,
                    y_axis=ys,
                    value_b=empty,
                    stat_b=empty_stat,
                    value_g=empty.copy(),
                    stat_g=empty_stat,
                    value_r=empty.copy(),
                    stat_r=empty_stat,
                )
            if self._kind == "fft":
                return LineDataResult(
                    x_axis=xs,
                    y_axis=ys,
                    value_b=empty,
                    stat_b=empty_stat,
                    value_g=empty.copy(),
                    stat_g=empty_stat,
                )
            return LineDataResult(
                x_axis=xs,
                y_axis=ys,
                value_b=empty,
                stat_b=empty_stat,
            )

        samples = src[ys, xs]

        if self._kind == "color":
            value_b = samples[:, 0]
            value_g = samples[:, 1]
            value_r = samples[:, 2]
            return LineDataResult(
                x_axis=xs,
                y_axis=ys,
                value_b=value_b,
                stat_b=self._compute_stats(value_b, include_minmax=True),
                value_g=value_g,
                stat_g=self._compute_stats(value_g, include_minmax=True),
                value_r=value_r,
                stat_r=self._compute_stats(value_r, include_minmax=True),
            )
        if self._kind == "fft":
            value_b = samples[:, 0]
            value_g = samples[:, 1]
            return LineDataResult(
                x_axis=xs,
                y_axis=ys,
                value_b=value_b,
                stat_b=self._compute_stats(value_b, include_minmax=True),
                value_g=value_g,
                stat_g=self._compute_stats(value_g, include_minmax=True),
            )
        return LineDataResult(
            x_axis=xs,
            y_axis=ys,
            value_b=samples,
            stat_b=self._compute_stats(samples, include_minmax=True),
        )

    def calcHist(self, bx: int = 0, by: int = 0, ex: int | None = None, ey: int | None = None) -> HistogramResult:
        """指定領域のヒストグラムと統計量を集計する。

        引数をすべて省略（0 または `None`）した場合は画像全領域を対象にします。

        Args:
            bx (int, optional): 領域の左上 X 座標。
            by (int, optional): 領域の左上 Y 座標。
            ex (int, optional): 領域の右下 X 座標（排他的）。
            ey (int, optional): 領域の右下 Y 座標（排他的）。

        Returns:
            HistogramResult: 各チャンネルのヒストグラム配列と統計量（`max`/`min` は `None`）。
                1 チャンネル画像の場合、`hist_g`, `stat_g`, `hist_r`, `stat_r` は `None`。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_histograms/py_histogram_begins/py_histogram_begins.html (2022/01/01)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.calcHist` に合わせています。
        """
        bx, by, ex, ey = self._resolve_roi(bx, by, ex, ey)
        roi = self._bitmap[by:ey, bx:ex]
        if self._kind == "color":
            hist_b = cv2.calcHist([roi], [0], None, [256], [0, 256])
            hist_g = cv2.calcHist([roi], [1], None, [256], [0, 256])
            hist_r = cv2.calcHist([roi], [2], None, [256], [0, 256])
            return HistogramResult(
                hist_b=hist_b,
                stat_b=self._compute_stats(roi[:, :, 0], include_minmax=False),
                hist_g=hist_g,
                stat_g=self._compute_stats(roi[:, :, 1], include_minmax=False),
                hist_r=hist_r,
                stat_r=self._compute_stats(roi[:, :, 2], include_minmax=False),
            )
        hist_b = cv2.calcHist([roi], [0], None, [256], [0, 256])
        return HistogramResult(
            hist_b=hist_b,
            stat_b=self._compute_stats(roi, include_minmax=False),
        )

    def _projection_distribution(
        self,
        axis: int,
        bx: int = 0,
        by: int = 0,
        ex: int | None = None,
        ey: int | None = None,
    ) -> ProjectionResult:
        """指定軸方向の周辺分布と統計量を集計する。

        Args:
            axis (int): 集計軸（`0`: 垂直方向/列ごと、`1`: 水平方向/行ごと）。
            bx (int, optional): 領域の左上 X 座標。
            by (int, optional): 領域の左上 Y 座標。
            ex (int | None, optional): 領域の右下 X 座標（排他的）。
            ey (int | None, optional): 領域の右下 Y 座標（排他的）。

        Returns:
            ProjectionResult: 周辺分布の座標配列・各チャンネル合計配列および統計量。
        """
        bx, by, ex, ey = self._resolve_roi(bx, by, ex, ey)
        axis = validate_choice(axis, (0, 1), name="axis")
        roi = self._bitmap[by:ey, bx:ex]

        if axis == 1:
            axis_label = "h"
            coords = np.arange(by, ey, dtype=np.float64)
        else:
            axis_label = "v"
            coords = np.arange(bx, ex, dtype=np.float64)

        sums = roi.sum(axis=axis, dtype=np.float64)
        if self._kind == "color":
            values_b = sums[:, 0].copy()
            values_g = sums[:, 1].copy()
            values_r = sums[:, 2].copy()
            return ProjectionResult(
                axis=axis_label,
                coords=coords,
                values_b=values_b,
                stat_b=self._compute_stats(values_b, include_minmax=True),
                values_g=values_g,
                stat_g=self._compute_stats(values_g, include_minmax=True),
                values_r=values_r,
                stat_r=self._compute_stats(values_r, include_minmax=True),
            )
        return ProjectionResult(
            axis=axis_label,
            coords=coords,
            values_b=sums,
            stat_b=self._compute_stats(sums, include_minmax=True),
        )

    def projection_distribution_h(
        self,
        bx: int = 0,
        by: int = 0,
        ex: int | None = None,
        ey: int | None = None,
    ) -> ProjectionResult:
        """水平方向（行ごと）の周辺分布を集計する。

        引数をすべて省略（0 または `None`）した場合は画像全領域を対象にします。

        Args:
            bx (int, optional): 領域の左上 X 座標。
            by (int, optional): 領域の左上 Y 座標。
            ex (int, optional): 領域の右下 X 座標（排他的）。
            ey (int, optional): 領域の右下 Y 座標（排他的）。

        Returns:
            ProjectionResult: 水平方向の周辺分布データ（`axis='h'`, `coords` は Y 座標）。

        Note:
            https://note.nkmk.me/python-numpy-ndarray-slice/ (2022/01/01)
        """
        return self._projection_distribution(axis=1, bx=bx, by=by, ex=ex, ey=ey)

    def projection_distribution_v(
        self,
        bx: int = 0,
        by: int = 0,
        ex: int | None = None,
        ey: int | None = None,
    ) -> ProjectionResult:
        """垂直方向（列ごと）の周辺分布を集計する。

        引数をすべて省略（0 または `None`）した場合は画像全領域を対象にします。

        Args:
            bx (int, optional): 領域の左上 X 座標。
            by (int, optional): 領域の左上 Y 座標。
            ex (int, optional): 領域の右下 X 座標（排他的）。
            ey (int, optional): 領域の右下 Y 座標（排他的）。

        Returns:
            ProjectionResult: 垂直方向の周辺分布データ（`axis='v'`, `coords` は X 座標）。
        """
        return self._projection_distribution(axis=0, bx=bx, by=by, ex=ex, ey=ey)

    def _sampling_range(
        self,
        lower: Sequence[int | float],
        upper: Sequence[int | float],
        color_space: str,
        log_entry: str,
    ) -> UOpenCV:
        """指定色空間の値域マスクでカラー画像の領域を抽出する。

        Args:
            lower (array-like): 抽出範囲の下限値。
            upper (array-like): 抽出範囲の上限値。
            color_space (str): 色空間（`'BGR'` または `'HSV'`）。
            log_entry (str): 処理履歴に記録する文字列。

        Returns:
            UOpenCV: 抽出結果のカラー画像オブジェクト。

        Raises:
            ValueError: 未対応の色空間が指定された場合。
        """
        self._require_kind("color")
        if color_space == "BGR":
            src = self._bitmap
        elif color_space == "HSV":
            src = cv2.cvtColor(self._bitmap, cv2.COLOR_BGR2HSV)
        else:
            raise ValueError(f"未対応の色空間です: {color_space}")

        img_mask = cv2.inRange(src, tuple(lower), tuple(upper))
        return self._derive(
            cv2.bitwise_and(self._bitmap, self._bitmap, mask=img_mask),  # 元画像とマスクを合成
            log_entry,
        )

    def sampling_bgr(self, lower: Sequence[int | float], upper: Sequence[int | float]) -> UOpenCV:
        """BGR 色空間の範囲指定で領域を抽出する。

        Args:
            lower (array-like): 抽出する色の下限 (B, G, R)（例: `(0, 0, 200)`）。
            upper (array-like): 抽出する色の上限 (B, G, R)（例: `(50, 50, 255)`）。

        Returns:
            UOpenCV: 抽出結果のカラー画像オブジェクト。

        Note:
            https://rikoubou.hatenablog.com/entry/2019/02/21/190310 (2022/01/24)
        """
        return self._sampling_range(
            lower,
            upper,
            color_space="BGR",
            log_entry=f"sampling_bgr(lower={lower}, upper={upper})",
        )

    def sampling_hsv(self, lower: Sequence[int | float], upper: Sequence[int | float]) -> UOpenCV:
        """HSV 色空間の範囲指定で領域を抽出する。

        Args:
            lower (array-like): 抽出する色の下限 (H, S, V)（例: `(30, 153, 255)`）。
            upper (array-like): 抽出する色の上限 (H, S, V)。

        Returns:
            UOpenCV: 抽出結果のカラー画像オブジェクト。

        Note:
            https://rikoubou.hatenablog.com/entry/2019/02/21/190310 (2022/01/24)
        """
        return self._sampling_range(
            lower,
            upper,
            color_space="HSV",
            log_entry=f"sampling_hsv(lower={lower}, upper={upper})",
        )
