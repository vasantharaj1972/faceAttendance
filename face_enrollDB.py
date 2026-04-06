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
import traceback
import socket
from types import SimpleNamespace
import PIL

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

import pyttsx3
from settings import basics
from database import staff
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
    print("Sorry, No Internet connection. Please connect for running the program.")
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
        self.port = port
        self.deviceUsersList= []
        self.face_print = None
        self.first_scan = False
        self.second_scan = False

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
        self.enroll_success=False
        self.first_scan = False
        self.second_scan = False
        self.detected_faces = []
        



    def on_result(self, result, user_id=None):
        success = result == rsid_py.AuthenticateStatus.Success
        self.status_msg = f'Success "{user_id}"' if success else str(result)
        x=str(result)    
        y=x.split('.')[1].lower()
        if y=='success':
            self.first_scan = True
            #self.text_to_voice("Your face has been enrolled successfully!")            

        # find next face without a status
        for f in self.detected_faces:
            if 'success' not in f:
                f['success'] = success
                f['user_id'] = user_id
                break
      
    
    def on_fp_enroll_result(self, status, extracted_prints):
        print('on_fp_enroll_result', status, type(extracted_prints))
        if status ==  rsid_py.EnrollStatus.Success:
            db_item = rsid_py.Faceprints()
            db_item.version=extracted_prints.version
            db_item.features_type = extracted_prints.features_type
            db_item.flags = extracted_prints.flags
            db_item.adaptive_descriptor_nomask = extracted_prints.features
            #db_item.adaptive_descriptor_withmask = [0]*259
            db_item.enroll_descriptor = extracted_prints.features
            self.face_print=db_item
            self.second_scan = True

          

    def on_progress(self, p: rsid_py.FacePose):
        self.status_msg = f'on_progress {p}'

    def on_hint(self, hint: rsid_py.AuthenticateStatus | rsid_py.EnrollStatus | None):
        self.status_msg = f'{hint}'

    def on_faces(self, faces: list[rsid_py.FaceRect], timestamp: int):
        self.status_msg = f'detected {len(faces)} face(s)'
        self.detected_faces = [{'face': f} for f in faces]

    def auth_example(self):
        with rsid_py.FaceAuthenticator(self.port) as f:
            self.status_msg = "Authenticating.."
            f.authenticate(on_hint=self.on_hint, on_result=self.on_result, on_faces=self.on_faces)

    def enroll_example(self, user_id=f'user_{int(time.time() / 1000)}'):
        with rsid_py.FaceAuthenticator(self.port) as f:
            self.status_msg = "Enroll.."
            f.enroll(on_hint=self.on_hint, on_progress=self.on_progress,
                     on_result=self.on_result, on_faces=self.on_faces, user_id=user_id)
            f.extract_faceprints_for_enroll(on_progress=self.on_progress, on_result=self.on_fp_enroll_result)
            if (self.first_scan & self.second_scan):    
                            self.text_to_voice("Your face has been enrolled successfully!")            
                            self.first_scan = False
                            self.second_scan = False



    #converting text to speech
    def text_to_voice(self,msg):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say(msg)
        engine.runAndWait()   
       

    def remove_user(self,user_id):
        
        if user_id is not None:
            with rsid_py.FaceAuthenticator(self.port) as f:
                self.status_msg = "Remove.."
                while (str(user_id) in f.query_user_ids()):
                                f.remove_user(user_id)
                self.status_msg = 'Remove Success'
                self.text_to_voice("Your face has been removed successfully")


    def remove_all_users(self):
        with rsid_py.FaceAuthenticator(self.port) as f:
            self.status_msg = "Remove.."
            f.remove_all_users()
            self.status_msg = 'Remove Success'

    def query_users(self):
        with rsid_py.FaceAuthenticator(self.port) as f:
            return f.query_user_ids()


    def user_exists(self,user_id):
        with rsid_py.FaceAuthenticator(self.port) as f:
            return str(user_id) in f.query_user_ids()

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
            self.image_q.put(array2d.copy())
        except Exception:
            print("Exception")
            print("-" * 60)
            traceback.print_exc(file=sys.stdout)
            print("-" * 60)

    def on_snapshot(self, image: rsid_py.Image):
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
        self.resize_handle = None
        self.snapshot_handle = None
        self.staff=db_staff
        self.style=Style(theme="superhero")
        self.enroll = 0
        self.searchvalue = tk.StringVar()


        self.title(WINDOW_NAME)
        max_w = int(720 / 1.75)
        max_h = int(1280 / 1.75) + 40
        self.attributes('-fullscreen',True)
        self.geometry(f"{max_w}x{max_h}")
        self.minsize(int(max_w / 1.75), int(max_h / 2.75))
        #q self.maxsize(max_w, max_h)
         
        
        # Window bindings
        self.protocol("WM_DELETE_WINDOW", self.exit_app)
        self.bind('<Escape>', lambda e: self.exit_app())
        #self.bind("<Configure>", self.resize)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0,1), weight=1)
        staff_records=self.staff.readStaffs()
        #print(staff_records[0].keys())
        self.data = {}
        for row in staff_records:
            self.data[row["ID"]] = SimpleNamespace(**row)

         # Video frame
        self.video_frame = tk.Frame(self)
        self.video_frame.grid(row=0, column=0, padx=(0, 0), pady=(0, 20), sticky="nsew", columnspan=2)
        self.video_frame.grid_rowconfigure((0, 1), weight=1)
        self.video_frame.grid_columnconfigure((0, 1), weight=1)

        self.button_frame1 = tb.Frame(self.video_frame, bootstyle="superhero",width=350)
        self.button_frame1.grid(row=0, column=0, padx=(15, 15), pady=(0, 0), sticky="nsew", columnspan=1)
        self.head=tb.Label(self.button_frame1, text="ST. JOSEPH'S HOSPITAL, Lucknow",  font=('Helvetica',24,'bold'), style="danger", foreground="#155E95" )
        self.head.pack(pady=15)

        self.head=tb.Label(self.button_frame1, text="SMART FACE ENROLLMENT",  font=('Helvetica',18,'bold'), style="danger", foreground="#a31d1d" )
        self.head.pack(pady=5)
        
        self.desc=tb.Label(self.button_frame1, text=f"Total No. of Staffs {len(self.data)}",  font=('Helvetica',18,'bold'), style="danger", foreground="#000000" )
        self.desc.pack(pady=20)
        self.search_frame=tk.Frame(self.button_frame1)
        self.search_frame.pack( )
        self.search_btn=tk.Button(self.search_frame, text="Search", command=self.refill_treeview, font=('Arial',15))
        self.search_btn.pack(side=tk.RIGHT, ipadx=10)
        self.search_box=tk.Entry(self.search_frame, textvariable=self.searchvalue, font=('Helvetica',15))
        self.search_box.pack(side=tk.RIGHT, ipadx=10)
        self.search_box.config(bg="white", fg="black")
        
        

        self.content_frame=tb.Frame(self.button_frame1,bootstyle="superhero")
        self.content_frame.pack(fill="both", expand=True)

        tree_scroll=ttk.Scrollbar(self.content_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.treeview = ttk.Treeview(self.content_frame, yscrollcommand=tree_scroll, columns=('ID','SID','FIRST','EMAIL','CONTACT'), show='headings', selectmode=tk.BROWSE )
    
        #style=ttk.Style(self.treeview)
        #style.configure("Treeview", rowheight=10)

        tree_scroll.config(command=self.treeview.yview)
        # Define column headings



        self.treeview.heading("#0",text="")
        
        self.treeview.heading('ID',text="AutoID", anchor="w")
        self.treeview.heading('SID',text="SID", anchor="w" )
        self.treeview.heading('FIRST',text="STAFF NAME", anchor="w")
        self.treeview.heading('EMAIL',text="EMAIL", anchor="w")
        self.treeview.heading('CONTACT',text="CONTACT", anchor="w")

        self.treeview.column('ID',width=80, anchor='w')
        self.treeview.column('SID',width=100, anchor='w')
        self.treeview.column('FIRST',width=180, anchor='w')
        self.treeview.column('EMAIL',width=150, anchor='w')
        self.treeview.column('CONTACT',width=100, anchor='w')

        self.treeview.tag_configure('oddrow', background="white")
        self.treeview.tag_configure('evenrow', background="lightblue")
        self.treeview.tag_configure('enrolled', foreground="#a31d1d")

        self.enroll_list=self.controller.query_users()
        '''
        i=0
        for rec,value in self.data.items():
            tag=""
            if str(value.ID) in self.enroll_list:
                                self.enroll = self.enroll + 1
                                tag="enrolled"
                                

            sfname=value.SALT+" "+value.FIRST+" "+value.LAST
            if (i%2==0):
                self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('evenrow', tag))
            else:
                self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('oddrow', tag))

            i=i+1
        '''
        self.display_rows()
        
        # Pack the Treeview
        self.treeview.pack(pady=10,padx=10, fill="both", expand=True)
        self.treeview.bind("<Button-1>",self.on_row_select)

        self.footer_frame=tb.Frame(self.button_frame1,bootstyle="superhero",width=350)
        self.footer_frame.pack(fill="both", expand=True)

        self.desc=tb.Label(self.footer_frame, text=f"Selected Staff Details",  font=('Helvetica',18,'bold'), style="danger", foreground="#000000" )
        self.desc.grid(row=0, column=0)

        aid_lbl=tb.Label(self.footer_frame, text="Staff AutoID", font=('Arial', 12))
        aid_lbl.grid(row=1, column=0, pady=20, padx=10, sticky="e")

        self.faid=tb.Entry(self.footer_frame, font=('Helvetica',12,'bold'))
        self.faid.config(width=40)
        #self.faid.config(state="readonly")
        
        self.faid.grid(row=1, column=1, ipadx=5, ipady=5, pady=20, sticky="w")

        sid_lbl=tb.Label(self.footer_frame, text="Staff ID", font=('Arial', 12))
        sid_lbl.grid(row=1, column=2, pady=20,padx=10)

        self.fsid=tb.Entry(self.footer_frame,font=('Helvetica',12,'bold') )
        self.fsid.config(width=40)
       
        self.fsid.grid(row=1, column=3,ipadx=5, ipady=5, pady=20, sticky="w")

        sname_lbl=tb.Label(self.footer_frame, text="Staff Name",font=('Arial', 12) )
        sname_lbl.grid(row=2, column=0, pady=20, padx=10, sticky="e")

        self.fsname=tb.Entry(self.footer_frame, font=('Helvetica',12,'bold'))
        self.fsname.config(width=40)

        self.fsname.grid(row=2, column=1, pady=20,ipadx=5, ipady=5,sticky="w")
        
        
        scontact_lbl=tb.Label(self.footer_frame, text="Staff Contact",font=('Arial', 12))
        scontact_lbl.grid(row=2, column=2, pady=20, padx=10, sticky="e")

        self.fcontact=tb.Entry(self.footer_frame,font=('Helvetica',12,'bold'))
        self.fcontact.config(width=40)

        self.fcontact.grid(row=2, column=3, pady=20,ipadx=5, ipady=5,sticky="w")
        

        semail_lbl=tb.Label(self.footer_frame, text="Staff Email" ,font=('Arial', 12))
        semail_lbl.grid(row=3, column=0, pady=20,padx=10, sticky="e")

        self.femail=tb.Entry(self.footer_frame,font=('Helvetica',12,'bold'))
        self.femail.config(width=40)
        self.femail.grid(row=3, column=1, pady=20,ipadx=5, ipady=5, padx=10, sticky="w")
        
        
        self.staffEnroll=tk.Button(self.footer_frame, text="Enroll Face", font=('Arial',12,'bold'), command=self.my_enroll)
        self.staffEnroll.grid(row=4, column=1, ipady=10, ipadx=10, pady=20, sticky="e")


        self.staffRemove=tk.Button(self.footer_frame, text="Remove Face", font=('Arial',12,'bold'), command=self.my_remove_user)
        self.staffRemove.grid(row=4, column=2,  padx=10, ipady=10, pady=20, ipadx=10, sticky="w")

        self.hide_footer()

        #video box setting begins
        
        self.canvas = tb.Canvas(self.video_frame, bg='black')
        self.canvas.grid(row=0, column=1, padx=0, pady=0,  columnspan=1)
        self.canvas.configure(width=max_w, height=max_h)



# Button frame
        self.button_frame = tk.Frame(self, background='black')
        self.button_frame.grid(row=1, column=0, padx=(5, 5), pady=(0, 5), sticky="nsew", columnspan=2)
        '''
        self.auth_button = tk.Button(self.button_frame, text="Authenticate", background="#4B6587", 
                                      command=self.authenticate)
        
        self.auth_button.grid(row=0, column=0, padx=(5, 5), pady=(5, 5), ipady=10, sticky="nsew")
        '''

        # self.delete_button = tb.Button(self.button_frame, text="Remove Recorded Face", bootstyle="danger",
        #                                 command=self.remove_all_users)
        # self.delete_button.grid(row=0, column=1, padx=(5, 5), pady=(5, 5), ipady=5, sticky="nsew")


        self.enroll_status = tk.Button(self.button_frame, text="No. of Staffs Enrolled : "+str(self.enroll),  font=('Arial',15,'bold'),
                                        command=self.exit_app)
        self.enroll_status.grid(row=0, column=0, padx=(5, 5), pady=(20, 0), ipady=10, ipadx=20, sticky="e")


        self.enroll_button = tk.Button(self.button_frame, text="Close App",  font=('Arial',14,'bold'),
                                        command=self.exit_app)
        self.enroll_button.grid(row=0, column=1, padx=(5, 5), pady=(20, 0), ipady=10, ipadx=20, sticky="e")


        self.button_frame.grid_columnconfigure(0, weight=1)
        self.button_frame.grid_columnconfigure(1, weight=1)
 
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

    def clear_treeview(self):
        """Clears all rows from the Treeview."""
        for item in self.treeview.get_children():
            self.treeview.delete(item)

        #threading.Thread(target=self.anyone_authenticated, daemon=True).start()
    def refill_treeview(self):
        val=self.search_box.get()
        val=val.strip()
        self.hide_footer()
        if val:
            self.display_rows(val)
        else:
            self.display_rows()

    def display_rows(self,keyword=None):
        self.clear_treeview()
        
        if keyword is None or keyword=="":
            i=0
            for rec,value in self.data.items():
                tag=""
                if str(value.ID) in self.enroll_list:
                                    self.enroll = self.enroll + 1
                                    tag="enrolled"
                                    

                sfname=value.SALT+" "+value.FIRST+" "+value.LAST
                if (i%2==0):
                    self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('evenrow', tag))
                else:
                    self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('oddrow', tag))

                i=i+1
        else:
            i=0
            for rec,value in self.data.items():

                tag=""
                if str(value.ID) in self.enroll_list:
                                    self.enroll = self.enroll + 1
                                    tag="enrolled"
                sfname=value.SALT+" "+value.FIRST+" "+value.LAST

                if keyword.lower() in sfname.lower():
                    if (i%2==0):
                        self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('evenrow', tag))
                    else:
                        self.treeview.insert(parent='',index='end', iid=value.ID, text='', values=(value.ID,value.SID,sfname, value.EMAIL, value.CONTACT) , tags=('oddrow', tag))
                    i=i+1

    def change_row_color(self, row_id):
        # Apply the 'highlighted' tag to the specific row you want to change
        self.treeview.tag_configure('highlighted', foreground='#e5e5e5')  # Set text color to grey
        self.treeview.item(row_id, tags=('highlighted',))        


    def show_footer(self):
        self.footer_frame.pack(fill="both",expand=True)


    def hide_footer(self):
        self.footer_frame.pack_forget()

    def text_to_speech(self,msg):
        engine = pyttsx3.init()
        voices=engine.getProperty('voices')
        engine.setProperty('voice',voices[1].id)       
        engine.say(msg)
        engine.runAndWait()   
       

    def on_row_select(self,event):
        selected_said=self.treeview.identify_row(event.y)
        print(selected_said)
        if selected_said:
            values=self.treeview.item(selected_said,"values")
            self.faid.delete(0,END)
            self.faid.insert(0,values[0])
            self.fsid.delete(0,END)
            self.fsid.insert(0,values[1])
            self.fsname.delete(0,END)
            self.fsname.insert(0,values[2])
            self.femail.delete(0,END)
            self.femail.insert(0,values[3])
            self.fcontact.delete(0,END)
            self.fcontact.insert(0,values[4])
            self.show_footer()
        else:
            self.hide_footer()
        

    def update_app_icon(self):
        # Window Icon
        icon = Image.new("RGB", (50, 50))
        op = ImageDraw.Draw(icon)
        op.text((1, 1), "FE", font_size=30, fill="white")
        self.icon = ImageTk.PhotoImage(icon)
        self.wm_iconphoto(False, self.icon)

    def key_event(self, event):
        cmd_exec = {'q': self.exit_app,}
        #cmd_exec = {'a': self.authenticate,
        #           'q': self.exit_app }
        # 'd': self.remove_all_users,
        cmd_exec.get(event.char, lambda: None)()

    def resize(self, event):
        if event.widget == self.canvas:
            self.canvas.configure(width=event.width, height=event.height)
            self.reset_canvas = True
            if self.resize_handle is not None:
                self.after_cancel(self.resize_handle)
            if self.resize_handle is None:
                self.resize_handle = self.after(100, self.canvas.update_idletasks)
        self.on_configure(event)

    def reset_later(self):
        if self.reset_handle is not None:
            self.after_cancel(self.reset_handle)
        self.reset_handle = self.after(3 * 1000, self.controller_reset)

    def controller_reset(self):
        self.controller.reset()
        self.reset_canvas = True


    def my_remove_user(self,user_input=None):
        user_input=self.faid.get()
        sfname=self.fsname.get()
        self.controller.reset()
        result = messagebox.askyesno("Hungry Minds Message",
                                     f"Are you sure to remove {sfname} Face?",
                                     parent=self)
        if result:
            self.controller.remove_user(user_input)
            self.staff.removeStaffFace(user_input)
            self.reset_later()


    def remove_all_users(self):
        self.controller.reset()
        result = messagebox.askyesno("Remove all users",
                                     "Are you sure you want to remove all users?",
                                     parent=self)
        if result:
            self.controller.remove_all_users()
            self.reset_later()

    def my_enroll(self, user_input=None):
        user_input = self.faid.get()
        sfname=self.fsname.get()
        self.button_frame1.grid_remove()
        self.controller.reset()

        
            #print(self.deviceUsersList)
        if (self.controller.user_exists(user_input)):
                        messagebox.showwarning("Hungry Minbds Warning",
                                     f"{sfname} Face is already Enrolled",
                                     parent=self)
                        self.reset_later()
                        self.button_frame1.grid(row=0, column=0, padx=(15, 15), pady=(0, 0), sticky="nsew", columnspan=1)
                        return;      
    
        print('Selected User for Enrollment :'+user_input)
        if user_input is not None:
            result = messagebox.askyesno("Hungry Minbds Message",
                                     f"Are you sure to ENROLL {sfname} Face ?",
                                     parent=self)
            if result:  
                self.controller.face_print=None
                self.controller.enroll_example(user_input)
                if self.controller.face_print is not None:
                    print(dir(self.controller.face_print))
                    self.staff.updateStaffFace(user_input,self.controller.face_print)
                    self.enroll = self.enroll + 1
                    self.enroll_status.config(text="No. of Staffs Enrolled : "+str(self.enroll) )
                    self.enroll_status.update()
                else:
                    messagebox.showwarning("Hungry Minbds Warning","Please Try Again",parent=self)
                    self.controller.remove_user(user_input)

        self.reset_later()
        self.button_frame1.grid(row=0, column=0, padx=(15, 15), pady=(0, 0), sticky="nsew", columnspan=1)

    def enroll(self):
        self.controller.reset()
        user_input = simpledialog.askstring(prompt="User ID:", title="Enter user id", parent=self)
        if user_input is not None:
            self.controller.enroll_example(user_input)
            self.reset_later()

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
                config.dump_mode = rsid_py.DumpMode.FullFrame
                f.set_device_config(config)
            elif args.crop:
                config.dump_mode = rsid_py.DumpMode.CroppedFace
                f.set_device_config(config)
            else:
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

    controller = Controller(port=port, camera_index=camera_index, dump_mode=config.dump_mode)
    controller.daemon = True
    controller.start()
    db_settings=basics()
    db_database=staff(db_settings)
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
