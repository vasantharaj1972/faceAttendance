#!/usr/bin/env python3

import argparse
import copy
import subprocess
import ctypes
import io
import shutil
import math
import os
import pathlib
import queue
import signal
import sys
import threading
import time
from datetime import datetime, timedelta
import traceback
import socket
import uuid
#import cv2
from types import SimpleNamespace
import PIL
import pyautogui
import win32gui
import requests
import json
import ftplib
import urllib.request
import psutil
import base64
#the following lines for sending email
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

try:
    from PyQt6.QtCore import QDate,Qt,QTimer,QTime,pyqtSignal
except ImportError:
    print('Failed importing PyQt6. Please install it (pip install PyQt6).')
    exit(1)

try:
    import numpy as np
except ImportError:
    print('Failed importing numpy. Please install it (pip install numpy).')
    print('  On Ubuntu, you may install the system wide package instead: sudo apt install python3-numpy')
    exit(1)

try:
    import tkinter as tk
    import tkinter.ttk as ttk
    from tkinter import messagebox, simpledialog
    import ttkbootstrap as tb
    from ttkbootstrap import Style
    from ttkbootstrap.constants import *

except ImportError as ex:
    print(f'Failed importing tkinter ({ex}).')
    print('  On Ubuntu, you also need to: sudo apt install python3-tk')
    print('  On Fedora, you also need to: sudo dnf install python3-tkinter')
    exit(1)

try:
    from PIL import Image, ImageDraw, ImageOps, ImageTk
except ImportError as ex:
    print(f'Failed importing PIL ({ex}). Please install Pillow *version 9.1.0 or newer* (pip install Pillow).')
    print(
        '  On Ubuntu, you may install the system wide package instead: sudo apt install python3-pil python3-pil.imagetk')
    exit(1)

import rsid_py
import cv2
import pyttsx3
from settings import basics
from database4facedetect import staff
from dayStaff import dayStaff
from trigger import send_notification as mail
from localDB import localDB
from listviewX import listview

CASCASE_CLASSIFIER = cv2.CascadeClassifier(r"c:/psense/haarcascade_frontalface_default.xml")
'''
def check_internet():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except OSError:
        return False
    

if check_internet():
    print("Internet is connected")
else:
    print("Sorry, No Internet. Please connect with Internet for running a program.")
    sys.exit(0)
'''
    
    
print('Version: ' + rsid_py.__version__)

# globals
WINDOW_NAME = 'Hungry Minds, India'


class Controller(threading.Thread):
    status_msg: str
    detected_faces: list[dict]  # array of (faces, success, user_name)
    running: bool = True
    window_init: bool = False
    image_q: queue.Queue = queue.Queue()
    snapshot_q: queue.Queue = queue.Queue()
    identified_q : queue.Queue = queue.Queue()

    def __init__(self, port: str, camera_index: int, dump_mode: rsid_py.DumpMode):
        super().__init__()
        self.preview = None
        self.status_msg = ''
        self.detected_faces = []
        self.last_auth_time = 0


        #self.face_cascade=cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
        self.port = port
        self.camera_index = camera_index
        self.dump_mode = dump_mode
        if self.dump_mode in [rsid_py.DumpMode.CroppedFace, rsid_py.DumpMode.FullFrame]:
            self.status_msg = '-- Dump Mode --' \
                if rsid_py.DumpMode.FullFrame == self.dump_mode else '-- Cropped Face --'
            (pathlib.Path('.') / 'dumps').mkdir(parents=True, exist_ok=True)
            if not (pathlib.Path('.') / 'dumps').exists():
                raise RuntimeError('Unable to create dumps directory.')
        self.rsid_authenticator = rsid_py.FaceAuthenticator(self.port)


    def reset(self):
        self.status_msg = ''
        self.detected_faces = []

    def on_result(self, result, user_id=None):
        success = result == rsid_py.AuthenticateStatus.Success
        self.status_msg = f'Success "{user_id}"' if success else str(result)
        if success:
            self.identified_q.put(user_id)

            #self.cap_img=wallimage
            #cv2.imwrite(f"c:/psense/uphotos/{user_id}.jpg",wallimage)
            
        # find next face without a status
        for f in self.detected_faces:
            if 'success' not in f:
                f['success'] = success
                f['user_id'] = user_id
                break

    def on_progress(self, p: rsid_py.FacePose):
        self.status_msg = f'on_progress {p}'

    def on_hint(self, hint: rsid_py.AuthenticateStatus | rsid_py.EnrollStatus | None):
        self.status_msg = f'{hint}'

    def on_faces(self, faces: list[rsid_py.FaceRect], timestamp: int):
        self.status_msg = f'detected {len(faces)} face(s)'
        self.detected_faces = [{'face': f} for f in faces]

    def auth_loop(self):
        #with rsid_py.FaceAuthenticator(self.port) as f:
            #self.status_msg = "Authenticating.."
         self.rsid_authenticator.authenticate_loop(on_hint=self.on_hint, on_result=self.on_result, on_faces=self.on_faces)
   
   
    def auth_example(self,img=None):
            self.rsid_authenticator.authenticate(on_hint=self.on_hint, on_result=self.on_result, on_faces=self.on_faces)
        

    #converting text to speech
    def text_to_voice(self,msg):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say(msg)
        engine.runAndWait()   



    def get_enrolled_userids(self):
        #with rsid_py.FaceAuthenticator(self.port) as f:
        return self.rsid_authenticator.query_user_ids()

    def user_exists(self,user_id):
        #with rsid_py.FaceAuthenticator(self.port) as f:
        return str(user_id) in self.rsid_authenticator.query_user_ids()
             
                
    #########################
    # Preview
    #########################
    def on_image(self, image: rsid_py.Image):
        if not self.running:
            return
        try:
            buffer = memoryview(image.get_buffer())
            arr = np.asarray(buffer, dtype=np.uint8)
            array2d = arr.reshape((image.height, image.width, -1))
            
            gray = cv2.cvtColor(array2d, cv2.COLOR_BGR2GRAY)
            faces = CASCASE_CLASSIFIER.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=9)
            self.image_q.put(array2d.copy())
            
            if len(faces) > 0:
                #for (x,y,w,h) in faces:
                    #cap_img=array2d[y:y+h, x:x+w]
                if time.time() - self.last_auth_time > 1:  # 2 sec gap
                        self.last_auth_time = time.time()
                        self.auth_example(array2d)
            
                
            #threading.Thread(target=self.detect_faces(array2d))
            #Image.fromarray(array2d).save(f'./dumps/{str(uuid.uuid1())}.jpg')
        except Exception:
            print("Exception")
            print("-" * 60)
            traceback.print_exc(file=sys.stdout)
            print("-" * 60)

    def on_snapshot(self, image: rsid_py.Image):
        #print(self.dump_mode)
        #print(image)
        try:
            if self.dump_mode == rsid_py.DumpMode.FullFrame:
                buffer = copy.copy(bytearray(image.get_buffer()))
                dump_path = (pathlib.Path('.') / 'dumps' / f'timestamp-{image.metadata.timestamp}')
                dump_path.mkdir(parents=True, exist_ok=True)
                print(f"frame metadata: "
                      f"ts: {image.metadata.timestamp}, "
                      f"status: {image.metadata.status}, "
                      f"sensor_id: {image.metadata.sensor_id}, "
                      f"exposure: {image.metadata.exposure}, "
                      f"gain: {image.metadata.gain}, "
                      f"led: {image.metadata.led}")
                file_name = (f'{image.metadata.timestamp}-{image.metadata.status}-{image.metadata.sensor_id}-'
                             f'{image.metadata.exposure}-{image.metadata.gain}.w10')
                file_path = dump_path / file_name
                with open(file_path, 'wb') as fd:
                    fd.write(buffer)
                print(f'RAW File saved to: {file_path.absolute()}')
            elif self.dump_mode == rsid_py.DumpMode.CroppedFace:
                buffer = image.get_buffer()
                print('Dump Mode')
                # https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.frombytes
                # https://pillow.readthedocs.io/en/stable/handbook/writing-your-own-image-plugin.html#the-raw-decoder
                image = Image.frombytes('RGB', (image.width, image.height), buffer, 'raw',
                                        'RGB', 0, 1)
                self.snapshot_q.put(image)
        except Exception:
            print("Exception")
            print("-" * 60)
            traceback.print_exc(file=sys.stdout)
            print("-" * 60)

    def start_preview(self):
        preview_cfg = rsid_py.PreviewConfig()
        preview_cfg.camera_number = self.camera_index
        if self.dump_mode == rsid_py.DumpMode.FullFrame:
            preview_cfg.preview_mode = rsid_py.PreviewMode.RAW10_1080P  # In dump mode, we can use RAW10
        elif self.dump_mode in [rsid_py.DumpMode.CroppedFace, rsid_py.DumpMode.Disable]:
            preview_cfg.preview_mode = rsid_py.PreviewMode.MJPEG_1080P

        self.preview = rsid_py.Preview(preview_cfg)
        self.preview.start(preview_callback=self.on_image, snapshot_callback=self.on_snapshot)

    def run(self):
        self.start_preview()
        #self.auth_loop()
        while self.running:
            time.sleep(0.1)
        self.preview.stop()
        self.preview = None
        print("Controller thread exited")

    def exit_thread(self):
        self.status_msg = 'Bye.. :)'
        self.running = False
        time.sleep(0.1)


