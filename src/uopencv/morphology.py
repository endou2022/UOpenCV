"""UOpenCV のモルフォロジー処理 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_non_negative_int

if TYPE_CHECKING:
    from .core import UOpenCV


class MorphologyMixin:
    """収縮・膨張・各種モルフォロジー演算を提供する Mixin。"""

    def _prepare_morphology(
        self,
        ksize: int,
        iterations: int,
        shape: int = cv2.MORPH_RECT,
    ) -> tuple[int, int, np.ndarray]:
        """モルフォロジー処理の引数を検証し、構造要素カーネルを生成する。

        Args:
            ksize (int): 構造要素のカーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            iterations (int): 反復回数（0 以上）。
            shape (int, optional): 構造要素の形状（`cv2.MORPH_RECT`, `cv2.MORPH_ELLIPSE`, `cv2.MORPH_CROSS`）。

        Returns:
            tuple[int, int, numpy.ndarray]: 検証済みの `(ksize, iterations, kernel)`。
        """
        self._require_loaded()
        ksize = self._ensure_odd(ksize, min_value=1)
        iterations = require_non_negative_int(iterations, name="iterations")
        kernel = cv2.getStructuringElement(shape, (ksize, ksize))
        return ksize, iterations, kernel

    def erode(self, ksize: int = 3, iterations: int = 1, shape: int = cv2.MORPH_RECT) -> UOpenCV:
        """（白い部分の）収縮 (erosion) 処理を行う。

        2 値画像だけでなくグレースケール・カラー画像にも適用できます。

        Args:
            ksize (int, optional): 構造要素のカーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            iterations (int, optional): 反復回数（0 以上）。
            shape (int, optional): 構造要素の形状（`cv2.MORPH_RECT`, `cv2.MORPH_ELLIPSE`, `cv2.MORPH_CROSS`）。

        Returns:
            UOpenCV: 収縮後の画像オブジェクト。

        Raises:
            ValueError: `iterations` が負の場合。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_morphological_ops/py_morphological_ops.html (2022/01/23)
        """
        ksize, iterations, kernel = self._prepare_morphology(ksize, iterations, shape=shape)
        return self._derive(
            cv2.erode(self._bitmap, kernel, iterations=iterations),
            f"erode(ksize={ksize}, iterations={iterations})",
        )

    def dilate(self, ksize: int = 3, iterations: int = 1, shape: int = cv2.MORPH_RECT) -> UOpenCV:
        """（白い部分の）膨張 (dilation) 処理を行う。

        2 値画像だけでなくグレースケール・カラー画像にも適用できます。

        Args:
            ksize (int, optional): 構造要素のカーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            iterations (int, optional): 反復回数（0 以上）。
            shape (int, optional): 構造要素の形状（`cv2.MORPH_RECT`, `cv2.MORPH_ELLIPSE`, `cv2.MORPH_CROSS`）。

        Returns:
            UOpenCV: 膨張後の画像オブジェクト。

        Raises:
            ValueError: `iterations` が負の場合。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_morphological_ops/py_morphological_ops.html (2022/01/23)
        """
        ksize, iterations, kernel = self._prepare_morphology(ksize, iterations, shape=shape)
        return self._derive(
            cv2.dilate(self._bitmap, kernel, iterations=iterations),
            f"dilate(ksize={ksize}, iterations={iterations})",
        )

    def morphologyEx(self, op: int, ksize: int = 3, iterations: int = 1, shape: int = cv2.MORPH_RECT) -> UOpenCV:
        """（白い部分の）各種モルフォロジー演算を行う。

        2 値画像だけでなくグレースケール・カラー画像にも適用できます。

        Args:
            op (int): モルフォロジー演算の種類。
                - `cv2.MORPH_ERODE`: `erode()` と同じ
                - `cv2.MORPH_DILATE`: `dilate()` と同じ
                - `cv2.MORPH_OPEN`: 収縮 → 膨張
                - `cv2.MORPH_CLOSE`: 膨張 → 収縮
                - `cv2.MORPH_GRADIENT`: 膨張画像と収縮画像の差分（境界線抽出）
                - `cv2.MORPH_TOPHAT`: 入力画像とオープニング画像の差分
                - `cv2.MORPH_BLACKHAT`: クロージング画像と入力画像の差分
            ksize (int, optional): 構造要素のカーネルサイズ（1 以上の奇数。偶数は +1 補正）。
            iterations (int, optional): 反復回数（0 以上）。
            shape (int, optional): 構造要素の形状（`cv2.MORPH_RECT`, `cv2.MORPH_ELLIPSE`, `cv2.MORPH_CROSS`）。

        Returns:
            UOpenCV: 演算後の画像オブジェクト。

        Raises:
            ValueError: `iterations` が負の場合。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_morphological_ops/py_morphological_ops.html (2022/01/23)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.morphologyEx` に合わせています。
        """
        ksize, iterations, kernel = self._prepare_morphology(ksize, iterations, shape=shape)
        return self._derive(
            cv2.morphologyEx(self._bitmap, op, kernel, iterations=iterations),
            f"morphologyEx(op={op}, ksize={ksize}, iterations={iterations})",
        )
