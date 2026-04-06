import os
import queue
import sys
import threading
import traceback
import time
import ctypes
import argparse
import copy
import ctypes
import io
import pathlib
import signal



try :
    import numpy as np
except ImportError:
    print('Failed importing numpy. Please install it (pip install numpy).')
    exit(0)

try:
    import cv2
except ImportError:
    print('Failed importing cv2. Please install it (pip install opencv-python).')
    exit(0)

try:
    import  rsid_py
except ImportError:
    print('Failed importing rsid_py. Please install it.')
    exit(0)
 

from PyQt6.QtWidgets import QApplication, QWidget, QPushButton, QLineEdit, QLabel, QVBoxLayout,QHBoxLayout, QListWidget, QGridLayout,QTextEdit,QDateEdit,QGraphicsScene,QGraphicsView
from PyQt6.QtCore import QDate,Qt,QTimer,QTime,pyqtSignal
from PyQt6.QtGui import QIcon,QFont,QFontDatabase

import pyttsx3
 
class ClickableLabel(QLabel):
    clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
                self.clicked.emit()




class MyWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowIcon(QIcon('sps.png'))
        self.setWindowTitle("Face Attendance App")
        self.timer=QTimer(self)
        self.customFonts()
        self.initUI()
        self.text_to_speech()
         
        
    def customFonts(self):
        self.time_font=QFontDatabase.addApplicationFont('DS-DIGIT.TTF')
        
    def initUI(self):
        master_layout=QHBoxLayout()
        col1=QVBoxLayout()
        col2=QVBoxLayout()
        col3=QVBoxLayout()

        col1_head=QLabel("Arrived Staffs")
        col1_sub_head=QLabel("Total Nos : ")
        col1_list=QListWidget()
        col1.addWidget(col1_head,alignment=Qt.AlignmentFlag.AlignHCenter)
        col1.addWidget(col1_list)
        col1.addWidget(col1_sub_head,alignment=Qt.AlignmentFlag.AlignHCenter)
        
        col2_head=QLabel("Departure Staffs")
        col2_sub_head=QLabel("Total Nos : ")
        col2_list=QListWidget()
        col2.addWidget(col2_head,alignment=Qt.AlignmentFlag.AlignHCenter)
        col2.addWidget(col2_list)
        col2.addWidget(col2_sub_head,alignment=Qt.AlignmentFlag.AlignHCenter)
        
        #col3_head1=QLabel("ST.JOSEPH'S HOSPITAL")
        col3_head1=ClickableLabel("ST.JOSEPH'S HOSPITAL")
        col3_head1.clicked.connect(self.text_to_speech)
        
        col3_head1.setStyleSheet("font-size: 30px; font-weight:bold; color: orange; padding:5px;")
        col3_head2=QLabel("FACE ATTENDANCE SYSTEM")
        col3_head2.setStyleSheet("font-size: 20px; font-weight:bold; color: white; padding:5px;")
        
        font_time_family=QFontDatabase.applicationFontFamilies(self.time_font)[0];
        my_time_font=QFont(font_time_family,150)
        
        col3_head3=QLabel(QDate.currentDate().toString("dd MMM, yyyy"))
        col3_head3.setStyleSheet("font-size: 80px; text-transform: uppercase; font-weight:bold; color: hsl(9, 95.90%, 52.50%); padding:5px;")
        #col3_head3.setFont(my_time_font)
        self.cur_time=QLabel(QTime.currentTime().toString("hh:mm:ss AP"))
        self.cur_time.setStyleSheet("font-size: 100px; color: hsl(111,100%,50%);")
        col3_head4=self.cur_time
       
        col3_head4.setFont(my_time_font)
      
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)        
        
        
        col3_camera=QGraphicsView()
        scene = QGraphicsScene()
        col3_camera.setScene(scene)

        col3_head5=QLabel('Show Your Face Here')
                
        col3.addWidget(col3_head1,alignment=Qt.AlignmentFlag.AlignHCenter)
        col3.addWidget(col3_head2,alignment=Qt.AlignmentFlag.AlignHCenter)
        col3.addWidget(col3_head3,alignment=Qt.AlignmentFlag.AlignHCenter)
        col3.addWidget(col3_head4,alignment=Qt.AlignmentFlag.AlignHCenter)
        col3.addWidget(col3_camera)
        col3.addWidget(col3_head5,alignment=Qt.AlignmentFlag.AlignHCenter)
        
        master_layout.addLayout(col1)
        master_layout.addLayout(col3)
        master_layout.addLayout(col2)
        self.setLayout(master_layout)
               
                   
    def text_to_speech(self):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say("Welcome ")
        engine.runAndWait()   
        
    def update_time(self):
        self.cur_time.setText(QTime.currentTime().toString("hh:mm:ss AP"))


    
        

