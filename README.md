# Laue Backscattering Simulator

## 概要 (Overview)

このアプリケーションは、結晶構造と入射X線の条件に基づき、X線ラウエ後方散乱パターンをシミュレートするためのデスクトップツールです。物理的に正確な構造因子計算をサポートし、Ewald球と逆格子点の関係を3Dで視覚化することができます。
UIはQLaueを参考に、Geminiにサポートしてもらいながら作成を行いました。
エラーなどありましたらご連絡ください。

## 主な機能 (Features)

-   **直感的なGUI**: 全てのパラメータをグラフィカルインターフェースで簡単に入力・操作できます。
-   **構造因子計算**: `Input Crystal`ダイアログから原子座標を入力することで、消滅則（禁制反射）を物理的に正しく計算します。
-   **Ewald球の3D可視化**: 入力した結晶の逆格子点とEwald球の関係を3Dで表示。結晶の回転操作が回折条件にどう影響するかを視覚的に理解できます。
-   **リアルタイム更新**: 各種パラメータ（波長、試料方位、回転など）を変更すると、シミュレーション結果が即座に更新されます。
-   **インタラクティブ操作**: Detector Map上でマウスをドラッグしてシミュレーションの中心を移動したり、回折スポットにカーソルを合わせてミラー指数をツールチップで確認できます。

## セットアップ (Setup)

1.  **リポジトリをクローン**
    ```bash
    git clone https://github.com/hirotsugu-tagami/Laue-Backscattering-Simulator
    cd laue_simulator
    ```

2.  **Python仮想環境の作成と有効化**
    ```bash
    python -m venv venv
    source venv/bin/activate  # macOS/Linux
    # venv\Scripts\activate    # Windows
    ```

3.  **必要なライブラリをインストール**
    ```bash
    pip install sys beautifulsoup4 PyQt5 numpy matplotlib
    ```

## 実行方法 (Usage)

```bash
python main.py