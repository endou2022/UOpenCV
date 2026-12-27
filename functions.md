# UOpenCV 関数・プロパティー一覧表

`UOpenCV` クラスで外部から利用できる公開プロパティー（9件）および公開メソッド（77件）を用途別にまとめた一覧です。

- **チェーンメソッド利用可否**:
  - **可**: `UOpenCV` インスタンスを返すため、そのまま次のメソッドへ連結できます。
  - **可（起点）**: クラスメソッド／静的メソッドで `UOpenCV` インスタンスを返すため、チェーンの先頭として利用できます。
  - **不可（`.image` で可）**: 結果データクラスを返しますが、`.image` プロパティーに `UOpenCV` が入っているため `result.image.xxx()` で継続できます。
  - **不可**: `UOpenCV` 以外を返す、またはプロパティーのため直接のメソッドチェーンはできません。

## 目次

- [プロパティー（画像情報・状態）](#プロパティー画像情報状態)
- [画像生成](#画像生成)
- [入出力・表示・設定読み込み](#入出力表示設定読み込み)
- [画素アクセス・画像計測・サンプリング](#画素アクセス画像計測サンプリング)
- [幾何変換・色変換・2値化・周波数変換](#幾何変換色変換2値化周波数変換)
- [シェーディング補正](#シェーディング補正)
- [ヒストグラム変換・階調・LUT 処理](#ヒストグラム変換階調lut-処理)
- [空間フィルタ・平滑化・鮮鋭化・微分](#空間フィルタ平滑化鮮鋭化微分)
- [モルフォロジー処理](#モルフォロジー処理)
- [エッジ・直線・円・輪郭検出](#エッジ直線円輪郭検出)
- [2値画像処理・細線化・ラベリング](#2値画像処理細線化ラベリング)
- [アート効果](#アート効果)
- [画像間演算](#画像間演算)

---

## プロパティー（画像情報・状態）

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `bitmap` | OpenCV の画像データ配列を返す | `np.ndarray \| None` | 不可 |
| `name` | 画像名を返す | `str` | 不可 |
| `kind` | 画像種別（`'no_data'`, `'color'`, `'gray'`, `'binary'`, `'fft'` など）を返す | `str` | 不可 |
| `shape` | 画像データの形状 (`shape`) を返す（未読み込み時は `None`） | `tuple[int, ...] \| None` | 不可 |
| `width` | 画像の幅（ピクセル数）を返す（未読み込み時は `0`） | `int` | 不可 |
| `height` | 画像の高さ（ピクセル数）を返す（未読み込み時は `0`） | `int` | 不可 |
| `ndim` | 画像データ配列の次元数を返す（未読み込み時は `0`） | `int` | 不可 |
| `log` | これまでの処理履歴リストを返す | `list[str]` | 不可 |
| `channel` | 画像のチャンネル数を返す（未読み込み時は `0`） | `int` | 不可 |

## 画像生成

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `from_array`（classmethod） | NumPy 配列からコピーして `UOpenCV` インスタンスを生成する | `UOpenCV` | 可（起点） |
| `blank_image`（staticmethod） | 高さ・幅・画素値を指定して単色のカラー画像を生成する | `UOpenCV` | 可（起点） |

## 入出力・表示・設定読み込み

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `imread` | 画像ファイルを読み込む（日本語パス対応） | `UOpenCV` | 可 |
| `imwrite` | 画像をファイルに保存する（日本語パス対応・履歴をリセット） | `UOpenCV` | 可 |
| `imshow` | 画像をウィンドウに表示する | `UOpenCV` | 可 |
| `waitKey` | キー入力を待機し、入力後にすべてのウィンドウを閉じる | `UOpenCV` | 可 |
| `read_lookuptable`（staticmethod） | TOML ファイルからルックアップテーブルを読み込む | `LookupTableData` | 不可 |
| `read_2d_filter`（staticmethod） | TOML ファイルから空間フィルタのデータを読み込む | `Filter2DData` | 不可 |

## 画素アクセス・画像計測・サンプリング

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `getpixel` | 指定座標の画素値を取得する（FFT 画像は複素数データ） | `np.ndarray \| np.generic` | 不可 |
| `setpixel` | 指定座標の画素値を設定する | `None` | 不可 |
| `get_neighborhood` | 指定座標中心の `(2*radius+1) x (2*radius+1)` 近傍データを取得する | `np.ndarray` | 不可 |
| `get3data` | 指定座標中心の 3x3 近傍データを取得する | `np.ndarray` | 不可 |
| `get7data` | 指定座標中心の 7x7 近傍データを取得する | `np.ndarray` | 不可 |
| `get_line_data` | 2 点間の線分上の画素データと統計量を取得する | `LineDataResult` | 不可 |
| `calcHist` | 指定領域（省略時は全領域）のヒストグラムと統計量を集計する | `HistogramResult` | 不可 |
| `projection_distribution_h` | 水平方向（行ごと）の周辺分布を集計する | `ProjectionResult` | 不可 |
| `projection_distribution_v` | 垂直方向（列ごと）の周辺分布を集計する | `ProjectionResult` | 不可 |
| `sampling_bgr` | BGR 色空間の範囲指定で領域を抽出する（カラー画像専用） | `UOpenCV` | 可 |
| `sampling_hsv` | HSV 色空間の範囲指定で領域を抽出する（カラー画像専用） | `UOpenCV` | 可 |

## 幾何変換・色変換・2値化・周波数変換

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `resize` | 画像サイズを倍率指定（`fx`, `fy`）で変更する | `UOpenCV` | 可 |
| `grayscale` | グレースケール画像へ変換する | `UOpenCV` | 可 |
| `monotone` | 輝度を保ったまま指定 BGR 色のモノトーン画像へ変換する | `UOpenCV` | 可 |
| `applyColorMap` | 疑似カラー表示に変換する | `UOpenCV` | 可 |
| `cvtColor` | カラー画像から指定色空間の単一チャンネルを抽出する | `UOpenCV` | 可 |
| `threshold` | 大域的 2 値化を行う（使用した閾値も返す） | `ThresholdResult` | 不可（`.image` で可） |
| `adaptiveThreshold` | 適応的 2 値化を行う | `UOpenCV` | 可 |
| `dft` | 2 次元離散フーリエ変換 (DFT) を実行し、パワースペクトル画像を返す | `UOpenCV` | 可 |
| `idft` | 逆離散フーリエ変換 (IDFT) で空間領域へ戻す（任意で周波数マスク適用） | `UOpenCV` | 可 |

## シェーディング補正

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `shading_black` | 黒基準画像を用いたシェーディング補正を行う（カラー画像専用） | `UOpenCV` | 可 |
| `shading_white_black` | 白・黒基準画像を用いたシェーディング補正を行う（カラー画像専用） | `UOpenCV` | 可 |
| `shading_unevenness` | 凹凸係数（平均化画像での除算）によるシェーディング補正を行う | `UOpenCV` | 可 |
| `shading_blackhat` | モルフォロジー演算 (BLACKHAT) を用いたシェーディング補正を行う | `UOpenCV` | 可 |

## ヒストグラム変換・階調・LUT 処理

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `equalize_hist_clahe` | コントラスト制限適応ヒストグラム平坦化 (CLAHE) を行う | `UOpenCV` | 可 |
| `equalizeHist` | ヒストグラム平坦化を行う（カラーは輝度チャンネルのみ） | `UOpenCV` | 可 |
| `normalize` | ヒストグラム正規化を行う（カラーは輝度チャンネルのみ） | `UOpenCV` | 可 |
| `expand_histogram` | 輝度範囲 `[min_val, max_val]` を `[0, 255]` に線形拡張する | `UOpenCV` | 可 |
| `stretch_histogram` | 輝度範囲 `[min1, max1]` を `[min2, max2]` に線形伸張する | `UOpenCV` | 可 |
| `bitwise_not_brightness` | 輝度チャンネルのみを反転する | `UOpenCV` | 可 |
| `bitwise_not` | 全チャンネルのネガポジ反転を行う | `UOpenCV` | 可 |
| `convert_histogram_avg_std` | 輝度の平均と標準偏差を指定してヒストグラムを変換する | `UOpenCV` | 可 |
| `convert_contrast_brightness` | 輝度チャンネルのコントラストと明るさを変更する | `UOpenCV` | 可 |
| `convertScaleAbs` | 全チャンネルのコントラストと明るさを変更する | `UOpenCV` | 可 |
| `lookup_table` | ルックアップテーブル処理を全チャンネルに適用する | `UOpenCV` | 可 |
| `lookup_table_brightness` | ルックアップテーブル処理を輝度チャンネルのみに適用する | `UOpenCV` | 可 |

## 空間フィルタ・平滑化・鮮鋭化・微分

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `filter2D` | 任意の畳み込みカーネルで空間フィルタ処理を適用する | `UOpenCV` | 可 |
| `blur` | 単純平滑化（平均化フィルタ）を行う | `UOpenCV` | 可 |
| `medianBlur` | メディアンフィルタを適用する | `UOpenCV` | 可 |
| `GaussianBlur` | ガウシアンフィルタを適用する | `UOpenCV` | 可 |
| `unsharp` | アンシャープフィルタ（エッジを残した鮮鋭化）を適用する | `UOpenCV` | 可 |
| `bilateralFilter` | バイラテラルフィルタ（エッジ保持平滑化）を適用する | `UOpenCV` | 可 |
| `edgePreservingFilter` | エッジを保持しつつ平滑化を行うフィルタを適用する | `UOpenCV` | 可 |
| `detailEnhance` | 細部強調フィルタを適用する | `UOpenCV` | 可 |
| `fastNlMeansDenoising` | ノンローカルミーンフィルタによるノイズ除去を行う | `UOpenCV` | 可 |
| `Sobel` | Sobel フィルタ（1 次微分フィルタ）を適用する | `UOpenCV` | 可 |
| `Laplacian` | Laplacian フィルタ（2 次微分フィルタ）を適用する | `UOpenCV` | 可 |

## モルフォロジー処理

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `erode` | 白い部分の収縮 (erosion) 処理を行う | `UOpenCV` | 可 |
| `dilate` | 白い部分の膨張 (dilation) 処理を行う | `UOpenCV` | 可 |
| `morphologyEx` | 各種モルフォロジー演算（オープニング、クロージング等）を行う | `UOpenCV` | 可 |

## エッジ・直線・円・輪郭検出

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `morphology_gradient` | 膨張画像と収縮画像の差分によるエッジ検出を行う | `UOpenCV` | 可 |
| `Canny` | Canny 法によるエッジ検出を行い 2 値画像を返す | `UOpenCV` | 可 |
| `HoughCircles` | ハフ変換で円を検出し、描画画像と円座標を返す | `HoughCirclesResult` | 不可（`.image` で可） |
| `HoughLinesP` | 確率的ハフ変換で線分を検出し、描画画像と線分座標を返す | `LineDetectionResult` | 不可（`.image` で可） |
| `FastLineDetector` | Fast Line Detector による線分検出を行う（`opencv-contrib-python` 必要） | `LineDetectionResult` | 不可（`.image` で可） |
| `LineSegmentDetector` | Line Segment Detector (LSD) による線分検出を行う | `LineDetectionResult` | 不可（`.image` で可） |
| `HoughLines` | 古典的ハフ変換で直線を検出する（2 値画像専用） | `HoughLinesDetectionResult` | 不可（`.image` で可） |
| `findContours` | 2 値画像から輪郭線を抽出し、描画画像と輪郭情報を返す | `ContoursResult` | 不可（`.image` で可） |

## 2値画像処理・細線化・ラベリング

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `thinning` | 2 値画像の白色領域を細線化する（`opencv-contrib-python` 必要） | `UOpenCV` | 可 |
| `isolation_point_elimination_white` | 白の孤立点を除去する（2 値画像専用） | `UOpenCV` | 可 |
| `isolation_point_elimination_black` | 黒の孤立点を除去する（2 値画像専用） | `UOpenCV` | 可 |
| `labeling_paint` | ラベリング処理を行い、条件を満たす白色領域を塗りつぶす（2 値画像専用） | `LabelingResult` | 不可（`.image` で可） |
| `labeling_overlay` | ラベリング処理を行い、外接矩形とラベル番号を描画する（2 値画像専用） | `LabelingResult` | 不可（`.image` で可） |

## アート効果

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `oilPainting` | 油絵風の画像に変換する（`opencv-contrib-python` 必要） | `UOpenCV` | 可 |
| `stylization` | 水彩画風の画像に変換する | `UOpenCV` | 可 |
| `pencilSketch` | 鉛筆画風の画像に変換する | `UOpenCV` | 可 |
| `posterization` | ポスタリゼーション（階調数の減色）を行う | `UOpenCV` | 可 |

## 画像間演算

| 名前 | 簡単な説明 | 戻り値の型 | チェーンメソッド |
| :--- | :--- | :--- | :--- |
| `addWeighted` | 2 つの画像を重み付き合成する | `UOpenCV` | 可 |
| `operation` | 2 つの画像に対して二項演算（`ADD`, `SUB`, `MUL`, `DIV`, `ABS`, `MAX`, `MIN`, `AND`, `OR`, `XOR`）を行う | `UOpenCV` | 可 |