class GUI(tk.Tk):
    def __init__(self, controller: Controller,db_staff):
        super().__init__(className=WINDOW_NAME)
        self.scaled_image = None
        self.image = None
        self.snapshot_image = None
        self.controller = controller
        self.reset_handle = None
        self.video_update_handle = None
        self.authenticate_handle = None
        self.resize_handle = None
        self.snapshot_handle = None
        self.staff=db_staff
        self.timer=QTimer()
        self.style=Style(theme="cyborg") #cyborg
        self.inst=self.staff.getActiveSession()
        self.func_call_queue = queue.Queue()
        self.settings=basics()
        self.popup_img = ImageTk.PhotoImage(Image.open("c://psense/cal.png").resize((170,170)))

        if self.is_server_reachable(self.settings['host']):
            print("LAN server is reachable.")
        else:
            print("Cannot connect to LAN server.")
        
        #self.network=localDB(self.settings['network_path'])

        if not self.inst:
            print("-" * 60)
            print('The Active Session Attendance Year is not found.')
            print("-" * 60)
            os._exit(1)
        
        self.ayear=self.inst['AYEAR']
        self.title(self.inst['NAME']+" "+self.ayear)
        
        #max_w = int(720 / 1.5)
        max_w= self.winfo_screenwidth()
        #max_h = int(1280 / 1.5) - 25
        max_h=self.winfo_screenheight()
        
        self.attributes('-fullscreen',True)
        self.geometry(f"{max_w}x{max_h}")
        #self.minsize(int(max_w / 1.5), int(max_h / 2.5))
        self.maxsize(max_w, max_h)
        self.today=datetime.now().strftime("%Y-%m-%d")
        #print("Today date is ",self.today)
        oneday = timedelta(days=1)
        previous_date = datetime.now() - oneday
        self.yesterday = previous_date.strftime("%Y-%m-%d")
        print(f'Yesterday Date is {self.yesterday}')

        max_w=int(self.winfo_screenwidth() / 1.5)
        #max_h = int(1280 / 1.5) - 25
        max_h=int(self.winfo_screenheight() / 1.5)

        self.speak_engine = pyttsx3.init()
        voices=self.speak_engine.getProperty('voices')
        self.speak_engine.setProperty('voice',voices[1].id)  

        print(f'Screen size : {max_w} x {max_h}')
        stfrecords=self.staff.readStaffs()
        stfposts=self.staff.readPosts()
        stfcats=self.staff.readCats()
        self.users={}   #this is dictionary
        self.absentees= set()  #this is set
        self.celebrities= set()
        self.attendance = {}
        self.nightDUTY= set()
        self.checkedIN= set()
        self.checkedOUT= set()
        self.speaking = False
      
      

        enroll_ids=self.controller.get_enrolled_userids()

            
        forgotten=""
        enrolled=""
        #creation of user objects for every staff picked from database
        for row in stfrecords:

            # Search and getting the POST Full Name
            found_post = next((prow for prow in stfposts if prow["ID"] == int(row["POST"])), None)
            
            if found_post:
                row["POST"]=found_post['HEAD']

            if row["CAT"]:
                # Search and getting the CAT Full Name
                found_cat = next((crow for crow in stfcats if crow["ID"] == int(row["CAT"])), None)
                
                if found_cat:
                    row["CAT"]=found_cat['HEAD']
            #print(SimpleNamespace(**row))
            #print(row)
            self.users[row["ID"]] = dayStaff(self.today,self.ayear,SimpleNamespace(**row))
            '''
            if (os.path.exists('c://psense/sphotos/dummy.jpg')):
                    if (os.path.exists('c://psense/sphotos/'+str(row["ID"])+".jpg")==False):
                        shutil.copy2('c://psense/sphotos/dummy.jpg', 'c://psense/sphotos/'+str(row["ID"])+'.jpg')
            '''
            if str(row["ID"]) in enroll_ids:
                      enrolled=enrolled + "," + str(row["ID"])
            else:
                      forgotten=forgotten + "," +str(row["ID"])

            self.absentees.add(row['ID'])
            if (self.users[row["ID"]].birthday) :
                self.celebrities.add(row['ID'])
            #print(f'BIRTHDAY of {row["ID"]} : ', self.users[row["ID"]].dob, self.today, self.users[row["ID"]].birthday)
        #print(self.users[131].sfname)        
        print('App Started @ ',datetime.now().time().strftime("%H:%M:%S"))
        print('Total No. of Staffs ',len(self.users))
        print('Total No. of Staffs enrolled in this Machine ',len(enrolled.split(",")))
        print('Total No. of Staffs not enrolled in this Machine ',len(forgotten.split(",")))
        pathlib.Path(os.path.join(self.settings['forgotten'], f"{self.settings['machine_id']}.txt")).write_text(forgotten)
        pathlib.Path(os.path.join(self.settings['enrolled'], f"{self.settings['machine_id']}.txt")).write_text(enrolled)

        data = {"enrolled":  enrolled, "forgotten": forgotten, "machine_id": self.settings['machine_id'] }
        try:
            response = requests.post(f"{self.settings['server']}/share_enrollment.php", json=data)
            print("Sharing the Enrolled Users Status to Server :", response.text)
        except Exception as e:
            print("Error:", e)

        leaves=self.staff.getStaffLeaveSummary(self.ayear)
        if leaves is not None:
            for leave in leaves:
                    int_uid=int(leave['SID'])
                    if int_uid in self.users:
                       if leave['XATT'] is not None:
                           self.users[int_uid].update_leave(leave['XATT'],datetime.now().month,datetime.now().year)  
                         
        #print(self.absentees)
        #print(vars(self.users[123]))
        
        #get staff day attendance Timing from database
        #plans=self.staff.getStaffTimingX(self.today,self.ayear)
        self.plans=self.staff.getStaffTimingX(self.today)
        #print(plans[123]['STATUS'])
        #sys.exit()

        #local_cins,local_couts=self.network.get_dayPunches(self.today)
        for key, sub_dict in self.plans.items():
                if int(key) in self.users:
                    self.users[int(key)].update_timingPlanX(sub_dict)
                    #print(self.users[int(plan['SID'])])
        #print(self.users[505].night)
        #self.users[505].update_timingPlanX(self.plans[505])

        #get Staff morning attendance who all had marked
        chkins=self.staff.getStaffAttendance(self.today,'IN',self.ayear)
        #print('Checked-IN : ',chkins)
        if chkins is not None:
            for checkin in chkins:
                    int_uid=int(checkin['SID'])
                    if int_uid in self.users:
                        self.users[int_uid].update_checkedIN(checkin['XCHECK'])
                        if self.users[int_uid].present_today:
                            self.absentees.discard(int_uid)
                            self.checkedIN.add(int_uid)
                            self.attendance[self.time_to_seconds(checkin['XCHECK'].split('$')[4])]=f"{int_uid}-IN-"
                        '''
                        if int_uid not in db_cins:
                            ytim=checkin['XCHECK'].split('$')[4]
                            self.network.insert_record(int_uid,self.today,'IN',ytim)
                        '''
        #print(self.checkedIN) 
        # yesterday day off staffs Attendance Marking as Dayoff if not present...
        # $2025-02-14$OUT$PR$14:30$Sick$|

        dayoff_rows=self.staff.getDayOffStaffs(self.yesterday)
        if len(dayoff_rows) > 0:
            print("Marking DAYOFF FOR YESTERDAY STAFFS WHO WERE SET DAY OFF IN SHIFT PLANNER")
            for dayof in dayoff_rows:
                 if dayof['DAYOFF']:
                    dayof_staffs=dayof['DAYOFF'].split("|")      
                    for xdos in dayof_staffs:
                        if xdos:
                            dsids=xdos.split('$')
                            #print(dsids)
                            dsid=dsids[1]
                            plate='$'+dayof['PDATE']+'$IN$OF$'+dayof['CIN']+'$DAYOFF$|'
                            self.staff.updateIN(int(dsid),self.yesterday,plate,self.ayear)
                            plate='$'+dayof['PDATE']+'$OUT$OF$'+dayof['COUT']+'$DAYOFF$|'
                            self.staff.updateOUT(int(dsid),self.yesterday,plate,self.ayear)
                        #print('I am counted as NightDuty')
            pass


        night_duty_rows=self.staff.getNightDutyStaffs(self.yesterday)
        #print(night_duty)
        if len(night_duty_rows) > 0:
            night_duty=night_duty_rows[0]
            if night_duty['CHECKEDINS']:
                night_duty_staffs=night_duty['CHECKEDINS'].split("|")
                for ndstf in night_duty_staffs:
                    if ndstf:
                        xprts=ndstf.split("$")
                        int_uid=int(xprts[1])
                        if int_uid in self.absentees:
                            self.users[int_uid].checkin=xprts[3]
                            self.users[int_uid].dep=xprts[4]
                            self.absentees.discard(int_uid)
                            self.checkedIN.add(int_uid)        
                            self.nightDUTY.add(int_uid)
                            #print('I am counted as NightDuty')
                pass

        #get Staff morning attendance who all had marked
        chkouts=self.staff.getStaffAttendance(self.today,'OUT',self.ayear)
        if chkouts is not None:
            for checkout in chkouts:
                    int_uid=int(checkout['SID'])
                    if int_uid in self.users:
                        self.users[int_uid].update_checkedOUT(checkout['XCHECK'])
                        if self.users[int_uid].present_today:
                            self.absentees.discard(int_uid)
                            self.checkedIN.discard(int_uid)
                            self.checkedOUT.add(int_uid)
                            self.attendance[self.time_to_seconds(checkout['XCHECK'].split('$')[4])]=f"{int_uid}-OUT-"
                        '''
                        if int_uid not in local_couts:
                            ytim=checkout['XCHECK'].split('$')[4]
                            self.network.insert_record(int_uid,self.today,'OUT',ytim)
                        '''    
        
        self.att_staffs = {}

        #camera view begins and start capturing
        self.controller.start()
        
        #print(list(sorted(self.attendance.items()))[-10:])
       
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=8)
        self.grid_rowconfigure(1, weight=2)
        #self.grid_rowconfigure(2, weight=1)
        
        self.window_width = self.winfo_screenwidth()
        self.window_height = self.winfo_screenheight()
        #BACKGROUND COLOR CODE
        #color="#fcf5ed" 
        color="#f3f7ec" 
        #content-frame:checkOUT frame        
        self.checkOUT_frame = tk.Frame(self, borderwidth=1, highlightbackground="green",  highlightcolor="green",  highlightthickness=5 )
        self.checkOUT_frame.grid(row=0, column=0, padx=(5, 5), pady=(5, 5), sticky="nsew" )
        self.checkOUT_frame.config(bg=color)
        self.canvasD=tk.Canvas(self.checkOUT_frame, height=100)
        self.canvasD.pack()
        self.canvasD.config(bg=color)
        # Draw shadow text
        self.canvasD.create_text(202, 43, text=QDate.currentDate().toString("dd MMM, yyyy").upper(), font=("Arial", 40,'bold'), fill="gray")

        # Draw the main text on top
        self.canvasD.create_text(200, 40, text=QDate.currentDate().toString("dd MMM, yyyy").upper(), font=("Arial", 40,'bold'), fill="#ff7f3e")


        self.mrkstaff_name=tk.Label(self.checkOUT_frame, text=QTime.currentTime().toString("hh:mm:ss AP"), font=('Helvetica',50,'bold'),fg="#e52020")
        self.mrkstaff_name.pack(pady=0)

        #ff7f3e 
        si=Image.open(r"c:\psense\sjh.jpg")
        si=si.resize((450,250))
        #si=self.create_rounded_image(r"c:\psense\sjh.jpg",50);
        
        stfImage=ImageTk.PhotoImage(si)
        self.mrkstaff_img=tk.Label(self.checkOUT_frame )
        self.mrkstaff_img.pack(pady=15)
        self.mrkstaff_img.config(image=stfImage)
        self.mrkstaff_img.update()
        
        self.mrkstaff_img.image=stfImage
        
        self.mrkstaff_img_label=tk.Label(self.checkOUT_frame,text="ST. JOSEPH'S HOSPITAL",font=('Helvetica',19,'bold'))
        self.mrkstaff_img_label.pack(pady=0)
        self.mrkstaff_img_label.config(bg=color,fg="#b17457")        

        self.mrkstaff_name.configure(bg=color,fg="#fb4141")
        self.mrkstaff_status=tk.Label(self.checkOUT_frame, text="CURRENT STATUS ",font=('Helvetica',25,'bold'))
        self.mrkstaff_status.pack(pady=30)
        self.mrkstaff_status.config(bg=color,fg="#088395")
        
        self.stats1=tk.Frame(self.checkOUT_frame)
        self.stats1.pack(fill=tk.BOTH,pady=10)
        self.stats1.config(bg=color)
        self.stats1.grid_rowconfigure(0,weight=1)
        self.stats1.grid_columnconfigure((0,1,2),weight=1)
        
        text0=tk.Label(self.stats1,text="TOTAL STAFFS", font=('Arial',12,'bold'))
        text0.grid(row=0,column=0, padx=(0,0))
        text0.config(bg=color, fg="#c62300")
        
        
        
        text2=tk.Label(self.stats1,text='CHECKED-IN',font=('Arial',12,'bold'))
        text2.grid(row=0,column=1, padx=(0,0))
        text2.config(bg=color, fg="#c62300")
        
        text3=tk.Label(self.stats1, text="CHECKED-OUT",font=('Arial',12,'bold'))
        text3.grid(row=0,column=2)
        text3.config(bg=color, fg="#c62300")
        
        self.stats=tk.Frame(self.checkOUT_frame)
        self.stats.pack(fill=tk.BOTH)
        self.stats.config(bg=color)
        self.stats.grid_rowconfigure(0,weight=1)
        self.stats.grid_columnconfigure((0,1,2),weight=1)
        
        canvas1 = tk.Canvas(self.stats, width=130, height=130,  highlightthickness=0)
        canvas1.grid(row=0, column=0)
        canvas1.config(bg=color)
        
        # Draw a circle (oval with equal width and height)
        x, y, r = 50, 50, 48  # Center (x, y) and radius (r)
        canvas1.create_oval(x-r, y-r, x+r, y+r, fill="#3081d0", outline="black", width=3)

        # Display the 3-digit number inside the circle
        canvas1.create_text(x, y, text=str(len(self.users)), font=("Arial", 30, "bold"), fill="white")

        self.canvaIN = tk.Canvas(self.stats, width=130, height=130,  highlightthickness=0)
        self.canvaIN.grid(row=0, column=1)
        self.canvaIN.config(bg=color)
        # Draw a circle (oval with equal width and height)
        x, y, r = 50, 50, 48  # Center (x, y) and radius (r)
        self.canvaIN.create_oval(x-r, y-r, x+r, y+r, fill="#088395", outline="black", width=3)

        # Display the 3-digit number inside the circle
        self.canvaIN.create_text(x, y, text="0", font=("Arial", 30, "bold"), fill="white")
        
        

        self.canvaOUT = tk.Canvas(self.stats, width=130, height=130,  highlightthickness=0)
        self.canvaOUT.grid(row=0, column=2)
        self.canvaOUT.config(bg=color)
        # Draw a circle (oval with equal width and height)
        x, y, r = 50, 50, 48  # Center (x, y) and radius (r)
        self.canvaOUT.create_oval(x-r, y-r, x+r, y+r, fill="#e52020", outline="black", width=3)

        # Display the 3-digit number inside the circle
        self.canvaOUT.create_text(x, y, text="0", font=("Arial", 30, "bold"), fill="white")
        



        #content-frame:Camera frame
        self.camera_frame = tk.Frame(self, borderwidth=1, highlightbackground="orange",  highlightcolor="orange",  highlightthickness=5 )
        self.camera_frame.grid(row=0, column=1, padx=(5,5),pady=(2,2),  sticky="nsew" )
        self.camera_frame.config(bg="black")
        
 
        self.head2=tk.Label(self.camera_frame, text=f"{self.settings['machine_id'].upper()} CAMERA VIEW",  font=('Helvetica',20,'bold')  )
        self.head2.grid(row=0, column=0, padx=0, pady=5 )
        self.head2.configure(background="black",fg="#d9dfc6")
 

        self.canvas = tk.Canvas(self.camera_frame, bg='black' )
        self.canvas.grid(row=1, column=0, padx=0, pady=0 )
        self.canvas.configure(width=max_w/3, height=max_h)
        
        self.camera_frame.grid_rowconfigure(0,weight=1)
        self.camera_frame.grid_rowconfigure(1,weight=9)
        self.camera_frame.grid_columnconfigure(0,weight=1)
      
         
         #BACKGROUND COLOR CODE
        #color="#fcf5ed" 
        color="#fffbf5" 
        #content-frame:LIST frame        
        self.list_frame = tk.Frame(self,borderwidth=1, highlightbackground="red",  highlightcolor="red",  highlightthickness=5 )
        self.list_frame.grid(row=0, column=2, padx=(5, 5), pady=(5, 5), sticky="nsew" )
        self.list_frame.config(bg=color)
        self.lhead1=tk.Label(self.list_frame, text="STAFF ATTENDANCE TIMING",  font=('Helvetica',20,'bold')   )
        self.lhead1.pack(pady=(5,5))
        self.lhead1.config(bg=color, fg="#B82132")

        self.lhead2=tk.Frame(self.list_frame, height=2, width=370, bg="black")
        self.lhead2.pack(pady=2)



        self.list_canvas=tk.Canvas(self.list_frame,height=max_h )
        self.list_canvas.pack(pady=20,fill="both",expand=True)
        self.list_canvas.config(bg=color)

        self.list_scrollbar=tk.Scrollbar(self.list_frame,orient="vertical", command=self.list_canvas.yview)

        self.check_frame = tk.Frame(self.list_canvas)
        self.check_frame.pack()
        self.check_frame.config(bg=color)
        self.check_frame.bind("<Configure>", lambda e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))
        

        self.list_canvas.create_window((0,0), window=self.check_frame,  anchor="nw")
        self.list_canvas.configure(yscrollcommand=self.list_scrollbar.set)

        #self.checkIN_scrollbar.grid(row=0,column=0,sticky="nse")


        #self.checkIN_frame.grid(row=0, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew" )
        #self.checkIN_frame.config(bg="black")

        self.list_canvas.bind("<Enter>",  lambda event : self.list_canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.list_canvas.bind("<Leave>", lambda event : self.list_canvas.unbind_all("<MouseWheel>"))

        self.clearSharingFolder()
        self.display_staffs(self.check_frame)
                   
        #self.news=self.get_google_news()
        
        #footer frame    
        self.footer_frame = tk.Frame(self)
        self.footer_frame.grid(row=1,column=0,sticky="nsew",columnspan=3)
        self.footerLabel="ST. JOSEPH'S HOSPITAL, GOMTI NAGAR, LUCKNOW, UTTAR PRADESH"
        self.news_label= tk.Label(self.footer_frame, text=self.footerLabel, foreground="red", font=('Arial', 25,'bold'))
        self.news_label.pack(fill="both", pady=10, expand=True)
        self.footer_frame.config(bg="#0b2447")
        self.news_label.config(bg="#0b2447")
        self.news_label.config(fg="#fffdf0")
        #threading.Thread(target=self.scroll_news, daemon=True).start()
        

        #popup window
        self.popup=tk.Toplevel(self)
        self.popup.withdraw() 
        self.popup.title("Attendance Report Window")
        self.popup.resizable(False, False)
        self.popup.protocol("WM_DELETE_WINDOW", lambda: self.popup.withdraw()) 

        #popup.overrideredirect(True)
        # Set window size
        p_width, p_height = 900, 250
        self.popup.geometry(f"{p_width}x{p_height}")

        # Get screen width and height
        p_screen_width = self.popup.winfo_screenwidth()
        p_screen_height = self.popup.winfo_screenheight()

        # Calculate x and y coordinates to center the window
        p_x = (p_screen_width // 2) - (p_width // 2)
        p_y = (p_screen_height // 2) - (p_height // 2)
        
        self.popup.geometry(f"{p_width}x{p_height}+{p_x}+{p_y}")  # Position the window at the center
        self.popup.config(bg="#fcffe0")
        
         
        
        img_lbl=tk.Label(self.popup,image=self.popup_img)
        img_lbl.pack(side="left", padx=10, pady=10)
        
        msg_frame=tk.Frame(self.popup)
        msg_frame.pack(side="left", pady=10, padx=20)
        msg_frame.config(bg="#fcffe0")
        
        self.popup_line1=tk.Label(msg_frame,  font=("Helvetica", 22,"bold"), wraplength=670, justify="center" )
        self.popup_line1.grid(row=0,column=0,pady=(0,20), sticky="nsew")
        self.popup_line1.config(bg="#fcffe0", fg="#27548a")
        self.popup_line2=tk.Label(msg_frame,font=("Helvetica", 20,"bold"),wraplength=670, justify="center" )
        self.popup_line2.grid(row=1,column=0,pady=(20,10), ipadx=10, sticky="nsew")
        self.popup_line2.config(bg="#fcffe0", fg="black")

        #popup definition ends here
               
       
        self.timeColor="black"
        self.after(1000,self.update_time)

        
      
        # Canvas
        self.reset_canvas = True
        self.canvas_image_id = None
        self.canvas_text_id = None
        self.canvas_text_bg_id = None
        self.canvas_snapshot_image_id = None

       
               # Window bindings
        self.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.bind('<Escape>', lambda e: self.exit_app())
        self.bind("<Configure>", self.resize)


        style = ttk.Style(self)
        if sys.platform.startswith('win'):
            style.theme_use('vista')
        else:
            style.theme_use('clam')

        self.bind("<Key>", self.key_event)
        self.after(50, self.update_video)
        self.after(200, self.update_app_icon)
        #self.after(100,self.anyone_authenticated)

        # Start a worker thread to process queued function calls
        worker_thread = threading.Thread(target=self.process_function_calls, daemon=True)
        worker_thread.start()

        threading.Thread(target=self.update_attendance, daemon=True).start()

        self.identified_justnow=''
        threading.Thread(target=self.anyone_authenticated, daemon=True).start()

        #threading.Thread(target=self.update_celebrities, daemon=True).start()

    def seconds_to_time(self,total_seconds):
        h = total_seconds // 3600
        m = (total_seconds % 3600) // 60
        s = total_seconds % 60
        return f"{h:02}:{m:02}:{s:02}"
    
    def time_to_seconds(self,time_str):
        toks=time_str.split(":")
        if (len(toks)>2):
            h, m, s = map(int, time_str.split(":"))
            return h * 3600 + m * 60 + s
        if (len(toks)>1):
            h, m = map(int, time_str.split(":"))
            return h * 3600 + m * 60 
        try:
            x=int(toks[0])*3600        
            return x
        except Exception as e:
             print('Time Conversion Error')

        return 0


    def is_server_reachable(self,ip, port=3306):  # MySQL default port
        try:
            with socket.create_connection((ip, port), timeout=2):
                return True
        except:
            return False

    def memory_used(self):
        mem = psutil.virtual_memory()
        per = mem.percent
        print("Used Memory:", mem.used / 1024 / 1024, "MB")
        print("Used Memory %:", per , "%")
   
    def update_celebrities(self):
        while True:
            for sid in self.celebrities:
                img = Image.open("c://psense/sphotos/"+str(sid)+".jpg")  # Open the image
                img = img.resize((200,250))  # Resize the image
                x=ImageTk.PhotoImage(img)
        
                self.mrkstaff_img.configure(image=x)        
                self.mrkstaff_img.update()
                
                self.mrkstaff_img_label.configure(text='HAPPY BIRTHDAY '+self.users[sid].short)
                self.mrkstaff_img_label.update()
             
                time.sleep(3)         

            si=Image.open(r"c:\psense\sjh.jpg")
            si=si.resize((450,250))
            #si=self.create_rounded_image(r"c:\psense\sjh.jpg",50);
            stfImage=ImageTk.PhotoImage(si)
            self.mrkstaff_img.config(image=stfImage)
            self.mrkstaff_img.update()
            #self.mrkstaff_img.image=stfImage
            self.mrkstaff_img_label.configure(text="ST. JOSEPH'S HOSPITAL")
            self.mrkstaff_img_label.update()
       
            time.sleep(3)         

            
    def update_attendance(self):
        while True:
            #checking the attendance imports
            share_folder=pathlib.Path(self.settings['share']).joinpath(self.settings['machine_id'])
            count_imports = sum(1 for file in share_folder.iterdir() if file.is_file())
            if count_imports>0:
                print(f"counted the Imports - {count_imports}" )
                self.clearSharingFolderwithUpdate()
                self.display_staffs(self.check_frame)

            #countIn,countOut=self.network.get_countedPunches(self.today)
            countIn=len(self.checkedIN)
            countOut=len(self.checkedOUT)
            x, y, r = 50, 50, 48  # Center (x, y) and radius (r)
            self.canvaIN.create_oval(x-r, y-r, x+r, y+r, fill="#088395", outline="black", width=3)
            self.canvaIN.create_text(50, 50, text=str(countIn), font=("Arial", 30, "bold"), fill="white")
            self.canvaOUT.create_oval(x-r, y-r, x+r, y+r, fill="#e52020", outline="black", width=3)
            self.canvaOUT.create_text(50, 50, text=str(countOut), font=("Arial", 30, "bold"), fill="white")
            self.canvaOUT.update()



            time.sleep(2)


    def process_function_calls(self):
        #Worker function to process queued function calls
        while True:
            func, args = self.func_call_queue.get()  # Get function and arguments
            func(*args)  # Execute function
            self.func_call_queue.task_done()  # Mark task as done
        
    
    def show_popup(self,uid,xname,status,xtim,cutoff=""):
        xseconds,xgreetings=dayStaff.greetings(xtim)
        #threading.Thread(target=self.text_to_speech, args=(xgreetings+", "+xname+" "+status,), daemon=True).start()

        
        # Update content
        self.popup_line1.config(text=f"{xgreetings}, {xname}")
        self.popup_line2.config(text=status)
        self.popup_line1.update()
        self.popup_line2.update()
        
        # Show popup
        self.popup.deiconify()
        self.popup.lift()  # Bring to front
        self.popup.after(2000, self.popup.withdraw)
        
        speech_text=status
        
        if cutoff=="IN":
                speech_text=f"{xgreetings}, {xname} {status}"
        elif cutoff=="OUT":
                speech_text=f"Thank you, {xname} {status}"

        if speech_text:
                threading.Thread(target=self.text_to_speech, args=(speech_text,), daemon=True).start()
        

        
        
        
    
    def create_rounded_image(self, image_path, corner_radius):
        # Open image
        img = Image.open(image_path).convert("RGBA")
        width, height = img.size

        # Create a mask
        mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, 0, width, height), radius=corner_radius, fill=255)

        # Apply mask to image
        img.putalpha(mask)

        return img

    
    def display_staffs(self, xparent):
        """ Creates sub-frames for N staffs and populates them dynamically """
        for widget in xparent.winfo_children():
            widget.destroy()
        row, col = 0, 0
        counter = 0
        #records=self.network.get_last_records(self.today)
        last_10=list(sorted(self.attendance.items(),reverse=True))[:11]
        #print(records)
         
        for dkey,dval in last_10:
            uid,umod,ulate=map(str, dval.split("-"))
            user=self.users[int(uid)]
            user_frame = listview(xparent, user, self.seconds_to_time(dkey),umod,ulate,counter)
            user_frame.grid(row=row, column=col, padx=5, pady=5, sticky='w')
            user_frame.config(bg='#fffbf5')
            row += 1
            counter += 1

    def restart_program(self):
        print("Closing the program day end...")
        # Re-execute the current script
        exe_path =  pathlib.Path(self.settings['desktop_path']).joinpath("starter.exe")
        # Start a new process
        subprocess.Popen([exe_path],creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP, close_fds=True)
        #time.sleep(0.5)
        sys.exit()
    
    def clearSharingFolder(self):
        share_folder=pathlib.Path(self.settings['share']).joinpath(self.settings['machine_id'])
        for file in share_folder.glob("*"):
            if (file.is_file):
                file.unlink()

    def clearSharingFolderwithUpdate(self):
        share_folder=pathlib.Path(self.settings['share']).joinpath(self.settings['machine_id'])
        for file in share_folder.glob("*"):
            if (file.is_file):
                fname=pathlib.Path(file).stem
                toks=fname.split('_')
                ruid=toks[0]
                rmode=toks[1]
                rtim=datetime.now().strftime("%H:%M:%S")
                rlate=''
                rnight='N'
                if (len(toks)>2):
                    rtim=toks[2].replace('$',':') if toks[2] else ''
                    rlate=toks[3].replace('$',':') if toks[3] else ''
                    if (len(toks)>3):
                        rnight=toks[4]

                if (rmode.strip() == 'IN'):
                        self.absentees.discard(int(ruid))
                        self.checkedIN.add(int(ruid))
                        self.attendance[self.time_to_seconds(rtim)]=f"{ruid}-{rmode}-{rlate}"
                        #self.sendGMail(ruid,rtim,rmode)
                        self.func_call_queue.put((self.sendGMail,(int(ruid),rtim,rmode)))

                if (rmode.strip() == 'OUT'):
                        self.checkedIN.discard(int(ruid))
                        if (rnight=='N'):
                            self.checkedOUT.add(int(ruid))  
                        else:
                            self.nightDUTY.discard(int(ruid))
                            self.absentees.add(int(ruid))
                        self.attendance[self.time_to_seconds(rtim)]=f"{ruid}-{rmode}-{rlate}"
                        #self.sendGMail(int(ruid),rtim,rmode)
                        self.func_call_queue.put((self.sendGMail,(int(ruid),rtim,rmode)))

                file.unlink()

    def write_heartbeat(self):
        pathlib.Path("c:/psense/heartbeat.txt").write_text(str(time.time()))
        #print(str(time.time()))
           
        
    def update_time(self):
        xtime=QTime.currentTime().toString("hh:mm:ss AP")
        self.mrkstaff_name.configure(text=xtime)
        if (time.strftime("%H:%M")=="00:02" or time.strftime("%H:%M")=="05:02" or  time.strftime("%H:%M")=="11:20" or  time.strftime("%H:%M")=="17:02"  ):
            #self.canvasD.delete('all')
            #self.canvasD.config(bg="#f3f7ec")
            #self.canvasD.create_text(202, 43, text=QDate.currentDate().toString("dd MMM, yyyy").upper(), font=("Arial", 40,'bold'), fill="gray")
            self.restart_program()
            
        self.canvasD.create_text(200, 40, text=QDate.currentDate().toString("dd MMM, yyyy").upper(), font=("Arial", 40,'bold'), fill="#ff7f3e")
        self.timeColor = "#e52020" if self.timeColor == "#213555" else "#213555" 
        self.footerLabel = "ST. JOSEPH'S HOSPITAL, GOMTI NAGAR, LUCKNOW, UTTAR PRADESH" if self.footerLabel == ". . . .  W E L C O M E S  Y O U . . . ." else ". . . .  W E L C O M E S  Y O U . . . ." 
        self.mrkstaff_name.configure(fg=self.timeColor)
        self.news_label.configure(text=self.footerLabel)
        #self.write_heartbeat()
        self.after(1000, self.update_time)        

    def shareAttendance(self,userid,mode,xtim,late='',night='N'):
        #print('sharing...'+userid+' - '+xtim+' - '+mode)
        xtime=xtim.replace(':','$')
        late=late.replace(':', '$') if late else ''
        filename=f"{userid}_{mode}_{xtime}_{late}_{night}.txt"
        share_path=pathlib.Path(self.settings['share_terminal1']).joinpath(filename)
        share_path.parent.mkdir(parents=True,exist_ok=True)
        share_path.touch(exist_ok=True)

        share_path=pathlib.Path(self.settings['share_terminal2']).joinpath(filename)
        share_path.parent.mkdir(parents=True,exist_ok=True)
        share_path.touch(exist_ok=True)
        print('Sharing Attendance to Terminal-1 & Terminal-2 ')
        self.func_call_queue.put((self.sendGMail,(int(userid),xtime,mode)))

    def pre_process_IN(self,uid,xtim):
             status="Your Arrival has been Marked @ "+xtim
             self.show_popup(uid,self.users[uid].short,status,xtim,"IN")             
             #self.network.insert_record(uid,self.today,'IN',xtim)
             self.users[uid].mark_checkedIN(xtim,self.staff)
             self.absentees.discard(uid)
             self.checkedIN.add(uid)
             self.attendance[self.time_to_seconds(xtim)]=f"{uid}-IN-"
             self.display_staffs(self.check_frame)
             self.shareAttendance(uid,'IN',xtim,'','N')
              

    def pre_process_IN_Late(self,uid,xtim,late):
            bits=late.split(":")
            status="Your Arrival has been Marked as Late with "+bits[0]+" hours, "+bits[1]+" minutes, and "+bits[2]+" seconds"
            self.show_popup(uid,self.users[uid].short,status,xtim)
            #self.network.insert_record(uid,self.today,'IN',xtim,late)
            

            self.users[uid].mark_checkedIN_Late(xtim,late,self.staff)
            self.absentees.discard(uid)
            self.checkedIN.add(uid)
            self.attendance[self.time_to_seconds(xtim)]=f"{uid}-IN-{late}"
            self.display_staffs(self.check_frame)
            self.shareAttendance(uid,'IN',xtim,late,'N')
 
            
    def pre_process_NIGHTDUTY_OUT(self,uid,xtim):
            status=" Your Departure has been Marked @ "+xtim+" Thank you."
            self.show_popup(uid,self.users[uid].short,status,xtim,"OUT")

            self.users[uid].mark_yesterday_checkedOUT(self.yesterday,xtim,self.staff)
            self.staff.dropNIGHTDutyAttendance(uid,self.yesterday)
            self.checkedIN.discard(uid)
            self.nightDUTY.discard(uid)
            self.absentees.add(uid)
            self.users[uid].update_timingPlanX(self.plans[uid])
            self.attendance[self.time_to_seconds(xtim)]=f"{uid}-OUT-"
            self.display_staffs(self.check_frame)
            self.shareAttendance(uid,'OUT',xtim,'','Y')


    def pre_process_OUT(self,uid,xtim):
            status=" Your Departure has been Marked @ "+xtim+" Thank you."
            self.show_popup(uid,self.users[uid].short,status,xtim,"OUT")
            #self.network.insert_record(uid,self.today,'OUT',xtim)
            self.users[uid].mark_checkedOUT(xtim,self.staff)
            self.checkedIN.discard(uid)
            self.checkedOUT.add(uid)

            self.attendance[self.time_to_seconds(xtim)]=f"{uid}-OUT-"
            self.display_staffs(self.check_frame)
            self.shareAttendance(uid,'OUT',xtim,'','N')
            #self.func_call_queue.put((mail,(self.settings['php_file'],self.users[uid].email,self.users[uid].sfname,uid,self.today,status,xtim,'OUT','')))

            #mail(self.settings['php_file'],self.users[uid].email,self.users[uid].sfname,uid,self.today,status,xtim,'OUT','')                
            #self.func_call_queue.put((mail,(self.users[uid].short,status,xtim,"OUT")))
            


    def anyone_authenticated(self):
        while True:
            if not self.controller.identified_q.empty():
                userid=self.controller.identified_q.get()
                

                if (self.identified_justnow!=userid):
                    self.identified_justnow=userid
                    int_userid=int(userid)
                    
                    tim=datetime.now()
                    #ctim=str(tim.hour)+':'+str(tim.minute)+':'+str(tim.second)
                    ctim=tim.strftime("%H:%M:%S")
                    print(f"verifying the status of {int_userid}")
                    
                    if int_userid in self.users:
                        if int_userid in self.nightDUTY:
                            if (dayStaff.toSeconds(ctim)<=dayStaff.toSeconds(self.users[int_userid].dep)):
                                # Message Sorry! your departure time is not now
                                t1_obj = datetime.strptime(self.users[int_userid].dep, "%H:%M:%S")
                                t2_obj = datetime.strptime(ctim, "%H:%M:%S")
                                diff=t1_obj - t2_obj
                                # Message to be shown
                                status=f" Sorry "+self.users[int_userid].short+f"! Your Departure is after {diff} !"
                                threading.Thread(target=self.show_popup,args=(int_userid,self.users[int_userid].short,status,ctim), daemon=True).start()
                                #self.func_call_queue.put((self.show_popup,(int_userid,self.users[int_userid].short,status,ctim)))
                            else:
                                # mark OUT attendance
                                threading.Thread(target=self.pre_process_NIGHTDUTY_OUT,args=(int_userid,ctim),daemon=True).start()

                        elif int_userid in self.absentees:                            
                            if len(self.users[int_userid].arr)==0:
                                #mark IN attendance, Set Time for departure
                                
                                threading.Thread(target=self.pre_process_IN,args=(int_userid,ctim),daemon=True).start()
                                '''
                                self.users[int_userid].mark_checkedIN(ctim,self.staff)
                                self.absentees.discard(int_userid)
                                self.checkedIN.add(int_userid)
                                '''
                                time_obj = datetime.strptime(ctim, "%H:%M:%S")
                                dep_tim = time_obj + timedelta(minutes=60)
                                self.users[int_userid].dep=dep_tim.strftime("%H:%M:%S")
                                pass

                            else:
                                cur_seconds=dayStaff.toSeconds(ctim)
                                sch_seconds=dayStaff.toSeconds(self.users[int_userid].arr)
                                if (cur_seconds<=sch_seconds and ((sch_seconds-cur_seconds)<=7200) ):
                                        #mark IN attendance
                                            threading.Thread(target=self.pre_process_IN,args=(int_userid,ctim),daemon=True).start()
                                            '''
                                            self.users[int_userid].mark_checkedIN(ctim,self.staff)
                                            self.absentees.discard(int_userid)
                                            self.checkedIN.add(int_userid)
                                            '''
                                            pass
                                elif (cur_seconds<=sch_seconds and ((sch_seconds-cur_seconds)>7200) ):
                                        #mark IN attendance within 2 hours time
                                        status=f" Sorry "+self.users[int_userid].short+f"! Your Attendance Time Starts 2 hours before  {self.users[int_userid].arr} !"
                                        threading.Thread(target=self.show_popup,args=(int_userid,self.users[int_userid].short,status,ctim), daemon=True).start()
                                        pass
                                else:
                                        time_obj = datetime.strptime(self.users[int_userid].arr, "%H:%M:%S")
                                        lmin=self.users[int_userid].late
                                        late_tim = time_obj + timedelta(minutes=lmin)
                                        grace_late_tim=time_obj + timedelta(hours=1)
                                        if (dayStaff.toSeconds(ctim)<=dayStaff.toSeconds(late_tim.strftime("%H:%M:%S"))):
                                            #mark IN Late Attendance
                                            #late = datetime.strptime(ctim, "%H:%M:%S") - time_obj 
                                            #threading.Thread(target=self.pre_process_IN_Late,args=(int_userid,ctim,late),daemon=True).start()
                                            threading.Thread(target=self.pre_process_IN,args=(int_userid,ctim),daemon=True).start()
                                            pass
                                        #elif (dayStaff.toSeconds(ctim)<=dayStaff.toSeconds(grace_late_tim.strftime("%H:%M:%S"))):
                                            #mark Late IN Attendance
                                            #late = datetime.strptime(ctim, "%H:%M:%S") - time_obj 
                                            #threading.Thread(target=self.pre_process_IN_Late,args=(int_userid,ctim,late),daemon=True).start()
                                            #pass
                                        else:
                                            #message Sorry! Please meet Superior Incharge
                                            status="Sorry "+self.users[int_userid].short+"! Your are Late, Please meet Administrator"
                                            #self.show_popup(self.users[int_userid].short,status,ctim)
                                            threading.Thread(target=self.show_popup,args=(int_userid,self.users[int_userid].short,status,ctim), daemon=True).start()
                                            #messagebox.showinfo('Attendance Notice', status)  
                                            #self.func_call_queue.put((self.show_popup,(int_userid,self.users[int_userid].short,status,ctim)))
                                            pass
                            
                        elif (int_userid in self.checkedIN):
                                if len(self.users[int_userid].dep)==0:
                                        if (self.users[int_userid].checkin.strip()==""):
                                             self.users[int_userid].checkin=datetime.now().strftime("%H:%M:%S")
                                        time_obj = datetime.strptime(self.users[int_userid].checkin, "%H:%M:%S")
                                        dep_tim = time_obj + timedelta(minutes=60)
                                        self.users[int_userid].dep=dep_tim.strftime("%H:%M:%S")
                                        
                                if (dayStaff.toSeconds(ctim)<=dayStaff.toSeconds(self.users[int_userid].dep)):
                                    # Message Sorry! your departure time is not now
                                    t1_obj = datetime.strptime(self.users[int_userid].dep, "%H:%M:%S")
                                    t2_obj = datetime.strptime(ctim, "%H:%M:%S")
                                    diff=t1_obj - t2_obj
                                    # Message to be shown
                                    status=f" Sorry "+self.users[int_userid].short+f"! Your Departure is after {diff} !"
                                    threading.Thread(target=self.show_popup,args=(int_userid,self.users[int_userid].short,status,ctim), daemon=True).start()
                                    #self.func_call_queue.put((self.show_popup,(int_userid,self.users[int_userid].short,status,ctim)))
                                    pass
              
                                else:
                                    # mark OUT attendance
                                    threading.Thread(target=self.pre_process_OUT,args=(int_userid,ctim),daemon=True).start()
                                 
                                    pass
                        elif (int_userid in self.checkedOUT):
                                #message check out is marked already
                                status="Sorry, "+self.users[int_userid].short+"! Your Departure Attendance has been marked already!"
                                #threading.Thread(target=self.auto_close_messagebox,args=(status,), daemon=True).start()
                                threading.Thread(target=self.show_popup,args=(int_userid,self.users[int_userid].short,status,ctim), daemon=True).start()
                                #self.func_call_queue.put((self.show_popup,(int_userid,self.users[int_userid].short,status,ctim)))
                                
                                pass
                        else:
                            pass
                    else:
                        pass
              

            time.sleep(0.1)    
        
            
   
    def check_autoscroll(self):
        scroll_position=self.list_canvas.yview()
        if scroll_position[1] >= 1.0 :
            self.list_canvas.yview_moveto(0)
        else :
            self.list_canvas.yview_scroll(1,"units")

        self.after(1000,self.check_autoscroll)


    def _on_mousewheel(self,event):
        self.list_canvas.yview_scroll(-1*(event.delta // 120), "units")    

    def getCurrentSeconds(self):
        xnow=datetime.now()
        return (xnow.hour*3600)+(xnow.minute*60)+(xnow.second)
    
    def time2seconds(self, xtime):
        return (xtime.hour*3600)+(xtime.minute*60)+(xtime.second)
    
    
    def text_to_speech(self,msg):
        if self.speaking==False:
            try:
                self.speaking=True                   
                self.speak_engine.say(msg)
                self.speak_engine.runAndWait()
            except Exception as e:
                print("Speaking Error")
            
            finally:
                self.speaking=False
       
     
    def update_app_icon(self):
        # Window Icon
        icon = Image.new("RGB", (50, 50))
        op = ImageDraw.Draw(icon)
        op.text((1, 1), "FA", font_size=30, fill="white")
        self.icon = ImageTk.PhotoImage(icon)
        self.wm_iconphoto(False, self.icon)

    def key_event(self, event):
        cmd_exec = {'a': self.authenticate,
                    'q': self.exit_app}
        cmd_exec.get(event.char, lambda: None)()

    def resize(self, event):
        if event.widget == self.canvas:
            self.canvas.configure(width=event.width, height=event.height)
            self.reset_canvas = True
            if self.resize_handle is not None:
                self.after_cancel(self.resize_handle)
            if self.resize_handle is None:
                self.resize_handle = self.after(100, self.canvas.update_idletasks)
         

    def reset_later(self):
        if self.reset_handle is not None:
            self.after_cancel(self.reset_handle)
        self.reset_handle = self.after(3 * 1000, self.controller_reset)

    def controller_reset(self):
        self.controller.reset()
        self.reset_canvas = True

    def authenticate(self):
        self.controller.reset()
        self.controller.auth_loop()
        self.reset_later()
        '''
        if self.authenticate_handle is not None:
            self.after_cancel(self.authenticate_handle)
        if self.controller.running:
            self.authenticate_handle = self.after(100, self.authenticate)
        '''


    def clear_snapshot(self):
        self.canvas.itemconfig(self.canvas_snapshot_image_id, image=None)
        self.canvas.itemconfig(self.canvas_snapshot_image_id, state='hidden')
        self.snapshot_handle = None

    def update_video(self):
        self.update_idletasks()
        if not self.controller.image_q.empty() and self.controller.running:
            array2d = None
            while not self.controller.image_q.empty():
                array2d = self.controller.image_q.get()
            try:
                self.image = Image.fromarray(array2d, mode="RGB")
            except PIL.UnidentifiedImageError:
                print("Preview Error: UnidentifiedImageError")

        self.canvas.update_idletasks()
        canvas_h = self.canvas.winfo_reqheight()
        canvas_w = self.canvas.winfo_reqwidth()

        if self.image is not None:
            image = self.image.copy()
            # Render faces
            for f in self.controller.detected_faces:
                self.render_face_rect(f, image)
                
                

            scaled_image = ImageOps.contain(image, size=(canvas_w, canvas_h)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            self.scaled_image = ImageTk.PhotoImage(image=scaled_image)

            if self.reset_canvas:
                self.canvas.delete("all")
                self.canvas_image_id = self.canvas.create_image(int(self.scaled_image.width() / 2),
                                                                int(self.scaled_image.height() / 2),
                                                                anchor=tk.CENTER, image=None)
                self.canvas_text_bg_id = self.canvas.create_rectangle(0, canvas_h - 50, canvas_w, canvas_h,
                                                                      fill='black', stipple='gray50')
                self.canvas_text_id = self.canvas.create_text(canvas_w / 2, canvas_h - 30, text='',
                                                              font='Helvetica 18 bold')
                self.canvas_snapshot_image_id = self.canvas.create_image(0, 0, anchor=tk.NW, image=None)
                self.canvas.itemconfig(self.canvas_snapshot_image_id, state='hidden')
                self.reset_canvas = False


            self.canvas.itemconfig(self.canvas_image_id, image=self.scaled_image)
            self.canvas.moveto(self.canvas_image_id, int((canvas_w - self.scaled_image.width()) / 2),
                               int((canvas_h - self.scaled_image.height()) / 2))

            # Render message
            msg = self.controller.status_msg.replace('Status.', ' ')
            if msg != '':
                color = self.color_from_msg(self.controller.status_msg)
                self.canvas.itemconfig(self.canvas_text_bg_id, state='normal')
                self.canvas.itemconfig(self.canvas_text_id, state='normal', text=msg, fill=color)
            else:
                self.canvas.itemconfig(self.canvas_text_bg_id, state='hidden')
                self.canvas.itemconfig(self.canvas_text_id, state='hidden')

            # Render snapshot
            new_snapshot = None
            while not self.controller.snapshot_q.empty():
                new_snapshot = self.controller.snapshot_q.get()

            if new_snapshot is not None:
                scaled_image = ImageOps.contain(new_snapshot, size=(int(canvas_w / 4), int(canvas_h / 4))).transpose(
                    Image.Transpose.FLIP_LEFT_RIGHT)

                self.snapshot_image = ImageTk.PhotoImage(image=scaled_image)

                if self.snapshot_handle is not None:
                    self.after_cancel(self.snapshot_handle)
                self.snapshot_handle = self.after(5000, self.clear_snapshot)
                self.canvas.itemconfig(self.canvas_snapshot_image_id, image=self.snapshot_image)
                self.canvas.itemconfig(self.canvas_snapshot_image_id, state='normal')

        elif self.image is None and self.controller.dump_mode:
            self.canvas.delete("all")
            self.canvas.create_text(canvas_w / 2, canvas_h / 2,
                                    text='Dump Mode', fill='white', font='Helvetica 20 bold')
            self.canvas.create_text(canvas_w / 2, (canvas_h / 2) + 30,
                                    text='Auth or Enroll to proceed', fill='white', font='Helvetica 14')

        self.update_idletasks()

        if self.video_update_handle is not None:
            self.after_cancel(self.video_update_handle)
        if self.controller.running:
            self.video_update_handle = self.after(15, self.update_video)


    @staticmethod
    def render_face_rect(face, image):
        img1 = ImageDraw.Draw(image)
        f = face['face']

        success = face.get('success')
        if success is None:
            color = 'yellow'
        else:
            color = 'green' if success else 'blue'

        shape = [(f.x, f.y), (f.x + f.w, f.y + f.h)]
        img1.rectangle(shape, width=8, outline=color)
        

    @staticmethod
    def color_from_msg(msg):
        if 'Success' in msg:
            return 'lime green'  # 0x3c, 0xff, 0x3c
        if 'Forbidden' in msg or 'Fail' in msg or 'NoFace' in msg:
            return 'RoyalBlue1'  # 0x3c, 0x3c, 255
        return 'gray80'  # 0xcc, 0xcc, 0xcc

    def exit_app(self):
        self.controller.exit_thread()
        self.quit()

    def populate_staffs(self,parent, stafs):
        """ Creates sub-frames for N staffs and populates them dynamically """
        row, col = 0, 0
        counter = 0
        for i, user in stafs.items():
            if len(user.checkin)<1:
                user_frame = staffFrame(parent, user, counter)
                user_frame.grid(row=row, column=col, padx=5, pady=5, sticky='w')
                row += 1
                counter += 1

    def sendGMail(self,st_id,st_logtime,st_mode):
          
          user=self.users[st_id]
          if not user.email:
               return
          st_name=user.sfname.upper()
          color_code="096b68"
          if st_mode=='OUT':
               color_code="b8001f"
          st_status=f"Your <span style='color:#{color_code};'> Checked_{st_mode} </span> Attendance has been marked @ {st_logtime}"  
          # Email configuration
          #receiver_email= "vasantharaj1972@gmail.com"
          receiver_email= user.email.lower()
          sender_email = self.settings['sender_mail_id']
          password = self.settings['sender_mail_app_pwd']

          subject = "Staff Attendance Notification Mail from St. Joseph's Hospital, Gomti Nagar, Lucknow."

          # Create the email message
          msg = MIMEMultipart()
          msg["From"] = sender_email
          msg["To"] = receiver_email
          msg["Subject"] = subject

        

          html = """\
                  <html xmlns="http://www.w3.org/1999/xhtml">
                    <head>
                  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
                  <title>St. Joseph\'s Attendance System - Face Attendance</title>
                  <meta name="viewport" content="width=device-width">
                  <link rel="icon" href="https://www.hungryminds.online/xhospital/images/sps.png" type="image/x-icon">
                <style type="text/css">
                      @media only screen and (max-width: 550px), screen and (max-device-width: 550px) {
                          body[yahoo] .buttonwrapper { background-color: transparent !important; }
                          body[yahoo] .button { padding: 0 !important; }
                          body[yahoo] .button a { background-color: #9b59b6; padding: 15px 25px !important; }
                      }

                      @media only screen and (min-device-width: 601px) {
                          .content { width: 600px !important; }
                          .col387 { width: 387px !important; }
                      }
                  </style>
              </head>
              <body bgcolor="#34495E" style="margin: 0; padding: 0;" yahoo="fix">
                  <table align="center" border="0" cellpadding="0" cellspacing="0" style="border-collapse: collapse; width: 100%; max-width: 600px;" class="content">
                      <tr>
                          <td align="center" bgcolor="#0073AA" style="padding: 10px 10px 10px 10px; color: #ffffff; font-family: Arial, sans-serif; font-size: 36px; font-weight: bold;">
                              <img src="https://www.hungryminds.online/xhospital/images/sps.png" alt="SJH" width="70" height="90" style="display:block;">
                              St. Joseph\'s Attendance System
                          </td>
                      </tr>
                      
                      <tr>
                          <td bgcolor="#ffffff" style="padding: 30px 20px 10px 20px; color: #555555; font-family: Arial, sans-serif; font-size: 20px; line-height: 30px;">
                    """
          html=html+f"""
                     {st_name}
                      </td>
                      </tr>
                      <tr>
                          <td align="center" bgcolor="#ffffff" style="padding: 40px 20px 40px 20px; color: #555555; font-family: Arial, sans-serif; font-size: 20px; line-height: 30px; border-bottom: 1px solid #f6f6f6;">
                              <b>{st_status.replace('$',':')} on {datetime.now().strftime(" %A, %d %B, %Y")} </b>
                          </td>
                      </tr>
                      <tr>
                          <td align="center" bgcolor="#ffffff" style="padding: 40px 20px 20px 20px; color: #555555; font-family: Arial, sans-serif; font-size: 20px; line-height: 30px;">
                              ANNUAL LEAVE USED SUMMARY
                          </td>
                      </tr>
                      <tr>
                      <td align="center" bgcolor="#ffffff" style="padding: 15px 10px 15px 10px; color: #555555; font-family: Arial, sans-serif; font-size: 13px; line-height: 18px;">
                            <table align="center" border="1" cellpadding="0" cellspacing="0" style="border-collapse: collapse; width: 100%; " class="content">
                            <tr align="center"  ><td style="padding: 15px 10px 15px 10px; color:#c75d2c;  border:1px solid #9aa6b2;">Leave Type</td><td style="padding: 15px 10px 15px 10px; color:#c75d2c; border:1px solid #9aa6b2;"> {datetime.now().strftime("%Y")} - Overall</td><td style="padding: 15px 10px 15px 10px; color:#c75d2c; border:1px solid #9aa6b2;"> {datetime.now().strftime("%B, %Y")} </td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px; border:1px solid #9aa6b2;">Absents</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_ab if (user.yr_ab>0) else "-" }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_ab if (user.mn_ab>0) else "-"}</td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px;  border:1px solid #9aa6b2; ">Casual Leave</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_cl if (user.yr_cl>0) else "-" }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_cl if (user.mn_cl>0) else "-"}</td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px;  border:1px solid #9aa6b2;">Loss of Pay</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_lp if (user.yr_lp>0) else "-" }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_lp if (user.mn_lp>0) else "-"}</td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px;  border:1px solid #9aa6b2;">Earning Leave</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_el if (user.yr_el>0) else "-"  }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_el if (user.mn_el>0) else "-"}</td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px;  border:1px solid #9aa6b2;">Sick Leave</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_sl if (user.yr_sl>0) else "-" }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_sl if (user.mn_sl>0) else "-"}</td></tr>
                            <tr><td align="right" style="padding: 15px 10px 15px 10px;  border:1px solid #9aa6b2;">Maternity Leave</td><td align="center" style=" border:1px solid #9aa6b2;">{user.yr_ml if (user.yr_ml>0) else "-" }</td><td align="center" style=" border:1px solid #9aa6b2;">{user.mn_ml if (user.mn_ml>0) else "-" }</td></tr>
                            </table>                              
                          </td>
                      </tr>
                      
                      <tr>
                          <td align="center" bgcolor="#dddddd" style="padding: 15px 10px 15px 10px; color: #555555; font-family: Arial, sans-serif; font-size: 12px; line-height: 18px;">
                              <b>St. Joseph\'s Hospital</b><br> Gomti Nagar &bull; Lucknow, Uttar Pradesh 260010 INDIA
                          </td>
                      </tr>
                      <tr>
                          <td style="padding: 15px 10px 15px 10px;">
                              <table border="0" cellpadding="0" cellspacing="0" width="100%">
                                  <tr>
                                      <td width="60%" style="color: #fff; font-family: Arial, sans-serif; font-size: 12px;">
                                      Please do not reply for this mail. It is an autogenerated mail system.
                                      </td>
                                      <td align="right" width="40%" style="color: #fff; font-family: Arial, sans-serif; font-size: 12px;">
                                          2024 &copy; <a href="https://hungryminds.online/" style="color: #0073AA;">Hungry Minds.</a>
                                      </td>
                                  </tr>
                              </table>
                          </td>
                      </tr>
                      <tr>
                          <td bgcolor="#ffffff" style="padding: 10px 20px 20px 20px; color: #555555; font-family: Arial, sans-serif; font-size: 10px; line-height: 20px; text-align:justify;border-bottom: 1px solid #f6f6f6;">
                            Disclaimer<br/><br/>
                      We, the developer of Hungry Minds, Basti made this application to know staff members attendance genuine information from the records of St. Joseph\'s attendance system directly. Any reliance you place on such information is therefore strictly at your own risk.
                      Every effort is made to keep the site up and running smoothly. However, we take no responsibility for, and will not be liable for, 
                      any loss or damage including without limitation, indirect or consequential loss or damage whatsoever arising from loss of data or profits arising out of, or in connection with, the use of this application.
                          </td>
                      </tr>
                      
                  </table>
              </body>
                </html>
          """

          # Attach both parts to the message

          part1 = MIMEText(html, "html")
          msg.attach(part1)

          #msg.attach(MIMEText(body, "plain"))

          # Send the email
          try:
              #server = smtplib.SMTP("smtp.gmail.com", 587)
              #server.starttls()  # Secure the connection
              server = smtplib.SMTP_SSL("smtp.hostinger.com", 465)
              server.login(sender_email, password)
              server.sendmail(sender_email, receiver_email, msg.as_string())
              print(f"Attendance Notification Email has been  sent successfully to {st_name}, Email ID {user.email}!")
          except Exception as e:
              print(f"Error: {e}")
          finally:
              server.quit()


def remove_user(port,user_id):
    if user_id is not None:
        with rsid_py.FaceAuthenticator(port) as f:
            while (str(user_id) in f.query_user_ids()):
                            f.remove_user(user_id)
    


def resize_if_big(im_cv):
    """
    Max allowed buffer to enroll is 900kb, resize to smaller size if needed
    """
    MAX_IMG_SIZE = 900 * 1024
    height, width, channels = im_cv.shape
    img_size = width * height * channels

    if channels != 3:
        print("image must be bgr24")
        sys.exit(1)

    if img_size > MAX_IMG_SIZE:
        scale = math.sqrt(MAX_IMG_SIZE / img_size)
        im_cv = cv2.resize(im_cv, (0, 0), fx=scale, fy=scale)
        height, width, channels = im_cv.shape
        img_size_kb = int(width * height * channels/1024)
        print(f"Scaled down to {width}x{height} ({img_size_kb} KB) to fit max size")
    return im_cv

def enroll_with_image(port,user_id, filename):
    im_cv = cv2.imread(filename)
    im_cv = resize_if_big(im_cv)
    height, width, channels = im_cv.shape
    with rsid_py.FaceAuthenticator(port) as f:
        result = f.enroll_image(user_id, im_cv.flatten(), width, height)
        print(result)
        return result

def imageUrl_to_cvimage(image_url):
    response = requests.get(image_url)
    image_array = np.asarray(bytearray(response.content), dtype=np.uint8)
    # Decode to OpenCV format
    img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    return img

def enroll_with_URLImage(port,user_id, image_url):
    im_cv = imageUrl_to_cvimage(image_url)
    #im_cv = cv2.imread(filename)
    im_cv = resize_if_big(im_cv)
    height, width, channels = im_cv.shape
    with rsid_py.FaceAuthenticator(port) as f:
        result = f.enroll_image(user_id, im_cv.flatten(), width, height)
        print(result)
        return result




def main():
    arg_parser = argparse.ArgumentParser(prog='viewer', add_help=False)
    options = arg_parser.add_argument_group('Options')
    options.add_argument('-h', '--help', action='help', default=argparse.SUPPRESS,
                         help='Show this help message and exit.')
    options.add_argument('-p', '--port', help='Device port. Will detect first device '
                                              'port if not specified.', type=str)
    options.add_argument('-c', '--camera', help='Camera number. -1 for autodetect.', type=int, default=-1)

    group = arg_parser.add_mutually_exclusive_group(required=False)
    group.add_argument('-d', '--dump', help='Dump mode.', action='store_true')
    group.add_argument('-r', '--crop', help='Cropped Face mode.', action='store_true')

    args = arg_parser.parse_args()
    port = None
    camera_index = args.camera

    if args.port is None:
        devices = rsid_py.discover_devices()
        if len(devices) == 0:
            print('Error: No rsid devices were found and no port was specified.')
            exit(1)
        port = devices[0]
    else:
        port = args.port

    print(f'Using self.port: {port}')
    print(f'Using CAMERA_INDEX: {camera_index}')
    
    
    if args.dump:
        print("-" * 60)
        print('NOTE: Running in DUMP mode.')
        print('      While in dump mode, you need to use a separate rsid-client to initiate authentication for the'
              '      RAW image to appear on this viewer.')
        print("-" * 60)
     
    config = None
    with rsid_py.FaceAuthenticator(str(port)) as f:
        try:
            config = copy.copy(f.query_device_config())
            if args.dump:
                print('args.dump')
                config.dump_mode = rsid_py.DumpMode.FullFrame
                f.set_device_config(config)
            elif args.crop:
                print('args.crop')
                config.dump_mode = rsid_py.DumpMode.CroppedFace
                f.set_device_config(config)
            else:
                print('None')
                config.dump_mode = rsid_py.DumpMode.Disable
                f.set_device_config(config)
        except Exception as e:
            print("Exception")
            print("-" * 60)
            traceback.print_exc(file=sys.stdout)
            print("-" * 60)
            os._exit(1)
        finally:
            f.disconnect()

    def signal_handler(sig, frame):
        gui.exit_app()

    signal.signal(signal.SIGINT, signal_handler)

    db_settings=basics()
    db_database=staff(db_settings)
    '''
    pending=db_database.getPendingEnrollment(db_settings['mcode'])
    if pending:
        print('Updating pending staffs Re-Enrollment....')
        xtoday=datetime.now().strftime("%Y-%m-%d")
        for prow in pending:
                print(f"Removing Staff {prow['SID']} earlier faceprints....")
                remove_user(port,prow['SID'])
                print(f"Enrolling Staff {prow['SID']} new faceprints from Image....")
                res=enroll_with_URLImage(port,prow['SID'],prow['FPATH'])
                if str(res).split('.')[1].upper()=='SUCCESS':
                        db_database.updateEnrollStatus(prow['ID'], xtoday)
                        print(f"The Staff {prow['SID']} enrollment is successful!")
    '''


    controller = Controller(port=port, camera_index=camera_index, dump_mode=config.dump_mode)
    controller.daemon = True
    
    gui = GUI(controller,db_database)
    #app=QApplication([])
    #gui=MyWindow(controller)
    
    gui.mainloop()


if __name__ == '__main__':
    if sys.platform.startswith('win'):
        app_id = 'HungryMinds.Enroll.1.0'
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except:
            ctypes.windll.user32.SetProcessDPIAware()

    main()
