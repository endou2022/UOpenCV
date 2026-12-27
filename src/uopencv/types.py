"""UOpenCV で共有するデータクラスおよび定数定義。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

import cv2
import numpy as np

if TYPE_CHECKING:
    from .core import UOpenCV


@dataclass(frozen=True)
class LookupTableData:
    """ルックアップテーブル TOML ファイルの読み込み結果。"""

    lut: np.ndarray
    name: str
    description: str


@dataclass(frozen=True)
class Filter2DData:
    """空間フィルタ TOML ファイルの読み込み結果。"""

    multiplier: float
    divisor: float
    kernel: np.ndarray
    offset: float
    name: str
    description: str


@dataclass(frozen=True)
class ChannelStats:
    """単一チャンネルの基本統計量。"""

    mean: float
    std: float
    median: float
    max: float | None = None
    min: float | None = None


@dataclass(frozen=True)
class LineDataResult:
    """get_line_data() の計測結果。"""

    x_axis: np.ndarray
    y_axis: np.ndarray
    value_b: np.ndarray
    stat_b: ChannelStats
    value_g: np.ndarray | None = None
    stat_g: ChannelStats | None = None
    value_r: np.ndarray | None = None
    stat_r: ChannelStats | None = None


@dataclass(frozen=True)
class HistogramResult:
    """calcHist() の計測結果。"""

    hist_b: np.ndarray
    stat_b: ChannelStats
    hist_g: np.ndarray | None = None
    stat_g: ChannelStats | None = None
    hist_r: np.ndarray | None = None
    stat_r: ChannelStats | None = None


@dataclass(frozen=True)
class ProjectionResult:
    """projection_distribution_h() / projection_distribution_v() の計測結果。"""

    axis: Literal["h", "v"]
    coords: np.ndarray
    values_b: np.ndarray
    stat_b: ChannelStats
    values_g: np.ndarray | None = None
    stat_g: ChannelStats | None = None
    values_r: np.ndarray | None = None
    stat_r: ChannelStats | None = None


@dataclass(frozen=True)
class HoughCirclesResult:
    """HoughCircles() の検出結果。"""

    image: UOpenCV
    circles: np.ndarray | None


@dataclass(frozen=True)
class LineDetectionResult:
    """線分検出メソッドの共通検出結果（`(x1, y1, x2, y2)` 形式）。

    対象: HoughLinesP, FastLineDetector, LineSegmentDetector
    """

    image: UOpenCV
    lines: np.ndarray | None


@dataclass(frozen=True)
class HoughLinesDetectionResult:
    """HoughLines() の直線検出結果（`(rho, theta)` 極座標形式）。"""

    image: UOpenCV
    lines: np.ndarray | None


@dataclass(frozen=True)
class ContoursResult:
    """findContours() の検出結果。"""

    image: UOpenCV
    contours: tuple[np.ndarray, ...]
    select_contours: list[np.ndarray]
    hierarchy: np.ndarray | None


@dataclass(frozen=True)
class LabelingResult:
    """labeling_paint() / labeling_overlay() のラベリング結果。"""

    image: UOpenCV
    num: int
    labels: np.ndarray
    selected_stats: np.ndarray
    selected_centroids: np.ndarray


@dataclass(frozen=True)
class ThresholdResult:
    """threshold() の 2 値化結果。"""

    image: UOpenCV
    threshold_value: float


# 色空間分離テーブル: code -> (cv2.cvtColorコード or None, チャンネルインデックス)
_COLOR_CHANNELS: Mapping[str, tuple[int | None, int]] = MappingProxyType(
    {
        "X(XYZ)": (cv2.COLOR_BGR2XYZ, 0),
        "Y(XYZ)": (cv2.COLOR_BGR2XYZ, 1),
        "Z(XYZ)": (cv2.COLOR_BGR2XYZ, 2),
        "Y(YCrCb)": (cv2.COLOR_BGR2YCrCb, 0),
        "Cr(YCrCb)": (cv2.COLOR_BGR2YCrCb, 1),
        "Cb(YCrCb)": (cv2.COLOR_BGR2YCrCb, 2),
        "H(HSV)": (cv2.COLOR_BGR2HSV_FULL, 0),
        "S(HSV)": (cv2.COLOR_BGR2HSV_FULL, 1),
        "V(HSV)": (cv2.COLOR_BGR2HSV_FULL, 2),
        "H(HLS)": (cv2.COLOR_BGR2HLS_FULL, 0),
        "L(HLS)": (cv2.COLOR_BGR2HLS_FULL, 1),
        "S(HLS)": (cv2.COLOR_BGR2HLS_FULL, 2),
        "L(Lab)": (cv2.COLOR_BGR2Lab, 0),
        "a(Lab)": (cv2.COLOR_BGR2Lab, 1),
        "b(Lab)": (cv2.COLOR_BGR2Lab, 2),
        "L(Luv)": (cv2.COLOR_BGR2Luv, 0),
        "u(Luv)": (cv2.COLOR_BGR2Luv, 1),
        "v(Luv)": (cv2.COLOR_BGR2Luv, 2),
        "Y(YUV)": (cv2.COLOR_BGR2YUV, 0),
        "U(YUV)": (cv2.COLOR_BGR2YUV, 1),
        "V(YUV)": (cv2.COLOR_BGR2YUV, 2),
        "B(BGR)": (None, 0),
        "G(BGR)": (None, 1),
        "R(BGR)": (None, 2),
    }
)

# 画像間二項演算ディスパッチテーブル
_BINARY_OPS: Mapping[str, Callable[[np.ndarray, np.ndarray], np.ndarray]] = MappingProxyType(
    {
        "ADD": cv2.add,
        "SUB": cv2.subtract,
        "MUL": cv2.multiply,
        "DIV": cv2.divide,
        "ABS": cv2.absdiff,
        "MAX": cv2.max,
        "MIN": cv2.min,
        "AND": cv2.bitwise_and,
        "OR": cv2.bitwise_or,
        "XOR": cv2.bitwise_xor,
    }
)

# TOML マトリクス読み込み用データ型マップ
_TOML_DTYPE_MAP: Mapping[str, type[np.generic]] = MappingProxyType(
    {
        "uint8": np.uint8,
        "int8": np.int8,
        "uint16": np.uint16,
        "int16": np.int16,
        "int32": np.int32,
        "float32": np.float32,
        "float64": np.float64,
    }
)
