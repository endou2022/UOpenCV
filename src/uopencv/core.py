"""UOpenCV 本体クラス。"""

# 画像処理用ビットマップクラス
# (C)Copyright 2004-2026 Y.Endou All rights reserved

from __future__ import annotations

from collections.abc import Callable, Mapping
from importlib.metadata import PackageNotFoundError, version
from typing import ClassVar

import cv2
import numpy as np

from ._validators import (
    ensure_odd,
    require_fft,
    require_kind,
    require_loaded,
    require_positive_int,
    require_same_size,
    resolve_roi,
    validate_lut,
)
from .arithmetic import ArithmeticMixin
from .binary import BinaryMixin
from .edge import EdgeDetectionMixin
from .effects import EffectsMixin
from .filter import FilterMixin
from .histogram import HistogramMixin
from .io import IOMixin
from .morphology import MorphologyMixin
from .pixel import PixelAnalysisMixin
from .shading import ShadingMixin
from .transform import TransformMixin
from .types import _BINARY_OPS, _COLOR_CHANNELS, _TOML_DTYPE_MAP, ChannelStats

try:
    __version__ = version("uopencv")
except PackageNotFoundError:
    __version__ = "2.0.0"


class UOpenCV(
    IOMixin,
    PixelAnalysisMixin,
    TransformMixin,
    ShadingMixin,
    HistogramMixin,
    FilterMixin,
    MorphologyMixin,
    EdgeDetectionMixin,
    EffectsMixin,
    BinaryMixin,
    ArithmeticMixin,
):
    """OpenCV (opencv-contrib-python) をラップした画像処理クラス。"""

    # クラス変数の定義
    __soft_name__ = "UOpenCV"
    __version__ = __version__
    __description__ = "opencv-contrib-pythonのラッパークラス"
    __copyright__ = "(C)Copyright 2004-2026 Y.Endou All rights reserved"

    # 共有定数テーブル（後方互換のためクラス属性としても公開）
    _COLOR_CHANNELS: ClassVar[Mapping[str, tuple[int | None, int]]] = _COLOR_CHANNELS
    _BINARY_OPS: ClassVar[Mapping[str, Callable[[np.ndarray, np.ndarray], np.ndarray]]] = _BINARY_OPS
    _TOML_DTYPE_MAP: ClassVar[Mapping[str, type[np.generic]]] = _TOML_DTYPE_MAP

    def __init__(self, filename: str | None = None) -> None:
        """コンストラクタ。

        Args:
            filename (str, optional): 読み込む画像ファイル名。指定した場合は `imread()` を実行します。
        """
        # (疑似)プロテクテッド変数=外部からアクセスできてしまう
        # プログラムからはプロパティーで参照する
        self._bitmap: np.ndarray | None = None  # opencvの画像データ
        self._name: str = ""  # 画像名
        self._kind: str = "no_data"  # 画像種別 enum('no_data','color','gray','binary','fft',...)
        self._log: list[str] = []  # 処理履歴
        self._fft_complex: np.ndarray | None = None  # FFT 変換済み複素数データ
        if filename is not None:
            self.imread(filename)

    def __repr__(self) -> str:
        """デバッグ用の文字列表現を返す。

        Returns:
            str: 画像名・種別・形状を含む文字列表現。
        """
        return f"UOpenCV(name={self._name!r}, kind={self._kind!r}, shape={self.shape!r})"

    # プロパティー
    @property
    def bitmap(self) -> np.ndarray | None:
        """OpenCV の画像データ配列を返す。"""
        return self._bitmap

    @property
    def name(self) -> str:
        """画像名を返す。"""
        return self._name

    @property
    def kind(self) -> str:
        """画像種別（`'no_data'`, `'color'`, `'gray'`, `'binary'`, `'fft'` など）を返す。"""
        return self._kind

    @property
    def shape(self) -> tuple[int, ...] | None:
        """画像データの形状 (`shape`) を返す。未読み込みの場合は `None`。"""
        if self._bitmap is None:
            return None
        return self._bitmap.shape

    @property
    def width(self) -> int:
        """画像の幅（ピクセル数）を返す。未読み込みの場合は `0`。"""
        if self._bitmap is None:
            return 0
        return self._bitmap.shape[1]

    @property
    def height(self) -> int:
        """画像の高さ（ピクセル数）を返す。未読み込みの場合は `0`。"""
        if self._bitmap is None:
            return 0
        return self._bitmap.shape[0]

    @property
    def ndim(self) -> int:
        """画像データ配列の次元数を返す。未読み込みの場合は `0`。"""
        if self._bitmap is None:
            return 0
        return self._bitmap.ndim

    @property
    def log(self) -> list[str]:
        """これまでの処理履歴リストを返す。"""
        return self._log

    @property
    def channel(self) -> int:
        """画像のチャンネル数を返す。未読み込みの場合は `0`。"""
        if self._bitmap is None:
            return 0
        if len(self._bitmap.shape) == 2:
            return 1
        return self._bitmap.shape[2]  # 3次元配列の第3要素数（色空間によりチャンネル数以外の場合あり）

    # 内部バリデーション・ヘルパー
    def _require_loaded(self) -> None:
        """画像が読み込まれていることを検証する。"""
        require_loaded(self._bitmap)

    def _require_kind(self, *kinds: str, message: str | None = None) -> None:
        """画像が読み込み済みで、指定された種別のいずれかであることを検証する。

        Args:
            *kinds (str): 許可する画像種別。
            message (str | None, optional): 検証失敗時のエラーメッセージ。
        """
        require_kind(self._bitmap, self._kind, *kinds, message=message)

    def _require_fft(self) -> None:
        """画像が FFT 変換済みであり、複素数データを保持していることを検証する。"""
        require_fft(self._bitmap, self._kind, self._fft_complex is not None)

    def _require_same_size(
        self,
        other: UOpenCV,
        check_channels: bool = False,
        label: str = "比較対象画像",
    ) -> None:
        """自身と対象画像が同じサイズであることを検証する。

        Args:
            other (UOpenCV): 比較対象の画像オブジェクト。
            check_channels (bool, optional): チャンネル数の一致も検証する場合は `True`。
            label (str, optional): エラーメッセージに使用する比較対象画像のラベル。
        """
        other_bitmap = None if other is None else other._bitmap
        require_same_size(self._bitmap, other_bitmap, check_channels=check_channels, label=label)

    def _derived_kind(self) -> str:
        """派生画像に引き継ぐ画像種別を返す。

        Returns:
            str: `_kind` が `'fft'` の場合は `'gray'`、それ以外は現在の `_kind`。
        """
        return "gray" if self._kind == "fft" else self._kind

    def _derive(
        self,
        bitmap: np.ndarray,
        log_entry: str,
        kind: str | None = None,
        name: str | None = None,
    ) -> UOpenCV:
        """現在の画像情報を引き継ぎ、処理履歴を追記した派生画像を生成する。

        Args:
            bitmap (numpy.ndarray): 新しい画像データ配列。
            log_entry (str): 処理履歴に追加する文字列。
            kind (str | None, optional): 派生画像の種別。`None` の場合は `_derived_kind()` を使用します。
            name (str | None, optional): 派生画像の名前。`None` の場合は現在の `_name` を引き継ぎます。

        Returns:
            UOpenCV: 生成された派生画像オブジェクト。
        """
        derived = UOpenCV()
        derived._bitmap = bitmap
        derived._name = self._name if name is None else name
        derived._kind = self._derived_kind() if kind is None else kind
        derived._log = [*self._log, log_entry]
        return derived

    def _apply_to_luminance(self, func: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
        """輝度チャンネルに対して処理関数を適用する。

        カラー画像の場合は YUV 色空間に変換して Y チャンネルのみに `func` を適用し、
        BGR に戻します。それ以外の場合は画像全体に直接適用します。

        Args:
            func (Callable[[numpy.ndarray], numpy.ndarray]): 1 チャンネル配列を受け取り変換結果を返す関数。

        Returns:
            numpy.ndarray: 処理後の画像データ配列。
        """
        if self._kind == "color":
            yuv = cv2.cvtColor(self._bitmap, cv2.COLOR_BGR2YUV)
            y, u, v = cv2.split(yuv)
            y_processed = func(y)
            return cv2.cvtColor(cv2.merge((y_processed, u, v)), cv2.COLOR_YUV2BGR)
        return func(self._bitmap)

    def _to_gray_array(self, copy: bool = False) -> np.ndarray:
        """画像データをグレースケール配列として取得する。

        Args:
            copy (bool, optional): すでに 1 チャンネル画像の場合に配列をコピーするかどうか。

        Returns:
            numpy.ndarray: グレースケールの画像データ配列。
        """
        if self._kind == "color":
            return cv2.cvtColor(self._bitmap, cv2.COLOR_BGR2GRAY)
        return self._bitmap.copy() if copy else self._bitmap

    def _to_bgr_array(self, copy: bool = True) -> np.ndarray:
        """画像データを BGR 配列として取得する。

        Args:
            copy (bool, optional): すでにカラー画像の場合に配列をコピーするかどうか。

        Returns:
            numpy.ndarray: 3 チャンネル (BGR) の画像データ配列。
        """
        if self._kind == "color":
            return self._bitmap.copy() if copy else self._bitmap
        return cv2.cvtColor(self._bitmap, cv2.COLOR_GRAY2BGR)

    def _apply_bgr_filter(
        self,
        func: Callable[[np.ndarray], np.ndarray],
        preserve_binary: bool = False,
    ) -> np.ndarray:
        """BGR 入力を必要とするフィルタ関数を現在の画像種別に合わせて適用する。

        カラー画像以外の場合は一時的に BGR へ変換してから `func` を適用し、
        戻り値が 3 チャンネルであればグレースケールへ戻します。

        Args:
            func (Callable[[numpy.ndarray], numpy.ndarray]): BGR 画像配列を処理する関数。
            preserve_binary (bool, optional): `True` かつ 2 値画像の場合に結果を再 2 値化するかどうか。

        Returns:
            numpy.ndarray: フィルタ適用後の画像データ配列。
        """
        if self._kind == "color":
            return func(self._bitmap)
        bgr = cv2.cvtColor(self._bitmap, cv2.COLOR_GRAY2BGR)
        result = func(bgr)
        if result.ndim == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        if preserve_binary and self._kind == "binary":
            _, result = cv2.threshold(result, 128, 255, cv2.THRESH_BINARY)
        return result

    @staticmethod
    def _ensure_odd(value: int, min_value: int = 1, max_value: int | None = None, name: str = "ksize") -> int:
        """値を奇数に正規化し、指定範囲内であることを検証する。

        Args:
            value (int): 検証・補正する整数値。
            min_value (int, optional): 最小値。
            max_value (int | None, optional): 最大値。`None` の場合は上限なし。
            name (str, optional): エラーメッセージに使用する引数名。

        Returns:
            int: 範囲内の奇数。
        """
        return ensure_odd(value, min_value=min_value, max_value=max_value, name=name)

    @staticmethod
    def _compute_stats(arr: np.ndarray, include_minmax: bool = True) -> ChannelStats:
        """配列の基本統計量（平均・標準偏差・中央値、任意で最大・最小）を計算する。

        空配列の場合はすべて `float('nan')` の `ChannelStats` を返します。

        Args:
            arr (numpy.ndarray): 統計量を計算する配列。
            include_minmax (bool, optional): 最大値・最小値を結果に含めるかどうか。

        Returns:
            ChannelStats: 計算された統計量オブジェクト。
        """
        if arr.size == 0:
            nan = float("nan")
            if include_minmax:
                return ChannelStats(mean=nan, std=nan, median=nan, max=nan, min=nan)
            return ChannelStats(mean=nan, std=nan, median=nan)
        mean = float(np.mean(arr))
        std = float(np.std(arr))
        median = float(np.median(arr))
        if include_minmax:
            return ChannelStats(mean=mean, std=std, median=median, max=float(np.max(arr)), min=float(np.min(arr)))
        return ChannelStats(mean=mean, std=std, median=median)

    @staticmethod
    def _draw_segments(canvas: np.ndarray, lines, color, thickness: int = 1) -> np.ndarray:
        """線分群を画像配列上に描画する。

        Args:
            canvas (numpy.ndarray): | 対象の画像配列。
            lines (array-like | None): `(x1, y1, x2, y2)` を要素に持つ線分データ。`None` や空の場合は何も| しません。
            color (tuple[int, ...] | int): | 色。
            thickness (int, optional): 線の太さ。

        Returns:
            numpy.ndarray: 線分を| した画像配列（`canvas` と同一オブジェクト）。
        """
        if lines is None:
            return canvas
        segments = np.asarray(lines)
        if segments.size == 0:
            return canvas
        for x1, y1, x2, y2 in segments.reshape(-1, 4):
            cv2.line(canvas, (int(x1), int(y1)), (int(x2), int(y2)), color, thickness)
        return canvas

    def _resolve_roi(self, bx: int = 0, by: int = 0, ex: int | None = None, ey: int | None = None) -> tuple[int, int, int, int]:
        """ROI（関心領域）座標を検証し、画像範囲内の `(bx, by, ex, ey)` を返す。

        Args:
            bx (int, optional): 左上 X 座標。
            by (int, optional): 左上 Y 座標。
            ex (int | None, optional): 右下 X 座標（排他的）。`None` の場合は画像幅。
            ey (int | None, optional): 右下 Y 座標（排他的）。`None` の場合は画像高さ。

        Returns:
            tuple[int, int, int, int]: 検証済みの `(bx, by, ex, ey)`。
        """
        return resolve_roi(self._bitmap, bx, by, ex, ey)

    @staticmethod
    def _validate_lut(lut) -> np.ndarray:
        """ルックアップテーブルを検証し、長さ 256 の `np.uint8` 配列として返す。

        Args:
            lut (array-like): 検証対象のルックアップテーブル。

        Returns:
            numpy.ndarray: 検証済みの `np.uint8` 配列（要素数 256）。
        """
        return validate_lut(lut)

    # 画像生成
    @classmethod
    def from_array(cls, bitmap: np.ndarray, kind: str = "color", name: str = "") -> UOpenCV:
        """NumPy 配列から `UOpenCV` インスタンスを生成する。

        Args:
            bitmap (numpy.ndarray): 画像データ配列（コピーせず参照せず、コピーして保持します）。
            kind (str, optional): 画像種別（`'color'`, `'gray'`, `'binary'` など）。
            name (str, optional): 画像名。

        Returns:
            UOpenCV: 生成された画像オブジェクト。

        Raises:
            TypeError: `bitmap` が `numpy.ndarray` でない場合。
        """
        if not isinstance(bitmap, np.ndarray):
            raise TypeError(f"bitmap は numpy.ndarray で指定してください: {type(bitmap).__name__}")
        instance = cls()
        instance._bitmap = bitmap.copy()
        instance._name = name
        instance._kind = kind
        instance._log = [f"from_array(shape={bitmap.shape}, kind={kind!r})"]
        return instance

    @staticmethod
    def blank_image(height: int, width: int, color: int = 0) -> UOpenCV:
        """高さと幅を指定して単色のカラー画像を生成する。

        Args:
            height (int): 画像の高さ（1 以上）。
            width (int): 画像の幅（1 以上）。
            color (int, optional): 塗りつぶす画素値（全チャンネル共通）。

        Returns:
            UOpenCV: 生成されたカラー画像オブジェクト（`kind='color'`）。

        Raises:
            ValueError: `height` または `width` が 0 以下の場合。
        """
        height = require_positive_int(height, name="height")
        width = require_positive_int(width, name="width")
        temp = UOpenCV()
        temp._bitmap = np.full((height, width, 3), color, np.uint8)
        temp._name = "blank"
        temp._kind = "color"
        temp._log = ["blank_image()"]
        return temp
