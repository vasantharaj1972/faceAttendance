import requests
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk
from io import BytesIO

class listview(tk.Frame):
    """ Creates a sub-frame for each user with photo and name """
    def __init__(self, parent, staf, xtim,xmode,xlate,i):
        super().__init__(parent, relief="ridge", padx=10, pady=0)
        # Load image dynamically
        bgcolor="#fffbf5"
        # Create Name Label
       
        self.time_frame=tk.Frame(self)
        self.time_frame.pack(side="left")
        self.time_frame.config(bg=bgcolor)
        
        self.time_lbl = tk.Label(self.time_frame, text=xtim, font=("Arial", 18,'bold'))
        self.time_lbl.grid(row=0, column=0,sticky="w", ipady=5, padx=10)
        self.time_lbl.config(fg="black",bg=bgcolor)
        

        # Create Name Label
        self.staff_frame=tk.Frame(self)
        self.staff_frame.pack(side="left", padx=(10,0))
        self.staff_frame.config(bg=bgcolor)
        
        fline=staf.sfname.upper()+", "+staf.post
        if (len(fline) < 48):
                fline=fline.ljust(48)

        self.staff_name = tk.Label(self.staff_frame, text=fline, font=("Arial", 15,'bold'), fg="#2d336b")
        self.staff_name.grid(row=0, column=0,sticky="w", ipady=3)
        self.staff_name.config(bg=bgcolor)
        late=f"Late by {xlate} mins." if xlate else '' 
        self.staff_status = tk.Label(self.staff_frame, text='Checked - '+xmode+late , font=("Arial", 15,'bold'))
        self.staff_status.grid(row=1, column=0, sticky="w")
        self.staff_status.config(bg=bgcolor)
 
        if xmode == "OUT":
            color = "#e52020"
        else:
            color = '#088395'

        self.staff_name.configure(fg="#2d336b")
        self.staff_status.configure(fg=color)
            
    
