import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import requests
from io import BytesIO

# Sample user data (Replace with real data)
users = [
    {"name": "Alice", "photo": "1"},
    {"name": "Bob", "photo": "2"},
    {"name": "Charlie", "photo": "3"},
    {"name": "David", "photo": "1"},
    {"name": "Eve", "photo": "1"}
]

class UserFrame(tk.Frame):
    """ Creates a sub-frame for each user with photo and name """
    def __init__(self, parent, name, photo_path):
        super().__init__(parent, borderwidth=0, relief="ridge", padx=10, pady=10)

        try:
            xurl = "https://hungryminds.online/hospital/dashboard/sphotos/1.jpg"
            self.photo = self.load_image_from_url(xurl)
        except:
            self.photo = None
        
        # Create Image Label
        self.image_label = tk.Label(self, image=self.photo if self.photo else None, width=40, height=50)
        self.image_label.pack(side="left",pady=2, padx=5)

        # Create Name Label
        self.name_label = tk.Label(self, text=name, font=("Arial", 12, "bold"))
        self.name_label.pack(side="left",pady=5)

 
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
            
        # Load image dynamically
    
def populate_users(parent, users_list):
    """ Creates sub-frames for N users and populates them dynamically """
    row, col = 0, 0
    for i, user in enumerate(users_list):
        user_frame = UserFrame(parent, user["name"], user["photo"])
        user_frame.grid(row=col, column=row, padx=5, pady=5)

        col += 1
        if col > 6:  # Limit to 3 columns per row
            col = 0
            row += 1

# Main Tkinter Window
root = tk.Tk()
root.title("User Display")
root.geometry("500x400")

# Main Frame
main_frame = tk.Frame(root,bd=0, highlightthickness=0)
main_frame.pack(pady=20, padx=20)

# Populate Users
populate_users(main_frame, users)

# Run the Tkinter Event Loop
root.mainloop()
