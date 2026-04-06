
import sys
from PyQt6.QtWidgets import QApplication
from layouts import MyWindow


def main():
    app=QApplication(sys.argv)
    window=MyWindow()
    window.showMaximized()
    window.show()
    
    sys.exit(app.exec())
    

if __name__ == "__main__":
    main()
    

