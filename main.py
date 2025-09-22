import sys
from PyQt5.QtWidgets import QApplication
from modules.main_window import LaueSimulatorWindow

if __name__ == '__main__':
    """
    アプリケーションを初期化し、メインウィンドウを表示する。
    """
    app = QApplication(sys.argv)
    window = LaueSimulatorWindow()
    window.show()
    sys.exit(app.exec_())