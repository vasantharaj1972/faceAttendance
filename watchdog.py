import time
import os
import psutil
from pathlib import Path
import subprocess

exe_name = "hm_attendance.exe"  # Change to match your file
exe_path = r"C:\Users\stjos\Desktop\hm_attendance.exe"

def is_stuck(heartbeat_file, threshold=10):
    if not heartbeat_file.exists():
        return True
    content=heartbeat_file.read_text()
    last = float(content)
    print(last)
    return (time.time() - last) > threshold

def kill_process_by_name(name):
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] == name:
            try:
                proc.kill()
                print(f"❌ Killed: {name}")
            except Exception as e:
                print(f"⚠️ Failed to kill: {e}")

def restart_app():
    subprocess.Popen([exe_path], creationflags=subprocess.DETACHED_PROCESS)
    print("✅ Restarted app")

def monitor():
    hb = Path("C:/psense/heartbeat.txt")

    while True:
        if is_stuck(hb):
            print("⚠️ App stuck. Restarting...")
            kill_process_by_name(exe_name)
            restart_app()
            time.sleep(5)  # Give it time to boot
        time.sleep(3)

if __name__ == "__main__":
    monitor()