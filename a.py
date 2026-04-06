from pathlib  import Path
import tkinter as tk

def xyz():
    share_folder=Path("c:/psense/store/2025/5/4")
    for file in share_folder.glob("*"):
        if (file.is_file):
            print(file)                
            fname=Path(file).stem
            parts=fname.split('~')
            print(parts[0], parts[1])


 
xyz()

 
   
    
