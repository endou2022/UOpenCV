"""UOpenCV のエッジ・直線・円・輪郭検出 Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_non_negative_int, require_positive, validate_choice
from .types import ContoursResult, HoughCirclesResult, HoughLinesDetectionResult, LineDetectionResult

if TYPE_CHECKING:
    from .core import UOpenCV


class EdgeDetectionMixin:
    """エッジ・円・直線・輪郭検出を提供する Mixin。"""

    def morphology_gradient(self, dilate_ksize: int = 3, dilate_it: int = 1, erode_ksize: int = 3, erode_it: int = 0) -> UOpenCV:
        """モルフォロジー演算を利用したエッジ検出を行う。

        `dilate_it` 回膨張した画像から、`erode_it` 回収縮した画像を減算します。

        Args:
            dilate_ksize (int, optional): 膨張 (dilate) のカーネルサイズ。
            dilate_it (int, optional): 膨張の繰り返し回数（0 以上）。
            erode_ksize (int, optional): 収縮 (erode) のカーネルサイズ。
            erode_it (int, optional): 収縮の繰り返し回数（0 以上）。

        Returns:
            UOpenCV: 差分画像オブジェクト。

        Raises:
            ValueError: `dilate_it` または `erode_it` が負の場合。
        """
        self._require_loaded()
        dilate_it = require_non_negative_int(dilate_it, name="dilate_it")
        erode_it = require_non_negative_int(erode_it, name="erode_it")
        log_entry = (
            f"morphology_gradient(dilate_ksize={dilate_ksize}, dilate_it={dilate_it}, erode_ksize={erode_ksize}, erode_it={erode_it})"
        )
        if dilate_it == 0 and erode_it == 0:  # 何もしない
            return self._derive(np.copy(self._bitmap), log_entry)
        if dilate_it != 0:  # 膨張画像
            dilate_bitmap = self.dilate(dilate_ksize, dilate_it)._bitmap
        else:
            dilate_bitmap = np.copy(self._bitmap)
        if erode_it != 0:  # 縮小画像
            erode_bitmap = self.erode(erode_ksize, erode_it)._bitmap
        else:
            erode_bitmap = np.copy(self._bitmap)
        return self._derive(cv2.subtract(dilate_bitmap, erode_bitmap), log_entry)

    def Canny(self, threshold1: float = 50, threshold2: float = 150, apertureSize: int = 3) -> UOpenCV:
        """Canny 法によるエッジ検出を行う。

        カラー画像の場合は内部でグレースケール変換してから処理します。

        Args:
            threshold1 (float, optional): ヒステリシス処理の最小閾値。
            threshold2 (float, optional): ヒステリシス処理の最大閾値。
            apertureSize (int, optional): Sobel フィルタのサイズ（3, 5, 7 のいずれか）。

        Returns:
            UOpenCV: 2 値エッジ画像オブジェクト（`kind='binary'`）。

        Raises:
            ValueError: `apertureSize` が 3, 5, 7 以外の場合。

        Note:
            https://kuroro.blog/python/wOt3yEohr7oQt1qzif71/ (2022/01/28)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.Canny` に合わせています。
        """
        self._require_loaded()
        apertureSize = validate_choice(apertureSize, (3, 5, 7), name="apertureSize")
        bitmap = cv2.Canny(
            image=self._to_gray_array(), threshold1=threshold1, threshold2=threshold2, apertureSize=apertureSize
        )  # ２値画像になっている
        return self._derive(
            bitmap,
            f"Canny(threshold1={threshold1}, threshold2={threshold2}, apertureSize={apertureSize})",
            kind="binary",
        )

    def HoughCircles(
        self,
        method: int = cv2.HOUGH_GRADIENT,
        dp: float = 0.8,
        minDist: float = 50,
        param1: float = 100,
        param2: float = 30,
        minRadius: int = 0,
        maxRadius: int = 0,
        pcolor: tuple[int, int, int] = (0, 0, 255),
    ) -> HoughCirclesResult:
        """ハフ変換で円を検出し、コピー画像に描画して返す。

        カラー画像の場合は内部でグレースケール変換してから検出します。
        エッジ勾配を利用するため、事前にぼかしておくと検出しやすくなります。

        Args:
            method (int, optional): ハフ変換の手法（`cv2.HOUGH_GRADIENT` または `cv2.HOUGH_GRADIENT_ALT`）。
            dp (float, optional): 投票器の解像度（正の値）。1〜1.5 小さいほど高精度・低速、大きいほど高速・粗い
            minDist (float, optional): 検出される円の中心間の最小距離（正の値）。
            param1 (float, optional): Canny 法のヒステリシス閾値。50〜100
            param2 (float, optional): 円中心検出の閾値。HOUGH_GRADIENT: 25〜30、HOUGH_GRADIENT_ALT: 0.9 前後
                                      小さいほど誤検出が増え、大きいほど未検出が増えます。
            minRadius (int, optional): 検出する円の半径の下限。
            maxRadius (int, optional): 検出する円の半径の上限（0 以下の場合は制限なし）。
            pcolor (tuple[int, int, int], optional): 抽出した円と中心点の| 色 (B, G, R)。

        Returns:
            HoughCirclesResult: 検出結果を| したカラー画像（`image`, `kind='color'`）と
                検出円データ（`circles`: `int32` 配列、未検出時は `None`）。

        Raises:
            ValueError: `dp` または `minDist` が 0 以下の場合。

        Note:
            http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_houghcircles/py_houghcircles.html (2022/01/29)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.HoughCircles` に合わせています。
        """
        self._require_loaded()
        dp = require_positive(dp, name="dp")
        minDist = require_positive(minDist, name="minDist")
        temp = self._derive(
            self._to_bgr_array(),
            f"HoughCircles(method={method}, dp={dp}, minDist={minDist}, param1={param1}, param2={param2}, minRadius={minRadius}, maxRadius={maxRadius})",
            kind="color",
        )

        raw_circles = cv2.HoughCircles(
            image=self._to_gray_array(),
            method=method,
            dp=dp,
            minDist=minDist,
            param1=param1,
            param2=param2,
            minRadius=minRadius,
            maxRadius=maxRadius,
        )

        if raw_circles is None:
            return HoughCirclesResult(image=temp, circles=None)

        circles = np.int32(np.around(raw_circles))
        for i in circles[0, :]:
            # 円を描く
            cv2.circle(temp._bitmap, (int(i[0]), int(i[1])), int(i[2]), pcolor, 2)
            # 中心点を描く
            cv2.circle(temp._bitmap, (int(i[0]), int(i[1])), 2, pcolor, 3)

        return HoughCirclesResult(image=temp, circles=circles)

    def HoughLinesP(
        self,
        rho: float = 1,
        theta: float = np.radians(1),
        threshold: int = 100,
        minLineLength: float = 10,
        maxLineGap: float = 5,
        pcolor: tuple[int, int, int] = (0, 0, 255),
    ) -> LineDetectionResult:
        """確率的ハフ変換で線分を検出し、コピー画像に描画して返す。

        カラー画像の場合は内部でグレースケール変換してから検出します。
        事前に Canny 法などでエッジ検出しておくと精度が向上します。

        Args:
            rho (float, optional): 距離分解能 (ピクセル単位)。
            theta (float, optional): 角度分解能 (ラジアン単位)。
            threshold (int, optional): 直線と判断する投票数の閾値。
            minLineLength (float, optional): 線分とみなす最小長さ。
            maxLineGap (float, optional): 同一直線とみなす点間隔の最大長。
            pcolor (tuple[int, int, int], optional): 抽出した線分の| 色 (B, G, R)。

        Returns:
            LineDetectionResult: 線分が描画されたカラー画像（`image`, `kind='color'`）と
                線分座標 `(x1, y1, x2, y2)` の配列（`lines`、未検出時は `None`）。

        Note:
            - https://shikaku-mafia.com/cv2-houghlinesp/ (2022/01/28)
            - https://kuroro.blog/python/nNffXtmWKE3lEa6bbbSw/?msclkid=4fe47fd0d0d111ec806084accc8a4b46 (2022/05/11)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.HoughLinesP` に合わせています。
        """
        self._require_loaded()
        temp = self._derive(
            self._to_bgr_array(),
            f"HoughLinesP(rho={rho}, theta={theta}, threshold={threshold}, minLineLength={minLineLength}, maxLineGap={maxLineGap})",
            kind="color",
        )

        lines = cv2.HoughLinesP(
            image=self._to_gray_array(),
            rho=rho,
            theta=theta,
            threshold=threshold,
            minLineLength=minLineLength,
            maxLineGap=maxLineGap,
        )

        self._draw_segments(temp._bitmap, lines, pcolor)
        return LineDetectionResult(image=temp, lines=lines)

    def FastLineDetector(
        self,
        length_threshold=5,
        distance_threshold=1.41421356,
        canny_th1=50,
        canny_th2=150,
        canny_aperture_size=3,
        do_merge=False,
        pcolor: tuple[int, int, int] = (0, 0, 255),
    ) -> LineDetectionResult:
        """Fast Line Detector による線分検出を行う。

        カラー画像の場合は内部でグレースケール変換してから検出します。
        利用には `opencv-contrib-python`（`cv2.ximgproc`）が必要です。

        Args:
            length_threshold (int, optional): これより短い線分を破棄する長さ閾値。
            distance_threshold (float, optional): 仮説線分から外れ値とみなす距離閾値。
            canny_th1 (float, optional): Canny ヒステリシス処理の 1 番目の閾値。
            canny_th2 (float, optional): Canny ヒステリシス処理の 2 番目の閾値。
            canny_aperture_size (int, optional): Canny の Sobel アパチャーサイズ（0, 3, 5, 7 のいずれか）。
            do_merge (bool, optional): `True` の場合、線分の増分マージを実行します。
            pcolor (tuple[int, int, int], optional): 抽出した線分の| 色 (B, G, R)。

        Returns:
            LineDetectionResult: 線分が描画されたカラー画像（`image`, `kind='color'`）と
                float 型の線分座標 `(x1, y1, x2, y2)` 配列（`lines`）。

        Raises:
            ImportError: `cv2.ximgproc` が利用できない場合。
            ValueError: `canny_aperture_size` が 0, 3, 5, 7 以外の場合。

        Note:
            - https://nsr-9.hatenablog.jp/entry/2021/08/12/200000 (2022/02/22)
            - https://emotionexplorer.blog.fc2.com/blog-entry-128.html (2022/02/22)
            - OpenCV 互換のため、メソッド名は OpenCV の `cv2.ximgproc.createFastLineDetector` に合わせています。
        """
        self._require_loaded()
        if not hasattr(cv2, "ximgproc"):
            raise ImportError("FastLineDetector() には opencv-contrib-python が必要です")
        canny_aperture_size = validate_choice(canny_aperture_size, (0, 3, 5, 7), name="canny_aperture_size")
        temp = self._derive(
            self._to_bgr_array(),
            f"FastLineDetector(length_threshold={length_threshold}, distance_threshold={distance_threshold}, canny_th1={canny_th1}, canny_th2={canny_th2}, canny_aperture_size={canny_aperture_size}, do_merge={do_merge})",
            kind="color",
        )

        fld = cv2.ximgproc.createFastLineDetector(
            length_threshold=length_threshold,
            distance_threshold=distance_threshold,
            canny_th1=canny_th1,
            canny_th2=canny_th2,
            canny_aperture_size=canny_aperture_size,
            do_merge=do_merge,
        )
        lines = fld.detect(self._to_gray_array())  # 線分検出

        self._draw_segments(temp._bitmap, lines, pcolor)
        return LineDetectionResult(image=temp, lines=lines)

    def LineSegmentDetector(
        self,
        refine=cv2.LSD_REFINE_STD,
        scale=0.8,
        sigma_scale=0.6,
        quant=2.0,
        ang_th=22.5,
        log_eps=0,
        density_th=0.7,
        n_bins=1024,
        pcolor: tuple[int, int, int] = (0, 0, 255),
    ) -> LineDetectionResult:
        """Line Segment Detector (LSD) による線分検出を行う。

        カラー画像の場合は内部でグレースケール変換してから検出します。

        Args:
            refine (int, optional): 検出線分の洗練方法（例: `cv2.LSD_REFINE_STD`）。
            scale (float, optional): 検出用画像の縮小倍率。
            sigma_scale (float, optional): ガウシアンフィルタのシグマ係数。
            quant (float, optional): 勾配ノルムの量子化誤差上限。
            ang_th (float, optional): 勾配角度の許容誤差（度）。
            log_eps (float, optional): 検出閾値 (`-log10(NFA)`)。
            density_th (float, optional): 領域内の整合点密度の下限。
            n_bins (int, optional): 勾配ノルムの疑似ソート用ビン数。
            pcolor (tuple[int, int, int], optional): 抽出した線分の| 色 (B, G, R)。

        Returns:
            LineDetectionResult: 線分が描画されたカラー画像（`image`, `kind='color'`）と
                線分座標 `(x1, y1, x2, y2)` 配列（`lines`）。

        Note:
            https://emotionexplorer.blog.fc2.com/blog-entry-129.html (2022/02/22)
            - OpenCV 互換のため、メソッド名は OpenCV の `cv2.createLineSegmentDetector` に合わせています。
        """
        self._require_loaded()
        temp = self._derive(
            self._to_bgr_array(),
            f"LineSegmentDetector(refine={refine}, scale={scale}, sigma_scale={sigma_scale}, quant={quant}, ang_th={ang_th}, log_eps={log_eps}, density_th={density_th}, n_bins={n_bins})",
            kind="color",
        )

        lsd = cv2.createLineSegmentDetector(
            refine=refine,
            scale=scale,
            sigma_scale=sigma_scale,
            quant=quant,
            ang_th=ang_th,
            log_eps=log_eps,
            density_th=density_th,
            n_bins=n_bins,
        )
        lines, _width, _prec, _nfa = lsd.detect(self._to_gray_array())  # 線分検出

        self._draw_segments(temp._bitmap, lines, pcolor)
        return LineDetectionResult(image=temp, lines=lines)

    def HoughLines(
        self,
        rho: float = 1.0,
        theta: float = np.pi / 180,
        threshold: int = 100,
        pcolor: tuple[int, int, int] = (0, 0, 255),
    ) -> HoughLinesDetectionResult:
        """古典的ハフ変換で直線を検出し、コピー画像に描画して返す。

        2 値画像専用です。事前に細線化またはエッジ検出を行ってください。

        Args:
            rho (float, optional): 距離分解能 (ピクセル単位)。
            theta (float, optional): 角度分解能 (ラジアン単位)。
            threshold (int, optional): 直線と判断する投票数の閾値。
            pcolor (tuple[int, int, int], optional): 抽出した直線の| 色 (B, G, R)。

        Returns:
            HoughLinesDetectionResult: 直線が描画されたカラー画像（`image`, `kind='color'`）と
                `(rho, theta)` の配列（`lines`、未検出時は `None`）。

        Raises:
            ValueError: 2 値画像でない場合。

        Note:
            https://www.hello-python.com/2018/02/27/opencv%E3%82%92%E4%BD%BF%E3%81%84%E3%83%8F%E3%83%95%E5%A4%89%E6%8F%9B%E3%81%A7%E7%94%BB%E5%83%8F%E3%81%8B%E3%82%89%E7%9B%B4%E7%B7%9A%E3%82%92%E6%8E%A2%E3%81%99/ (2022/01/28)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.HoughLines` に合わせています。
        """
        self._require_kind("binary", message="２値画像ではありません。事前に細線化しておく必要があります")

        temp = self._derive(
            self._to_bgr_array(),
            f"HoughLines(rho={rho}, theta={theta}, threshold={threshold})",
            kind="color",
        )

        lines = cv2.HoughLines(image=self._bitmap, rho=rho, theta=theta, threshold=threshold)

        if lines is None:
            return HoughLinesDetectionResult(image=temp, lines=None)

        diag = int(np.ceil(np.hypot(self.width, self.height))) + 1
        for line in lines:  # 線分を描画する
            line_rho, line_theta = line[0]
            a = np.cos(line_theta)
            b = np.sin(line_theta)
            x0 = a * line_rho
            y0 = b * line_rho
            x1 = round(x0 + diag * (-b))
            y1 = round(y0 + diag * a)
            x2 = round(x0 - diag * (-b))
            y2 = round(y0 - diag * a)
            cv2.line(temp._bitmap, (x1, y1), (x2, y2), pcolor, 1)

        return HoughLinesDetectionResult(image=temp, lines=lines)

    def findContours(
        self,
        mode: int = cv2.RETR_TREE,
        method: int = cv2.CHAIN_APPROX_SIMPLE,
        minsize: int = 100,
        pcolor: tuple[int, int, int] = (255, 255, 255),
        thickness: int = 1,
    ) -> ContoursResult:
        """2 値画像から輪郭線を抽出し、黒背景画像に描画して返す。

        Args:
            mode (int, optional): 輪郭抽出モード（例: `cv2.RETR_TREE`, `cv2.RETR_EXTERNAL`）。
            method (int, optional): 輪郭近似手法（例: `cv2.CHAIN_APPROX_SIMPLE`）。
            minsize (int, optional): | ・保持対象とする最小輪郭面積（これ以上のみ採用）。
            pcolor (tuple[int, int, int], optional): 輪郭の| 色 (B, G, R)。
            thickness (int, optional): 輪郭線の太さ。

        Returns:
            ContoursResult: 輪郭を| したカラー画像（`image`, `kind='color'`）と
                `contours`（全輪郭）、`select_contours`（面積フィルタ後の輪郭）、`hierarchy`（階層構造）。

        Note:
            - https://pystyle.info/opencv-find-contours/ (2022/01/26)
            - http://labs.eecs.tottori-u.ac.jp/sd/Member/oyamada/OpenCV/html/py_tutorials/py_imgproc/py_contours/py_contours_begin/py_contours_begin.html (2022/01/26)
            - https://note.com/npaka/n/naae77d6af87d (2022/01/26)
            - OpenCV 互換のため、メソッド名は OpenCV の関数名 `cv2.findContours` に合わせています。
        """
        self._require_kind("binary")

        temp = self._derive(
            np.full((self.height, self.width, 3), 0, np.uint8),  # 同じ大きさの黒色画像
            f"findContours(mode={mode}, method={method}, minsize={minsize})",
            kind="color",
        )

        contours, hierarchy = cv2.findContours(self._bitmap, mode=mode, method=method)  # 輪郭を抽出する。
        select_contours = [c for c in contours if cv2.contourArea(c) >= minsize]  # 小さい輪郭は誤検出として削除する
        cv2.drawContours(temp._bitmap, select_contours, -1, color=pcolor, thickness=thickness)  # 輪郭を描画する。

        return ContoursResult(
            image=temp,
            contours=contours,
            select_contours=select_contours,
            hierarchy=hierarchy,
        )
