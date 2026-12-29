"""UOpenCV の幾何変換・色変換・2値化・DFT/IDFT Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_positive, validate_uint8_channel
from .types import ThresholdResult

if TYPE_CHECKING:
    from .core import UOpenCV


class TransformMixin:
    """幾何変換・色空間変換・2値化・離散フーリエ変換を提供する Mixin。"""

    def resize(self, fx: float, fy: float, interpolation=cv2.INTER_NEAREST) -> UOpenCV:
        """画像サイズを倍率指定で変更する。

        Args:
            fx (float): X 方向の倍率（正の値。リサイズ後の幅ではありません）。
            fy (float): Y 方向の倍率（正の値。リサイズ後の高さではありません）。
            interpolation (int, optional): 補間方法。
                - `cv2.INTER_NEAREST`: 最近傍補間
                - `cv2.INTER_LINEAR`: バイリニア補間
                - `cv2.INTER_CUBIC`: バイキュービック補間
                - `cv2.INTER_AREA`: ピクセル領域の関係を利用したリサンプリング
                - `cv2.INTER_LANCZOS4`: Lanczos 補間

        Returns:
            UOpenCV: リサイズされた画像オブジェクト。

        Raises:
            ValueError: `fx` または `fy` が 0 以下の場合。
        """
        self._require_loaded()
        fx = require_positive(fx, name="fx")
        fy = require_positive(fy, name="fy")
        bitmap = cv2.resize(self._bitmap, None, None, fx, fy, interpolation)
        return self._derive(bitmap, f"resize(fx={fx}, fy={fy}, interpolation={interpolation})")

    def grayscale(self) -> UOpenCV:
        """グレースケール画像へ変換する。

        Returns:
            UOpenCV: グレースケール画像オブジェクト（`kind='gray'`）。
        """
        self._require_loaded()
        return self._derive(self._to_gray_array(copy=True), "grayscale()", kind="gray")

    def monotone(self, b: int, g: int, r: int) -> UOpenCV:
        """モノトーン変換を行う。

        輝度を保ったまま、指定した BGR 色から算出した色相 (H) と彩度 (S) を適用します。
        OpenCV の HSV 表現では H は 0〜180（角度の 1/2）、S と V は 0〜255 です。

        Args:
            b (int): 変換色の B 成分（0〜255）。
            g (int): 変換色の G 成分（0〜255）。
            r (int): 変換色の R 成分（0〜255）。

        Returns:
            UOpenCV: モノトーン化されたカラー画像オブジェクト（`kind='color'`）。

        Note:
            - https://rikoubou.hatenablog.com/entry/2019/02/21/190310 (2022/02/22)
            - https://tzmi.hatenablog.com/entry/2020/01/07/230036 (2022/02/22)
            - https://emotionexplorer.blog.fc2.com/blog-entry-84.html (2022/02/22)
        """
        self._require_loaded()
        b = validate_uint8_channel(b, name="b")
        g = validate_uint8_channel(g, name="g")
        r = validate_uint8_channel(r, name="r")
        tone = np.uint8([[[b, g, r]]])
        tone_hsv = cv2.cvtColor(tone, cv2.COLOR_BGR2HSV)
        h = tone_hsv[0, 0, 0]
        s = tone_hsv[0, 0, 1]

        if self._kind == "color":
            hsv = cv2.cvtColor(self._bitmap, cv2.COLOR_BGR2HSV)
            hsv[:, :, 0] = h
            hsv[:, :, 1] = s
        else:
            full_h = np.full(self._bitmap.shape, h, dtype=np.uint8)
            full_s = np.full(self._bitmap.shape, s, dtype=np.uint8)
            hsv = cv2.merge((full_h, full_s, self._bitmap))
        return self._derive(
            cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR),
            f"monotone(b={b}, g={g}, r={r})",
            kind="color",
        )

    def applyColorMap(self, colormap: int = cv2.COLORMAP_JET) -> UOpenCV:
        """疑似カラー表示に変換する。

        Args:
            colormap (int, optional): OpenCV のカラーマップ定数
                （例: `cv2.COLORMAP_AUTUMN`, `cv2.COLORMAP_BONE`, `cv2.COLORMAP_JET`,
                `cv2.COLORMAP_WINTER`, `cv2.COLORMAP_RAINBOW`, `cv2.COLORMAP_HOT`,
                `cv2.COLORMAP_TURBO`）。

        Returns:
            UOpenCV: 疑似カラー画像オブジェクト（`kind='color'`）。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.applyColorMap` に合わせています。
        """
        self._require_loaded()
        return self._derive(
            cv2.applyColorMap(self._bitmap, colormap),
            f"applyColorMap(colormap={colormap})",
            kind="color",
        )

    def cvtColor(self, code: str) -> UOpenCV:
        """カラー画像から指定色空間の単一チャンネルを抽出する。

        Args:
            code (str): 色空間とチャンネルの指定文字列（例: `'H(HSV)'`, `'Y(YUV)'`, `'R(BGR)'`）。
                有効な値は `_COLOR_CHANNELS` のキーを参照。

        Returns:
            UOpenCV: 抽出した単一チャンネル画像オブジェクト（`kind=code`）。

        Raises:
            ValueError: カラー画像以外の場合、または無効な `code` が指定された場合。

        Note:
            OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.cvtColor` に合わせています。
        """
        self._require_kind("color", message="カラー画像のみ処理できます")
        if code not in self._COLOR_CHANNELS:
            raise ValueError(f"無効な分離コマンドです: {code}")

        cv_code, ch_idx = self._COLOR_CHANNELS[code]
        converted = self._bitmap if cv_code is None else cv2.cvtColor(self._bitmap, cv_code)
        return self._derive(converted[:, :, ch_idx].copy(), f"cvtColor('{code}')", kind=code)

    def threshold(self, thresh: int = 128, thresh_type: int = cv2.THRESH_BINARY) -> ThresholdResult:
        """大域的 2 値化を行う。

        カラー画像の場合は内部でグレースケール変換してから 2 値化します。
        1 チャンネル画像の場合はそのまま 2 値化します。

        Args:
            thresh (int, optional): 閾値。`cv2.THRESH_OTSU` や `cv2.THRESH_TRIANGLE` 指定時は無視されます。
            thresh_type (int, optional): 2 値化手法。
                - `cv2.THRESH_BINARY`: `thresh` 以下を 0、それ以外を 255 に変換
                - `cv2.THRESH_OTSU`: 大津の手法で閾値を自動決定
                - `cv2.THRESH_TRIANGLE`: トライアングルアルゴリズムで閾値を自動決定

        Returns:
            ThresholdResult: 2 値化画像オブジェクト（`image`, `kind='binary'`）と
                実際に使用された閾値（`threshold_value`）。

        Note:
            https://pystyle.info/opencv-image-binarization/ (2022/01/10)
        """
        self._require_loaded()
        threshold_value, bitmap = cv2.threshold(self._to_gray_array(), thresh, 255, thresh_type)
        image = self._derive(bitmap, f"threshold(thresh={threshold_value}, type={thresh_type})", kind="binary")
        return ThresholdResult(image=image, threshold_value=float(threshold_value))

    def adaptiveThreshold(
        self, adaptiveMethod: int = cv2.ADAPTIVE_THRESH_GAUSSIAN_C, thresholdType: int = cv2.THRESH_BINARY, blockSize: int = 11, C: float = 2
    ) -> UOpenCV:
        """適応的 2 値化を行う。

        カラー画像の場合は内部でグレースケール変換してから 2 値化します。
        近傍領域ごとに閾値を計算して 2 値化を行います。

        Args:
            adaptiveMethod (int, optional): 閾値計算アルゴリズム
                （`cv2.ADAPTIVE_THRESH_MEAN_C` または `cv2.ADAPTIVE_THRESH_GAUSSIAN_C`）。
            thresholdType (int, optional): 2 値化の種類
                （`cv2.THRESH_BINARY` または `cv2.THRESH_BINARY_INV`）。
            blockSize (int, optional): 閾値計算に用いる近傍サイズ（3 以上の奇数。偶数は +1 補正）。
            C (float, optional): 算出した閾値から引く定数。

        Returns:
            UOpenCV: 2 値化画像オブジェクト（`kind='binary'`）。

        Note:
            https://imagingsolution.net/program/python/opencv-python/adaptivethreshold_algorithm/ (2022/01/23)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.adaptiveThreshold` に合わせています。
        """
        self._require_loaded()
        blockSize = self._ensure_odd(blockSize, min_value=2, name="blockSize")

        bitmap = cv2.adaptiveThreshold(self._to_gray_array(), 255, adaptiveMethod, thresholdType, blockSize, C)
        return self._derive(
            bitmap,
            f"adaptiveThreshold(Method={adaptiveMethod}, thresholdType={thresholdType}, blockSize={blockSize}, C={C})",
            kind="binary",
        )

    def dft(self) -> UOpenCV:
        """2 次元離散フーリエ変換 (DFT) を実行し、パワースペクトル画像を返す。

        カラー画像の場合は内部でグレースケール変換します。
        `log1p` により `log(0)` を防ぎ、min-max 正規化して 8-bit 画像に変換します。

        Returns:
            UOpenCV: 正規化されたパワースペクトル画像オブジェクト（`kind='fft'`）。
                戻り値の `_fft_complex` 属性にシフト済み複素数データが格納されます。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_transforms/py_fourier_transform/py_fourier_transform.html (2022/02/23)
        """
        self._require_loaded()
        dft = cv2.dft(np.float32(self._to_gray_array()), flags=cv2.DFT_COMPLEX_OUTPUT)
        dft_shift = np.fft.fftshift(dft, axes=(0, 1))  # データを４分割して並び替える

        magnitude = cv2.magnitude(dft_shift[:, :, 0], dft_shift[:, :, 1])
        spectrum = 20.0 * np.log1p(magnitude)  # パワースペクトル (log(magnitude + 1) で log(0) を防止)
        min_val = spectrum.min()
        max_val = spectrum.max()
        if max_val == min_val:
            norm_spect = np.zeros_like(spectrum, dtype=np.float32)
        else:
            norm_spect = 255.0 * (spectrum - min_val) / (max_val - min_val)  # 正規化（min-max normalization）

        temp = self._derive(norm_spect.astype(np.uint8), "dft()", kind="fft")
        temp._fft_complex = dft_shift.copy()
        return temp

    def idft(self, mask: UOpenCV | None = None) -> UOpenCV:
        """逆離散フーリエ変換 (IDFT) を行う。

        `dft()` が生成した `_fft_complex` に対してオプションの周波数マスクを適用し、
        `np.fft.ifftshift(..., axes=(0, 1))` と `cv2.idft()` で空間領域へ戻します。

        Args:
            mask (UOpenCV, optional): 周波数マスク画像。2 値画像以外の場合は内部で閾値 128 により 2 値化します。

        Returns:
            UOpenCV: 復元されたグレースケール画像オブジェクト（`kind='gray'`）。

        Raises:
            ValueError: FFT 画像でない場合、またはマスク画像のサイズが異なる場合。

        Note:
            - http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_transforms/py_fourier_transform/py_fourier_transform.html (2022/02/23)
            - 「実践OpenCV4 for Python」永田雅人、豊沢聡、2021年、(株)カットシステム、p.241
        """
        self._require_fft()

        if mask is not None:  # 逆fftでマスクをかける
            self._require_same_size(mask, check_channels=False, label="マスク画像")
            if mask.kind == "binary":
                mask01 = (mask._bitmap > 0).astype(np.float32)  # 0,1画像にする
            else:
                gray_mask = cv2.cvtColor(mask._bitmap, cv2.COLOR_BGR2GRAY) if mask._bitmap.ndim == 3 else mask._to_gray_array()
                _, mask01 = cv2.threshold(gray_mask, 128, 1, cv2.THRESH_BINARY)
                mask01 = mask01.astype(np.float32)

            fft_complex = self._fft_complex * mask01[:, :, np.newaxis]
        else:
            fft_complex = self._fft_complex.copy()

        fshift = np.fft.ifftshift(fft_complex, axes=(0, 1))  # データを４分割して元に戻す
        dst = cv2.idft(fshift)  # 逆FFT変換
        re, _im = cv2.split(dst)
        real_image = cv2.normalize(re, None, 0.0, 255.0, cv2.NORM_MINMAX)  # 正規化 虚部は0なので使わない

        return self._derive(real_image.astype(np.uint8), "idft()", kind="gray")
