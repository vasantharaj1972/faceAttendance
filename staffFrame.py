import tkinter as tk
from tkinter import ttk
import requests
from PIL import Image, ImageTk
from io import BytesIO

class staffFrame(tk.Frame):
    """ Creates a sub-frame for each user with photo and name """
    def __init__(self, parent, staf, i):
        super().__init__(parent, relief="ridge", padx=10, pady=0)
        # Load image dynamically
        try:
            xurl = "https://hungryminds.online/hospital/dashboard/sphotos/1.jpg"
            self.photo = self.load_image_from_url(xurl)
        except:
            self.photo = None
        
        # Create Image Label
        self.image_label = tk.Label(self, image=self.photo if self.photo else None, width=60, height=60)
        self.image_label.pack(side="left", pady=5)

        # Create Name Label
        self.staff_frame=tk.Frame(self)
        self.staff_frame.pack(side="left")
        
        self.staff_name = tk.Label(self.staff_frame, text=staf.sfname.title()+" , "+staf.contact, font=("Arial", 14))
        self.staff_name.grid(row=0, column=0,sticky="w", ipady=5)
        self.staff_status = tk.Label(self.staff_frame, text='Exp. Arr : '+(staf.arr if staf.arr else 'AnyTime') +' Exp. Dep : '+(staf.dep if staf.dep else 'AnyTime'), font=("Arial", 12))
        self.staff_status.grid(row=1, column=0, sticky="w")
        
        if i%2 == 0:
            color = "#8fc7ff"
            self.staff_name.configure(fg=color)
            self.staff_status.configure(fg=color)
        
    
    def load_image_from_url(self,url, size=(50, 50)):
        try:
            response = requests.get(url)  # Fetch the image from the URL
            response.raise_for_status()   # Raise an error for bad responses
            img_data = BytesIO(response.content)  # Convert to binary
            img = Image.open(img_data)  # Open the image
            img = img.resize(size)  # Resize the image
            return ImageTk.PhotoImage(img)
        except Exception as e:
            print("Error loading image:", e)
 