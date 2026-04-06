import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QLabel, QVBoxLayout,QHBoxLayout

class ChildWindow(QWidget):
    def __init__(self,msg):
        super().__init__()
        self.setWindowTitle("Child Window")
        self.setFixedSize(300, 200)

        layout = QVBoxLayout()
        label = QLabel(msg, self)
        layout.addWidget(label)
        self.setLayout(layout)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Main Window")
        self.setGeometry(100, 100, 600, 400)
        mywidget=QWidget()
        cw = ChildWindow("First Window")        
        cw1 = ChildWindow("Second Window") 
        master=QVBoxLayout()
        row1=QHBoxLayout()
        row2=QHBoxLayout()
        
        row1.addWidget(cw)
        row2.addWidget(cw1)
        master.addLayout(row1)
        master.addLayout(row2)
        mywidget.setLayout(master)
        self.setCentralWidget(mywidget)

        
        
if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec())