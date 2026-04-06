from PyQt6.QtWidgets import QWidget, QMessageBox, QLabel, QPushButton,QLineEdit, QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QIcon

class myFace(QWidget):
    
    def __init__(self):
        super().__init__()
        self.settings()
    
    def settings(self):
        self.setWindowIcon(QIcon("patrick.jpg"))
        self.setWindowTitle("Hi")
        