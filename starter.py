import subprocess
import time
import os

exe_path = r"C:\Users\stjos\Desktop\launcher.exe"
print(f"🚀 Launching: {exe_path} after 1 minutes, Please wait...")
time.sleep(60);

subprocess.Popen([exe_path])
