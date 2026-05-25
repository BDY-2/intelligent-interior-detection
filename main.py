import sys
import os

# 将 src 目录加入搜索路径，确保 inference_engine 可导入
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

__import__("inference_engine")  # 必须最先加载，确保 onnxruntime DLL 正确初始化
from PyQt5.QtWidgets import QApplication
from main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
