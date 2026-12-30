# UOpenCV

`opencv-contrib-python` (OpenCVのpythonライブラリ)をラップし、メソッドチェーンで直感的に画像処理を記述できる Python パッケージです。


## 特徴

- UOpenCV とは、OpenCV のラッパークラスです。<br>
`opencv-contrib-python` の関数の一部(＋本やホームページにあった画像処理)をクラス化して使いやすくしました。
- 画像処理ソフトを作るために作ったクラスです。<br>
画像処理ソフトとは独立していますので、クラスを利用して色々なソフトを作ることができます。
- ほとんどの関数が画像オブジェクト(UOpenCV)を返しますので、**メソッドチェーン**を作ることができます。<br>
  <a href="https://github.com/endou2022/UOpenCV/blob/main/functions.md">関数・プロパティー一覧表とメソッドチェーンの可否</a>
```python
UOpenCV('lena.png').imshow("org").grayscale().GaussianBlur(5).Canny(50, 150).imshow("test program").waitKey()
```

のように連結して記述できます。

- **日本語ファイルパス対応**: `imread()` / `imwrite()` は日本語パスでも安定動作します。<br>
OpenCVのデフォルトの読み書き関数は、日本語のパスが上手く処理できないことがあります。
- ほとんどの関数のパラメータが調整してあり、デフォルトのままで使うことができます。


## 動作要件

- Python >= 3.11
- `numpy >= 1.26`
- `opencv-contrib-python >= 4.8`

> **注意**: `FastLineDetector()`・`thinning()`（`cv2.ximgproc`）および `oilPainting()`（`cv2.xphoto`）を使用するため、必須依存として `opencv-contrib-python` を指定しています。すでに `opencv-python` がインストールされている環境では競合する場合があるため、必要に応じて `pip uninstall opencv-python` を行ってください。

## インストール

### PyPI からインストール

```bash
pip install uopencv
```

### ローカル開発用インストール

```bash
pip install -e ".[dev]"
```

## 使い方の例

```python
from uopencv import Filter2DData, LookupTableData, UOpenCV

# 画像読み込みとメソッドチェーン処理
UOpenCV("lena.png").grayscale().GaussianBlur(5).Canny(50, 150).imshow("Canny").waitKey().imwrite("lena_edges.png")

# 空間フィルタ
filter_data = UOpenCV.read_2d_filter("3x3 ラプラシアン1.toml")
kernel = filter_data.kernel * (filter_data.multiplier / filter_data.divisor)
result = UOpenCV("lena.png").filter2D(kernel, filter_data.offset, comment=filter_data.name).imshow("filter2D").waitKey()

# ルックアップテーブル
lut_data = UOpenCV.read_lookuptable("金属光沢1.toml")
result = UOpenCV("lena.png").lookup_table(lut_data.lut, comment=lut_data.name).imshow("lookup_table").waitKey()
```

## ライセンス
BSD３条項ライセンス　
[BSD 3-Clause License](https://github.com/endou2022/UOpenCV/blob/main/LICENSE)

(C)Copyright 2004-2026 Y.Endou All rights reserved
