#!/usr/bin/env python3

import argparse
import copy
import ctypes
import io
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
from staffFrame import staffFrame
from todaynews import fetch_google_news
from newsFrame import newsFrame

CASCASE_CLASSIFIER = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")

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

    def reset(self):
        self.status_msg = ''
        self.detected_faces = []

    def on_result(self, result, user_id=None):
        success = result == rsid_py.AuthenticateStatus.Success
        if success and user_id:
            self.identified_q.put(user_id)
           
        self.status_msg = f'Success "{user_id}"' if success else str(result)
                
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
        with rsid_py.FaceAuthenticator(self.port) as f:
            #self.status_msg = "Authenticating.."
            f.authenticate_loop(on_hint=self.on_hint, on_result=self.on_result, on_faces=self.on_faces)
   
   
    def auth_example(self):
        with rsid_py.FaceAuthenticator(self.port) as f:
            self.status_msg = "Authenticating.."
            f.authenticate(on_hint=self.on_hint, on_result=self.on_result, on_faces=self.on_faces)
        

    def enroll_example(self, user_id=f'user_{int(time.time() / 1000)}'):
        with rsid_py.FaceAuthenticator(self.port) as f:
            self.status_msg = "Enroll.."
            f.enroll(on_hint=self.on_hint, on_progress=self.on_progress,
                     on_result=self.on_result, on_faces=self.on_faces, user_id=user_id)

    #converting text to speech
    def text_to_voice(self,msg):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say(msg)
        engine.runAndWait()   
       
 
    def query_users(self):
        with rsid_py.FaceAuthenticator(self.port) as f:
            return f.query_user_ids()

     
                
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
                self.auth_example()
             
                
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
        time.sleep(0.5)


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
        
        if not self.inst:
            print("-" * 60)
            print('The Active Session Attendance Year is not found.')
            print("-" * 60)
            os._exit(1)
        
        self.ayear=self.inst['AYEAR']
        self.title(self.inst['NAME']+" "+self.ayear)
        
        max_w = int(720 / 1.5)
        max_h = int(1280 / 1.5) - 40
        
        #self.attributes('-fullscreen',True)
        self.geometry(f"{max_w}x{max_h}")
        self.minsize(int(max_w / 1.5), int(max_h / 2.5))
        #self.maxsize(max_w, max_h)
        self.today=datetime.now().strftime("%Y-%m-%d")
        #print("Today date is ",self.today)

        stfrecords=self.staff.readStaffs()
        self.users={}
        #creation of user objects for every staff picked from database
        for row in stfrecords:
            self.users[row["ID"]] = dayStaff(self.today,self.ayear,SimpleNamespace(**row))
        

        print('Total No. of Staffs ',len(self.users))
        #get staff day attendance Timing from database
        plans=self.staff.getStaffTiming(self.today,self.ayear)

        for plan in plans:
                if plan['SID'] in self.users:
                    self.users[plan['SID']].update_timingPlan(plan['XPLAN'])

        #get Staff morning attendance who all had marked
        chkins=self.staff.getStaffTiming(self.today,self.ayear)

        for checkin in chkins:
                if checkin['SID'] in self.users:
                    self.users[checkin['SID']].update_checkedIN(checkin['CHECKIN'])
        
        #get Staff morning attendance who all had marked
        chkouts=self.staff.getStaffTiming(self.today,self.ayear)

        for checkout in chkouts:
                if checkout['SID'] in self.users:
                    self.users[checkout['SID']].update_checkedOUT(checkout['CHECKOUT'])
        

        #reading staff records

        #reading the arrival & departure schedules
        #print(staff_records)
        #sys.exit(1)
        #print(staff_records[0].keys())
        self.att_staffs = {}
        
        # Window bindings
        self.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.bind('<Escape>', lambda e: self.exit_app())
        self.bind("<Configure>", self.resize)

        self.grid_columnconfigure(0, weight=1)
        #self.grid_rowconfigure(0, weight=1)
        #self.grid_rowconfigure(1, weight=8)
        #self.grid_rowconfigure(2, weight=1)
        
        self.window_width = self.winfo_screenwidth()
        self.window_height = self.winfo_screenheight()
        
        header_height = int(0.2 * self.window_height)  # 20%
        content_height = int(0.6 * self.window_height)  # 60%
        footer_height = int(0.2 * self.window_height)
        
        #header frame
        self.header_frame = tk.Frame(self, background='black', height=header_height)
        self.header_frame.grid(row=0, column=0, padx=(0, 0), pady=(15, 15), sticky="nsew")
        self.header_frame.grid_columnconfigure(0, weight=1)
        self.header_frame.grid_columnconfigure(1, weight=3)
        self.header_frame.grid_columnconfigure(2, weight=1)
        self.header_frame.grid_rowconfigure(0, weight=1)
        
        self.day_label = tk.Label(self.header_frame, text=QDate.currentDate().toString("dd MMM, yyyy"), background='black', font=('Helvetica', 30,'bold'))
        self.day_label.grid(row=1, column=0, padx=(0, 0), pady=(0, 0), ipady=10 )
        self.day_label.config(fg="#ff9d23")

        self.institution = tk.Label(self.header_frame, text="FACE ATTENDANCE SYSTEM",   font=('Helvetica', 30, 'bold'), fg='#234567')
        self.institution.grid(row=1, column=1, padx=(0, 0), pady=(0, 0), ipady=10, sticky="nsew")
        self.institution.config(fg="#ffcfcf")

      
        self.time_label = tk.Label(self.header_frame, text=QTime.currentTime().toString("hh:mm:ss AP"),  background='black', font=('Helvetica', 30,'bold'))
        self.time_label.grid(row=1, column=2, padx=(0, 0), pady=(0, 0), ipady=10 )
        self.time_label.config(fg="#ff9d23")

        self.update_time()      
        
        
        # content frame
        self.video_frame = tk.Frame(self, bg="black", height=content_height)
        self.video_frame.grid(row=1, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew")
        self.video_frame.grid_rowconfigure((0, 1), weight=1)
        self.video_frame.grid_columnconfigure((0, 1), weight=1)

        #content-frame : checkIN frame
        
        self.check_in_container = tk.Frame(self.video_frame)
        self.check_in_container.grid(row=0, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew", columnspan=1 )
        self.check_in_container.grid_rowconfigure(0, weight=1)
        self.check_in_container.grid_rowconfigure(1, weight=9)
        self.check_in_container.grid_columnconfigure(0, weight=1)
        
        self.checkin_header_text = tk.Label(self.check_in_container, text="Staff Timing details", background='black', fg="white", font=('Helvetica', 20, 'bold'))
        self.checkin_header_text.grid(row=0, column=0, padx=(0, 0), pady=(10, 10) )
        
        self.checkIN_canvas=tk.Canvas(self.check_in_container, bg="white")
        self.checkIN_canvas.grid(row=1, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew", columnspan=1, rowspan=1 )
        self.checkIN_canvas.grid_rowconfigure(1, weight=1)
        self.checkIN_canvas.grid_columnconfigure(2, weight=1)
        
        self.checkIN_scrollbar=tk.Scrollbar(self.video_frame,orient="vertical", command=self.checkIN_canvas.yview)

        self.checkIN_frame = tk.Frame(self.checkIN_canvas)
        self.checkIN_frame.grid(row=1, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew")
        self.checkIN_frame.bind("<Configure>", lambda e: self.checkIN_canvas.configure(scrollregion=self.checkIN_canvas.bbox("all")))

        self.checkIN_canvas.create_window((0,0), window=self.checkIN_frame,  anchor="nw")
        self.checkIN_canvas.configure(yscrollcommand=self.checkIN_scrollbar.set)

        #self.checkIN_scrollbar.grid(row=0,column=0,sticky="nse")


        #self.checkIN_frame.grid(row=0, column=0, padx=(0, 0), pady=(0, 0), sticky="nsew" )
        #self.checkIN_frame.config(bg="black")

        self.checkIN_canvas.bind("<Enter>",  lambda event : self.checkIN_canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.checkIN_canvas.bind("<Leave>", lambda event : self.checkIN_canvas.unbind_all("<MouseWheel>"))

        #self.head=tb.Label(self.checkIN_frame, text="Check-IN frame",  font=('Helvetica',24,'bold'), style="danger", foreground="#155E95" )
        #self.head.grid(row=1,column=0, pady=15)
        self.populate_staffs(self.checkIN_frame,self.users)
        
        self.checkIN_autoscroll()
    


        #content-frame:Camera frame
        self.camera_frame = tk.Frame(self.video_frame)
        self.camera_frame.grid(row=0, column=1, padx=(0, 0), pady=(0, 0), sticky="ew" )
        self.camera_frame.config(bg="black")
        
        self.head2=tb.Label(self.camera_frame, text="Show Face Here",  font=('Helvetica',12,'bold'), style="danger", foreground="#ffffff" )
        self.head2.grid(row=0, column=0, padx=0, pady=5)
        self.head2.configure(background="black")
        

        self.canvas = tb.Canvas(self.camera_frame, bg='black')
        self.canvas.grid(row=1, column=0, padx=0, pady=0, sticky="nsew" )
        self.canvas.configure(width=max_w, height=max_h)


        #content-frame:checkOUT frame        
        self.checkOUT_frame = tk.Frame(self.video_frame)
        self.checkOUT_frame.grid(row=0, column=2, padx=(0, 0), pady=(0, 0), sticky="nsew" )
        self.checkOUT_frame.config(bg="black")
        self.head1=tb.Label(self.checkOUT_frame, text="Checked-OUT Staff Information",  font=('Helvetica',12,'bold'),  foreground="#ffffff"  )
        self.head1.pack(pady=15)
        self.head1.config(background="#000000")
       
         
        self.news=self.get_google_news()
        
        #footer frame    
        self.footer_frame = tk.Frame(self, background='black', height=footer_height)
        self.footer_frame.grid(row=2, column=0, padx=(0, 0), pady=(0, 0), sticky="w", columnspan=1 )
        self.footer_frame.grid_rowconfigure(0, weight=1)
        self.footer_frame.grid_columnconfigure(0, weight=1)

        self.news_label= tk.Label(self.footer_frame, text=self.news, foreground="white", font=('Arial', 25,'bold'))
        self.news_label.pack(side="left",fill="both", pady=10)
        
        threading.Thread(target=self.scroll_news, daemon=True).start()
        
        


      
        # Canvas
        self.reset_canvas = True
        self.canvas_image_id = None
        self.canvas_text_id = None
        self.canvas_text_bg_id = None
        self.canvas_snapshot_image_id = None

       
        style = ttk.Style(self)
        if sys.platform.startswith('win'):
            style.theme_use('vista')
        else:
            style.theme_use('clam')

        self.bind("<Key>", self.key_event)
        self.after(50, self.update_video)
        self.after(200, self.update_app_icon)
        #self.after(100,self.anyone_authenticated)
        self.identified_before=''
        threading.Thread(target=self.anyone_authenticated, daemon=True).start()
        

    def anyone_authenticated(self):
        while True:
            if not self.controller.identified_q.empty():
                userid=self.controller.identified_q.get()
                if (self.identified_before!=userid):
                        self.identified_before=userid
                        sfname=self.users[int(userid)].sfname
                        self.controller.text_to_voice(f"Hi,{sfname} your attendance has been marked")
            time.sleep(0.1)    
        
            
    def scroll_news(self):
        while True:
            self.news = self.news[1:] + self.news[0]  # Rotate text
            self.news_label.config(text=self.news)  # Update label text
            time.sleep(0.1)
        #self.after(1000,self.scroll_news)

    def checkIN_autoscroll(self):
        scroll_position=self.checkIN_canvas.yview()
        if scroll_position[1] >= 1.0 :
            self.checkIN_canvas.yview_moveto(0)
        else :
            self.checkIN_canvas.yview_scroll(1,"units")

        self.after(1000,self.checkIN_autoscroll)




    def _on_mousewheel(self,event):
        self.checkIN_canvas.yview_scroll(-1*(event.delta // 120), "units")    

    def getCurrentSeconds(self):
        xnow=datetime.now()
        return (xnow.hour*3600)+(xnow.minute*60)+(xnow.second)
    
    def time2seconds(self, xtime):
        return (xtime.hour*3600)+(xtime.minute*60)+(xtime.second)
    
    def update_time(self):
        self.time_label.config(text=QTime.currentTime().toString("hh:mm:ss AP"))
        self.after(1000, self.update_time)

    
    def text_to_speech(self,msg):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say(msg)
        engine.runAndWait()   
       
     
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

    def get_google_news(self):
        news=fetch_google_news()
        col=""
        for nw in news:
            col += nw['title']+" | "
            
        return col        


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
    


    controller = Controller(port=port, camera_index=camera_index, dump_mode=config.dump_mode)
    controller.daemon = True
    controller.start()
    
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
