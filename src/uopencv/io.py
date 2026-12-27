"""UOpenCV の入出力・表示・TOML 読み込み Mixin。"""

from __future__ import annotations

import contextlib
import os
import tempfile
import tomllib  # 標準ライブラリ tomllib は UTF-8 / 日本語パスに両OSで安定対応 (Python 3.11+)
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

import cv2
import numpy as np  # openCVの画像入出力が日本語に対応していないのでnumpyを使う(2022/01/27)

from ._validators import (
    require_finite,
    require_non_zero,
    require_toml_key,
    require_toml_str,
    require_toml_table,
    validate_kernel_2d,
    validate_uint8_channel,
)
from .types import _TOML_DTYPE_MAP, Filter2DData, LookupTableData

if TYPE_CHECKING:
    from .core import UOpenCV


class IOMixin:
    """画像入出力・表示・TOML 設定ファイル読み込みを提供する Mixin。"""

    # 入出力
    def imread(self, filename: str | os.PathLike[str]) -> UOpenCV:
        """画像ファイルを読み込む。

        読み込める形式は OpenCV (`cv2.imdecode`) が対応する形式です。
        `cv2.imread()` は日本語パスに対応していないため、`np.fromfile()` と
        `cv2.imdecode()` を組み合わせて読み込みます。

        Args:
            filename (str): 読み込む画像ファイル名。

        Returns:
            UOpenCV: 自身のインスタンス（メソッドチェーン用）。

        Raises:
            ValueError: 指定されたファイルが画像としてデコードできない場合。

        Note:
            https://qiita.com/SKYS/items/cbde3775e2143cad7455 (2022/01/01)
        """
        filename_str = os.fspath(filename)
        buff = np.fromfile(filename_str, np.uint8)  # 読めなければ例外が発生する 画像ファイル以外も読み込める
        self._bitmap = cv2.imdecode(buff, cv2.IMREAD_COLOR)
        if self._bitmap is None:
            raise ValueError("指定されたファイルは画像ではありません")
        self._name = filename_str
        self._kind = "color"
        self._log = [os.path.basename(filename_str)]

        return self  # メソッドチェーンを作るため self を返す

    def imwrite(self, filename: str | os.PathLike[str]) -> UOpenCV:
        """画像をファイルに保存する。

        出力形式は拡張子から自動判別されます（PNG 形式を推奨）。
        `cv2.imwrite()` は日本語パスで文字化けするため、`cv2.imencode()` を経由して保存します。
        保存後は `_name` を更新し、履歴 `_log` をリセットします。

        Args:
            filename (str): 出力先ファイル名。存在しないディレクトリは作成されません。

        Returns:
            UOpenCV: 自身のインスタンス（メソッドチェーン用）。

        Raises:
            IOError: 拡張子が未指定、またはエンコードに失敗した場合。

        Note:
            https://qiita.com/SKYS/items/cbde3775e2143cad7455 (2022/01/01)
        """
        self._require_loaded()
        filename_str = os.fspath(filename)
        ext = os.path.splitext(filename_str)[1]
        if not ext:
            raise OSError(f"ファイルの拡張子が指定されていません: {filename_str}")
        try:
            result, buff = cv2.imencode(ext, self._bitmap)  # 拡張子に応じてフォーマットを変えてくれる
        except cv2.error as e:
            raise OSError(f"画像のエンコードに失敗しました: {filename_str}") from e
        if not result:
            raise OSError(f"画像のエンコードに失敗しました: {filename_str}")

        # ディレクトリを作ることはできない。一時ファイル経由で書き込む
        target_dir = os.path.dirname(os.path.abspath(filename_str))
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=target_dir, delete=False) as fd:
                tmp_path = fd.name
                buff.tofile(fd)
            os.replace(tmp_path, filename_str)
            tmp_path = None
        finally:
            if tmp_path is not None:
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(tmp_path)
        self._name = filename_str  # 保存したら名前と履歴をクリアする
        self._log = [os.path.basename(filename_str)]

        return self

    # 表示関数
    def imshow(self, window_name=None, flags=cv2.WINDOW_NORMAL) -> UOpenCV:
        """画像をウィンドウに表示する。

        画像が未読み込み（`_bitmap is None`）の場合は何も表示せず `self` を返します。
        日本語のウィンドウ名は文字化けする場合があります。

        Args:
            window_name (Any, optional): ウィンドウ識別名。`None` の場合は画像名と最新履歴から生成します。
            flags (int, optional): ウィンドウ属性
                （`cv2.WINDOW_NORMAL`: サイズ可変、`cv2.WINDOW_AUTOSIZE`: サイズ固定）。

        Returns:
            UOpenCV: 自身のインスタンス（メソッドチェーン用）。
        """
        if self._bitmap is None:
            return self

        if window_name is None:
            last_log = self._log[-1] if self._log else ""
            caption = (self._name + " " + last_log).strip() or "UOpenCV"
        else:
            caption = str(window_name)

        cv2.namedWindow(caption, flags)
        # cv2.moveWindow(wname, x, y) ウインドウの初期位置を調整する場合
        cv2.resizeWindow(caption, self.width, self.height)
        cv2.imshow(caption, self._bitmap)  # 日本語のキャプションは文字化けする
        return self

    def waitKey(self) -> UOpenCV:
        """キー入力を待機し、入力後にすべてのウィンドウを閉じる。

        Returns:
            UOpenCV: 自身のインスタンス（メソッドチェーン用）。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.waitKey` に合わせています。
        """
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        return self

    # TOML 読み込み
    @staticmethod
    def _load_toml_data(
        fname: str | os.PathLike[str],
        expected_kind: str,
        table_name: str,
        label: str,
        allowed_dtypes: tuple[str, ...] | None = None,
    ) -> tuple[dict, str, str, Mapping, type[np.generic]]:
        """TOML ファイルを読み込み、種別・メタデータ・データ型を検証して返す。

        Args:
            fname (str | os.PathLike[str]): 読み込む TOML ファイルパス。
            expected_kind (str): 期待する `kind` 値。
            table_name (str): 読み込むテーブル名。
            label (str): エラーメッセージに使用するデータ種別ラベル。
            allowed_dtypes (tuple[str, ...] | None, optional): 許可するデータ型名。
                `None` の場合は `_TOML_DTYPE_MAP` のすべての型を許可します。

        Returns:
            tuple[dict, str, str, Mapping, type[numpy.generic]]:
                `(doc, name, description, table, dtype)` のタプル。

        Raises:
            ValueError: `kind` が一致しない、または `dtype` が不正な場合。
        """
        with Path(fname).open("rb") as f:
            doc = tomllib.load(f)

        kind = require_toml_str(doc, "kind").strip()
        if kind != expected_kind:
            raise ValueError(f"{expected_kind}のデータではありません")

        name = require_toml_str(doc, "name", allow_empty=True)
        description = require_toml_str(doc, "description", allow_empty=True)

        table = require_toml_table(doc, table_name)
        dtype_name = require_toml_str(table, "dtype", label=f"[{table_name}]").strip()

        valid_dtypes = _TOML_DTYPE_MAP if allowed_dtypes is None else {k: _TOML_DTYPE_MAP[k] for k in allowed_dtypes}
        if dtype_name not in valid_dtypes:
            raise ValueError(f"{label}のデータ型(dtype)が不正です: {dtype_name}")

        return doc, name, description, table, valid_dtypes[dtype_name]

    @staticmethod
    def read_lookuptable(fname: str | os.PathLike[str]) -> LookupTableData:
        """TOML ファイルからルックアップテーブルを読み込む。

        Windows / Linux および日本語ファイルパスに安定対応するため、`pathlib.Path` のバイナリ読込と標準ライブラリ `tomllib` を使用しています。

        Args:
            fname (str | os.PathLike[str]): TOML ファイルパス。

        Returns:
            LookupTableData: `lut`（長さ 256 の `np.uint8` 配列）, `name`, `description` を保持するデータオブジェクト。

        Raises:
            ValueError: TOML のスキーマ・サイズ・データ型・値域が不正な場合。
            tomllib.TOMLDecodeError: TOML 構文が不正な場合（UTF-8 BOM 付きを含む）。

        Example:
            >>> lut_data = UOpenCV.read_lookuptable(fname)
        """
        _, name, description, table, dtype = IOMixin._load_toml_data(
            fname=fname,
            expected_kind="ルックアップテーブル",
            table_name="lut",
            label="ルックアップテーブル",
            allowed_dtypes=("uint8",),
        )
        data = require_toml_key(table, "data", label="[lut]")
        if not isinstance(data, list) or len(data) != 256:
            raise ValueError(
                f"ルックアップテーブルの要素数が不正です: 期待=256, 実際={len(data) if isinstance(data, list) else type(data).__name__}"
            )
        parsed = [validate_uint8_channel(v, name=f"lut.data[{i}]") for i, v in enumerate(data)]
        return LookupTableData(lut=np.array(parsed, dtype=dtype), name=name, description=description)

    @staticmethod
    def read_2d_filter(fname: str | os.PathLike[str]) -> Filter2DData:
        """TOML ファイルから空間フィルタのデータを読み込む。

        Windows / Linux および日本語ファイルパスに安定対応するため、`pathlib.Path` のバイナリ読込と標準ライブラリ `tomllib` を使用しています。

        Args:
            fname (str | os.PathLike[str]): TOML ファイルパス。

        Returns:
            Filter2DData: `multiplier`, `divisor`, `kernel`, `offset`, `name`, `description` を保持するデータオブジェクト。

        Raises:
            ValueError: TOML のスキーマ・サイズ・データ型・値域が不正な場合。
            tomllib.TOMLDecodeError: TOML 構文が不正な場合（UTF-8 BOM 付きを含む）。

        Example:
            >>> filter_data = UOpenCV.read_2d_filter(fname)
        """
        doc, name, description, table, dtype = IOMixin._load_toml_data(
            fname=fname,
            expected_kind="空間フィルタ",
            table_name="kernel",
            label="カーネル",
        )
        multiplier = require_finite(require_toml_key(doc, "multiplier"), name="multiplier")
        divisor = require_non_zero(require_toml_key(doc, "divisor"), name="divisor")
        offset = require_finite(require_toml_key(doc, "offset"), name="offset")
        kernel = validate_kernel_2d(require_toml_key(table, "data", label="[kernel]"), dtype=dtype, label="カーネル")

        return Filter2DData(
            multiplier=multiplier,
            divisor=divisor,
            kernel=kernel,
            offset=offset,
            name=name,
            description=description,
        )
