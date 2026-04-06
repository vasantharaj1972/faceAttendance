import tkinter as tk
from tkinter import ttk
import requests
from PIL import Image, ImageTk
from io import BytesIO

class newsFrame(tk.Frame):
    """ Creates a sub-frame for each user with photo and name """
    def __init__(self, parent, news, i):
        super().__init__(parent, relief="ridge", padx=0, pady=0)
        # Load image dynamically
        
        # Create Image Label
        #self.image_label = tk.Label(self, text=news.Title if news.Title else None, width=60, height=60)
        #self.image_label.pack(side="left", pady=5)

        # Create Name Label
        #self.staff_frame=tk.Frame(self)
        #self.staff_frame.pack(side="left")
        #head=news['title'].split('-')[0]
        #head=head+' - '+news['pub_date']
        self.staff_name = tk.Label(self, text=news, font=("Arial", 20))
        self.staff_name.grid(row=0, column=0,sticky="w", columnspan=1)
        #self.staff_status = tk.Label(self.staff_frame, text='Pub. Date : '+news['pub_date'], font=("Arial", 10))
        #self.staff_status.grid(row=1, column=0, sticky="w")
        
        if i%2 == 0:
            color = "#8fc7ff"
            self.staff_name.configure(fg=color)
        
    
