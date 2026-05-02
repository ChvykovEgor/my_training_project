import sys
from PyQt5.QtWidgets import QApplication, QWidget, QMainWindow
from ui import Ui_MainWindow


class MyWidget(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.run()

    def run(self):
        self.graphicsView.clear()
        self.graphicsView.plot([j for j in range(2)], [i for i in [1, 2]], pen='r')


app = QApplication(sys.argv)
ex = MyWidget()
ex.show()
sys.exit(app.exec_())