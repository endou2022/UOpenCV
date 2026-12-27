"""UOpenCV の画像間演算 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2

if TYPE_CHECKING:
    from .core import UOpenCV


class ArithmeticMixin:
    """2 画像間の重み付き合成および二項演算を提供する Mixin。"""

    def addWeighted(self, alpha: float, src2: UOpenCV, beta: float, gamma: float) -> UOpenCV:
        """2 つの画像を重み付き合成する。

        `dst = self * alpha + src2 * beta + gamma` を計算します。
        1 チャンネル画像は内部で BGR 3 チャンネルに変換してから演算します。

        Args:
            alpha (float): 自身の画像に対する重み。
            src2 (UOpenCV): 合成対象の画像（同じサイズ）。
            beta (float): `src2` に対する重み。
            gamma (float): 加算するオフセット値。

        Returns:
            UOpenCV: 合成後のカラー画像オブジェクト（`kind='color'`）。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.addWeighted` に合わせています。
        """
        self._require_same_size(src2, check_channels=False, label="演算対象画像(src2)")

        src_a = self._to_bgr_array(copy=False)
        src_b = src2._to_bgr_array(copy=False)

        return self._derive(
            cv2.addWeighted(src_a, alpha, src_b, beta, gamma),
            f"addWeighted(alpha={alpha}, src2={src2.name}, beta={beta}, gamma={gamma})",
            kind="color",
            name=self._name + " + " + src2.name,
        )

    def operation(self, src2: UOpenCV, op: str) -> UOpenCV:
        """2 つの画像に対して指定した二項演算を実行する。

        1 チャンネル画像は内部で BGR 3 チャンネルに変換してから演算します。

        Args:
            src2 (UOpenCV): 演算対象の画像（同じサイズ）。
            op (str): 演算子名（`'ADD'`, `'SUB'`, `'MUL'`, `'DIV'`, `'ABS'`,
                `'MAX'`, `'MIN'`, `'AND'`, `'OR'`, `'XOR'`）。

        Returns:
            UOpenCV: 演算後のカラー画像オブジェクト（`kind='color'`）。

        Raises:
            ValueError: 未定義の `op` が指定された場合、または画像サイズが異なる場合。
        """
        self._require_same_size(src2, check_channels=False, label="演算対象画像(src2)")

        if op not in self._BINARY_OPS:
            raise ValueError(f"未定義演算: {op}")

        src_a = self._to_bgr_array(copy=False)
        src_b = src2._to_bgr_array(copy=False)

        return self._derive(
            self._BINARY_OPS[op](src_a, src_b),
            f"operation(op={op}, {src2.name})",
            kind="color",
            name=f"{self._name} {op} {src2.name}",
        )
