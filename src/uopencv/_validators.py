"""UOpenCV 用の共通バリデーション関数群。"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any

import numpy as np

_DEFAULT_KIND_MESSAGES: dict[tuple[str, ...], str] = {
    ("color",): "カラー画像以外対応していません",
    ("binary",): "２値画像ではありません",
    ("fft",): "FFT画像ではありません",
}


def require_loaded(bitmap: np.ndarray | None, message: str = "画像データが読み込まれていません") -> None:
    """画像データが読み込まれていることを検証する。"""
    if bitmap is None:
        raise ValueError(message)


def require_kind(
    bitmap: np.ndarray | None,
    current_kind: str,
    *kinds: str,
    message: str | None = None,
) -> None:
    """画像が読み込まれており、指定された種別であることを検証する。"""
    require_loaded(bitmap)
    if current_kind not in kinds:
        if message is not None:
            raise ValueError(message)
        raise ValueError(
            _DEFAULT_KIND_MESSAGES.get(
                kinds,
                f"対応していない画像種別です: {current_kind} (期待: {', '.join(kinds)})",
            )
        )


def require_fft(bitmap: np.ndarray | None, current_kind: str, has_complex_data: bool) -> None:
    """FFT 画像であり、複素数データ `_fft_complex` が存在することを検証する。"""
    require_kind(bitmap, current_kind, "fft")
    if not has_complex_data:
        raise ValueError("FFT画像ではありません")


def require_same_size(
    src_bitmap: np.ndarray | None,
    other_bitmap: np.ndarray | None,
    check_channels: bool = False,
    label: str = "比較対象画像",
) -> None:
    """2 つの画像が読み込まれており、サイズ（必要に応じてチャンネル数）が一致することを検証する。"""
    require_loaded(src_bitmap)
    if other_bitmap is None:
        raise ValueError(f"{label}が読み込まれていません")
    assert src_bitmap is not None
    if check_channels:
        if src_bitmap.shape != other_bitmap.shape:
            raise ValueError(f"{label}の大きさやチャンネル数が合っていません")
    elif src_bitmap.shape[1] != other_bitmap.shape[1] or src_bitmap.shape[0] != other_bitmap.shape[0]:
        raise ValueError(f"{label}の大きさが違います")


def validate_int(
    value: Any,
    min_value: int | None = None,
    max_value: int | None = None,
    name: str = "value",
) -> int:
    """値が bool を除く整数であり、指定範囲内であることを検証して int で返す。"""
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} は整数で指定してください: {value}")
    result = int(value)
    if min_value is not None and result < min_value:
        raise ValueError(f"{name} は {min_value} 以上で指定してください: {result}")
    if max_value is not None and result > max_value:
        raise ValueError(f"{name} は {max_value} 以下で指定してください: {result}")
    return result


def require_non_negative_int(value: Any, name: str = "value") -> int:
    """0 以上の整数であることを検証する。"""
    return validate_int(value, min_value=0, name=name)


def require_positive_int(value: Any, name: str = "value") -> int:
    """1 以上の整数であることを検証する。"""
    return validate_int(value, min_value=1, name=name)


def require_finite(value: Any, name: str = "value") -> float:
    """有限の実数（bool / NaN / inf を除く）であることを検証して float で返す。"""
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError(f"{name} は数値で指定してください: {value}")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} は有限の数値で指定してください: {value}")
    return result


def require_positive(value: Any, name: str = "value") -> float:
    """正の有限実数（bool / NaN / inf / 0 以下を除く）であることを検証して float で返す。"""
    result = require_finite(value, name=name)
    if result <= 0:
        raise ValueError(f"{name} は正の値で指定してください: {value}")
    return result


def require_non_zero(value: Any, name: str = "value") -> float:
    """0 以外の有限実数であることを検証して float で返す。"""
    result = require_finite(value, name=name)
    if result == 0:
        raise ValueError(f"{name} に 0 は指定できません")
    return result


def validate_uint8_channel(value: Any, name: str = "value") -> int:
    """uint8 画素値（0〜255 の整数）であることを検証する。"""
    return validate_int(value, min_value=0, max_value=255, name=name)


def validate_coords(x: Any, y: Any, width: int, height: int) -> tuple[int, int]:
    """画素座標が整数であり、画像範囲 `[0, width) x [0, height)` 内であることを検証する。"""
    xi = validate_int(x, name="x")
    yi = validate_int(y, name="y")
    if not (0 <= xi < width and 0 <= yi < height):
        raise ValueError(f"座標が画像範囲外です: ({xi}, {yi}), 画像サイズ=({width}, {height})")
    return xi, yi


def ensure_odd(value: Any, min_value: int = 1, max_value: int | None = None, name: str = "ksize") -> int:
    """整数値を検証し、偶数の場合は +1 して奇数に補正する。"""
    result = validate_int(value, min_value=min_value, name=name)
    if result % 2 == 0:
        result += 1
    if max_value is not None and result > max_value:
        raise ValueError(f"{name} は {max_value} 以下で指定してください: {result}")
    return result


def validate_choice(value: Any, choices: Iterable[Any], name: str = "value") -> Any:
    """値が許可された選択肢のいずれかであることを検証する。"""
    allowed = tuple(choices)
    if isinstance(value, bool) and all(not isinstance(c, bool) for c in allowed):
        allowed_str = ", ".join(str(c) for c in allowed)
        raise ValueError(f"{name} は {allowed_str} のいずれかで指定してください: {value}")
    if value not in allowed:
        allowed_str = ", ".join(str(c) for c in allowed)
        raise ValueError(f"{name} は {allowed_str} のいずれかで指定してください: {value}")
    return value


def validate_sobel_params(dx: Any, dy: Any, ksize: Any, scharr_ksize: int = -1) -> tuple[int, int, int]:
    """Sobel / Scharr フィルタの `dx`, `dy`, `ksize` を検証する。"""
    dx_val = require_non_negative_int(dx, name="dx")
    dy_val = require_non_negative_int(dy, name="dy")
    if dx_val + dy_val == 0:
        raise ValueError(f"dx と dy は同時に 0 にできません: dx={dx_val}, dy={dy_val}")
    ksize_val = validate_int(ksize, name="ksize")
    if ksize_val == scharr_ksize:
        if dx_val + dy_val != 1:
            raise ValueError(f"Scharr フィルタ (ksize={scharr_ksize}) では dx + dy == 1 が必要です: dx={dx_val}, dy={dy_val}")
        return dx_val, dy_val, ksize_val
    return dx_val, dy_val, ensure_odd(ksize_val, min_value=1, max_value=7, name="ksize")


def resolve_roi(
    bitmap: np.ndarray | None,
    bx: int = 0,
    by: int = 0,
    ex: int | None = None,
    ey: int | None = None,
) -> tuple[int, int, int, int]:
    """ROI 座標を検証・正規化して `(bx, by, ex, ey)` を返す。"""
    require_loaded(bitmap)
    assert bitmap is not None
    height, width = bitmap.shape[:2]
    if bx == 0 and by == 0 and ex == 0 and ey == 0:
        ex = width
        ey = height
    if ex is None:
        ex = width
    if ey is None:
        ey = height
    bx_val = validate_int(bx, name="bx")
    by_val = validate_int(by, name="by")
    ex_val = validate_int(ex, name="ex")
    ey_val = validate_int(ey, name="ey")
    if bx_val < 0 or by_val < 0 or ex_val > width or ey_val > height:
        raise ValueError(f"ROI が画像範囲外です: ({bx_val}, {by_val})-({ex_val}, {ey_val}), 画像サイズ=({width}, {height})")
    if ex_val <= bx_val or ey_val <= by_val:
        raise ValueError(f"ROI の範囲が不正です: ({bx_val}, {by_val})-({ex_val}, {ey_val})")
    return bx_val, by_val, ex_val, ey_val


def validate_lut(lut: Any) -> np.ndarray:
    """ルックアップテーブルが長さ 256 の配列であることを検証し、1 次元 `uint8` 配列で返す。"""
    lut_arr = np.asarray(lut, dtype=np.uint8)
    if lut_arr.size != 256 or lut_arr.ndim > 2 or (lut_arr.ndim == 2 and 1 not in lut_arr.shape):
        raise ValueError(f"ルックアップテーブルは長さ 256 の配列で指定してください: shape={lut_arr.shape}")
    return lut_arr.reshape((256,))


def require_toml_key(mapping: Mapping[str, Any], key: str, label: str = "TOML") -> Any:
    """TOML マッピングから必須キーを取得する。"""
    if key not in mapping:
        raise ValueError(f"{label}に必須キー '{key}' がありません")
    return mapping[key]


def require_toml_table(mapping: Mapping[str, Any], key: str, label: str = "TOML") -> Mapping[str, Any]:
    """TOML マッピングから必須テーブル（dict）を取得する。"""
    value = require_toml_key(mapping, key, label=label)
    if not isinstance(value, Mapping):
        raise ValueError(f"{label}の '{key}' はテーブルで指定してください")
    return value


def require_toml_str(
    mapping: Mapping[str, Any],
    key: str,
    allow_empty: bool = False,
    label: str = "TOML",
) -> str:
    """TOML マッピングから必須の文字列値を取得し、必要に応じて空文字を検証する。"""
    value = require_toml_key(mapping, key, label=label)
    if not isinstance(value, str):
        raise ValueError(f"{label}の '{key}' は文字列で指定してください")
    if not allow_empty and value.strip() == "":
        raise ValueError(f"{label}の '{key}' の値が空です")
    return value


def validate_kernel_2d(data: Any, dtype: type[np.generic], label: str = "カーネル") -> np.ndarray:
    """2 次元リストのカーネルデータを検証し、指定 `dtype` の 2 次元 `np.ndarray` で返す。"""
    if not isinstance(data, list) or len(data) == 0:
        raise ValueError(f"{label}の data は空でない 2 次元配列で指定してください")

    expected_cols: int | None = None
    is_int_dtype = np.issubdtype(dtype, np.integer)
    if is_int_dtype:
        info = np.iinfo(dtype)
        min_val: int | None = int(info.min)
        max_val: int | None = int(info.max)
    else:
        min_val = None
        max_val = None

    parsed_rows: list[list[int] | list[float]] = []
    for row_idx, row in enumerate(data):
        if not isinstance(row, list) or len(row) == 0:
            raise ValueError(f"{label}の data[{row_idx}] は空でない配列で指定してください")
        if expected_cols is None:
            expected_cols = len(row)
        elif len(row) != expected_cols:
            raise ValueError(f"{label}の列数が一致しません: 期待={expected_cols}, data[{row_idx}]={len(row)}")
        if is_int_dtype:
            parsed_rows.append(
                [
                    validate_int(v, min_value=min_val, max_value=max_val, name=f"{label}.data[{row_idx}][{col_idx}]")
                    for col_idx, v in enumerate(row)
                ]
            )
        else:
            parsed_rows.append([require_finite(v, name=f"{label}.data[{row_idx}][{col_idx}]") for col_idx, v in enumerate(row)])

    return np.array(parsed_rows, dtype=dtype)
