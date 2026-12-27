"""UOpenCV の 2 値画像処理・細線化・ラベリング Mixin。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

from ._validators import require_non_negative_int
from .types import LabelingResult

if TYPE_CHECKING:
    from .core import UOpenCV


class BinaryMixin:
    """細線化・孤立点除去・連結成分ラベリングを提供する Mixin。"""

    def thinning(self, thinningType: int | None = None) -> UOpenCV:
        """2 値画像の白色領域を細線化（スケルトン化）する。

        利用には `opencv-contrib-python`（`cv2.ximgproc`）が必要です。

        Args:
            thinningType (int, optional): 細線化手法
                （`cv2.ximgproc.THINNING_ZHANGSUEN` または `cv2.ximgproc.THINNING_GUOHALL`）。
                `None` の場合は `cv2.ximgproc.THINNING_ZHANGSUEN` を使用します。

        Returns:
            UOpenCV: 細線化後の 2 値画像オブジェクト（`kind='binary'`）。

        Raises:
            ImportError: `cv2.ximgproc` が利用できない場合。
            ValueError: 2 値画像でない場合。

        Note:
            - https://emotionexplorer.blog.fc2.com/blog-entry-200.html (2022/01/27)
            - https://techacademy.jp/magazine/51404 (2022/01/27)
        """
        if not hasattr(cv2, "ximgproc"):
            raise ImportError("thinning() には opencv-contrib-python が必要です")
        if thinningType is None:
            thinningType = cv2.ximgproc.THINNING_ZHANGSUEN
        self._require_kind("binary")

        return self._derive(
            cv2.ximgproc.thinning(self._bitmap, thinningType=thinningType),
            f"thinning(thinningType={thinningType})",
            kind="binary",
        )

    def _eliminate_isolated_points(self, target_value: int, log_entry: str) -> UOpenCV:
        """
        孤立点除去の補助関数

        Args:
            target_value: 除去する輝度
            log_entry: ログに記録する文字列

        Returns:
            処理結果画像
        """
        self._require_kind("binary")
        kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.uint8)
        is_target = (self._bitmap == target_value).astype(np.uint8)
        neighbor_same = cv2.filter2D(is_target, cv2.CV_8U, kernel, borderType=cv2.BORDER_CONSTANT)
        result = np.where((is_target == 1) & (neighbor_same == 0), 255 - target_value, self._bitmap).astype(np.uint8)
        return self._derive(result, log_entry, kind="binary")

    def isolation_point_elimination_white(self) -> UOpenCV:
        """白の孤立点を除去する（8 近傍すべてが黒の白画素を黒に置換）。

        Returns:
            UOpenCV: 孤立点除去後の 2 値画像オブジェクト（`kind='binary'`）。

        Note:
            https://mojitoba.com/2018/10/28/fastest_access_numpy_array/ (2022/02/03)
        """
        return self._eliminate_isolated_points(255, "isolation_point_elimination_white()")

    def isolation_point_elimination_black(self) -> UOpenCV:
        """黒の孤立点を除去する（8 近傍すべてが白の黒画素を白に置換）。

        Returns:
            UOpenCV: 孤立点除去後の 2 値画像オブジェクト（`kind='binary'`）。
        """
        return self._eliminate_isolated_points(0, "isolation_point_elimination_black()")

    def _extract_components(self, minsize: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """2 値画像から連結成分を抽出し、最小面積以上の成分情報を返す。

        Args:
            minsize (int): 対象とする連結成分の最小面積（ピクセル数、`area >= minsize`）。

        Returns:
            tuple[numpy.ndarray, numpy.ndarray, numpy.ndarray, numpy.ndarray, numpy.ndarray, numpy.ndarray]:
                `(labels, stats, valid_mask, valid_ids, selected_stats, selected_centroids)`。
        """
        self._require_kind("binary")
        minsize = require_non_negative_int(minsize, name="minsize")

        _, labels, stats, centroids = cv2.connectedComponentsWithStats(self._bitmap)
        areas = stats[:, cv2.CC_STAT_AREA]
        valid_mask = areas >= minsize
        valid_mask[0] = False  # 0 は背景の番号

        valid_ids = np.flatnonzero(valid_mask)
        selected_stats = np.column_stack((valid_ids, stats[valid_ids])).astype(np.int64)
        selected_centroids = np.column_stack((valid_ids, centroids[valid_ids])).astype(np.float64)
        return labels, stats, valid_mask, valid_ids, selected_stats, selected_centroids

    def _labeling_result(
        self,
        log_entry: str,
        labels: np.ndarray,
        valid_ids: np.ndarray,
        selected_stats: np.ndarray,
        selected_centroids: np.ndarray,
    ) -> LabelingResult:
        """ラベリング結果と派生カラー画像をまとめた `LabelingResult` を生成する。

        Args:
            log_entry (str): 処理履歴に記録する文字列。
            labels (numpy.ndarray): 各画素のラベル番号配列（面積フィルタ前）。
            valid_ids (numpy.ndarray): 条件を満たすラベル ID 配列。
            selected_stats (numpy.ndarray): 抽出物体の統計情報 `[label_id, x, y, w, h, area]`。
            selected_centroids (numpy.ndarray): 抽出物体の重心 `[label_id, cx, cy]`。

        Returns:
            LabelingResult: 派生カラー画像とラベリング結果を保持するデータクラス。
        """
        image = self._derive(
            self._to_bgr_array(),
            log_entry,
            kind="color",
        )
        return LabelingResult(
            image=image,
            num=len(valid_ids),
            labels=labels,
            selected_stats=selected_stats,
            selected_centroids=selected_centroids,
        )

    def labeling_paint(self, minsize: int, pcolor=(0, 0, 255)) -> LabelingResult:
        """ラベリング処理を行い、条件を満たす白色領域を塗りつぶす。

        Args:
            minsize (int): 対象とする連結成分の最小面積（ピクセル数、`area >= minsize`）。
            pcolor (tuple[int, int, int], optional): 塗りつぶし色 (B, G, R)。

        Returns:
            LabelingResult: 塗りつぶし後のカラー画像（`image`）とラベリング結果
                （`num`, `labels`, `selected_stats`, `selected_centroids`）。

        Note:
            - https://qiita.com/spc_ehara/items/72e878fc131b151c01fa (2022/01/24)
            - https://dronebiz.net/tech/opencv/labeling (2022/01/24)
        """
        labels, _, valid_mask, valid_ids, selected_stats, selected_centroids = self._extract_components(minsize)
        result = self._labeling_result(
            f"labeling_paint(minsize={minsize})",
            labels,
            valid_ids,
            selected_stats,
            selected_centroids,
        )
        result.image._bitmap[valid_mask[labels]] = pcolor
        return result

    def labeling_overlay(self, minsize: int, pcolor=(0, 0, 255)) -> LabelingResult:
        """ラベリング処理を行い、条件を満たす白色領域を外接矩形とラベル番号で囲む。

        Args:
            minsize (int): 対象とする連結成分の最小面積（ピクセル数、`area >= minsize`）。
            pcolor (tuple[int, int, int], optional): | 色 (B, G, R)。

        Returns:
            LabelingResult: 矩形とラベル番号を| したカラー画像（`image`）とラベリング結果
                （`num`, `labels`, `selected_stats`, `selected_centroids`）。

        Note:
            https://okkah.hateblo.jp/entry/2018/08/02/163045 (2022/01/26)
        """
        labels, stats, _, valid_ids, selected_stats, selected_centroids = self._extract_components(minsize)
        result = self._labeling_result(
            f"labeling_overlay(minsize={minsize})",
            labels,
            valid_ids,
            selected_stats,
            selected_centroids,
        )

        # 物体情報を利用してラベリング結果を表示
        for i in valid_ids:
            # 各物体の外接矩形を赤枠で表示
            x0 = int(stats[i, cv2.CC_STAT_LEFT])
            y0 = int(stats[i, cv2.CC_STAT_TOP])
            x1 = x0 + int(stats[i, cv2.CC_STAT_WIDTH])
            y1 = y0 + int(stats[i, cv2.CC_STAT_HEIGHT])
            cv2.rectangle(result.image._bitmap, (x0, y0), (x1, y1), pcolor)
            cv2.putText(result.image._bitmap, str(int(i)), (x0, y1), cv2.FONT_HERSHEY_PLAIN, 1, pcolor)

        return result
