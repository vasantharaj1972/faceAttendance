import tkinter as tk
import pickle
from tkinter import ttk,messagebox
import ttkbootstrap as tb

import rsid_py
import mysql.connector
from types import SimpleNamespace

#from settings import basics

class staff:
    def __init__(self,settings):
        self.host=settings['host']
        self.user=settings['user']
        self.password=settings['password']
        self.database=settings['database']
        self.cxn=None
        self.cursor=None
        

    def open_connection(self):
        """Opens a connection to the MySQL database."""
        try:
            self.cxn=mysql.connector.connect(host=self.host,user=self.user,password=self.password,database=self.database)
            self.cursor = self.cxn.cursor(dictionary=True)  # Fetch rows as dictionaries
        except mysql.connector.Error as err:
            print(f"Error: {err}")
            
    def close_connection(self):
        """Closes the database connection."""
        if self.cursor:
            self.cursor.close()
            self.cursor=None
        if self.cxn:
            self.cxn.close()
            self.cxn=None
            print("Database connection closed.")        
    
    def readStaffs(self):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,SID,SALT,FIRST,LAST,CONTACT,EMAIL,POST,CAT,FACE FROM userprofile ORDER BY CONCAT(FIRST,LAST)"
            
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
        
        finally:
            self.close_connection()
        

    def removeStaffFace(self,id):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="UPDATE userprofile SET FACE='' WHERE ID=%s"
            data=(id,)            
            self.cursor.execute(query,data)
            self.cxn.commit()
            self.close_connection()
            return True
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
            return False
        
        finally:
            self.close_connection()
    
    def faceprint_dict_to_object(self,face_dict):
         restored_faceprints = rsid_py.Faceprints()  # Create an empty object
         restored_faceprints.version = face_dict["version"]
         restored_faceprints.adaptive_descriptor_nomask = face_dict["adaptive_descriptor_nomask"]
         restored_faceprints.enroll_descriptor = face_dict["enroll_descriptor"]
         restored_faceprints.features_type = face_dict["features_type"]
         restored_faceprints.flags = face_dict["flags"]
         
     
    def faceprints_to_dict(self,faceprints_obj):
        return {
                    "version": faceprints_obj.version,
                    "adaptive_descriptor_nomask": list(faceprints_obj.adaptive_descriptor_nomask),
                    "enroll_descriptor": list(faceprints_obj.enroll_descriptor),
                    "features_type": faceprints_obj.features_type,
                    "flags": faceprints_obj.flags
                }

        
    def updateStaffFace(self,id,faceObj):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        faceDict = self.faceprints_to_dict(faceObj)

        binarydata=pickle.dumps(faceDict)
        try:
            query="UPDATE userprofile SET FACE=%s WHERE ID=%s"
            data=(binarydata,id)            
            self.cursor.execute(query,data)
            self.cxn.commit()
            self.close_connection()
            return True
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
            return False
        
        finally:
            self.close_connection()

  

"""
 
def on_select(event):
    messagebox.showinfo("HungryMinds Information", selected_value.get())
    
    
db_settings=basics()
#print(db_settings)
stf=staff(db_settings)
recs=stf.readStaffs()
print("///")
# print([row for row in recs if row["ID"]==66])

data = {}
for row in recs:
    data[row["ID"]] = SimpleNamespace(**row)

#print(formatted_dict[66].SID)

#root = tk.Tk()
root=tb.Window(themename="superhero")

root.title("Dictionary to OptionMenu")

# Tkinter variable to hold selected option
selected_value = tk.StringVar()
selected_value.set("")  # Default text

options = [f"{k}: {v.EMAIL}" for k, v in data.items()]
# Create OptionMenu with dictionary values
#option_menu = tk.OptionMenu(root, selected_value, *options)
#option_menu.pack(pady=10)

# Create a themed Combobox (better alternative to OptionMenu)
combo = tb.Combobox(root, bootstyle="success", textvariable=selected_value, values=list(options), state="readonly", font=("Helvetica", 12))
combo.set("select user")  # Default text
combo.pack(pady=30)
combo.bind("<<ComboboxSelected>>", on_select)  # Event for selection

# Apply Style
style = ttk.Style()
style.theme_use("clam")  # 'clam', 'alt', 'default', 'classic'
style.configure("TCombobox", font=("Arial", 12), background="lightgray", foreground="black", fieldbackground="white")


# Run Tkinter event loop
root.mainloop()
"""