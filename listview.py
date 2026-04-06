import tkinter as tk
from tkinter import ttk
from io import BytesIO

class listview(tk.Frame):
    """ Creates a sub-frame for each user with photo and name """
    def __init__(self, parent, staf, lite,i):
        super().__init__(parent, relief="ridge", padx=10, pady=0)
        # Load image dynamically
        self.time_frame=tk.Frame(self)
        self.time_frame.pack(side="left")
        
        self.time_lbl = tk.Label(self.time_frame, text=lite[4], font=("Arial", 14,'bold'))
        self.time_lbl.grid(row=0, column=0,sticky="w", ipady=5, padx=10)
        self.time_lbl.config(fg="white")

        # Create Name Label
        self.staff_frame=tk.Frame(self)
        self.staff_frame.pack(side="left", padx=(10,0))
        
        self.staff_name = tk.Label(self.staff_frame, text=staf.sfname.title()+" , "+staf.contact, font=("Arial", 13,'bold'))
        self.staff_name.grid(row=0, column=0,sticky="w", ipady=5)
         
        self.staff_status = tk.Label(self.staff_frame, text='checked - '+lite[3] , font=("Arial", 15,'bold'))
        self.staff_status.grid(row=1, column=0, sticky="w")

 
        if lite[3] == "OUT":
            color = "#ff9d23"
        else:
            color = '#ddeb9d'

        self.staff_name.configure(fg="#ffeb00")
        self.staff_status.configure(fg=color)
            
    
