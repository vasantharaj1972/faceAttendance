import os
import glob
from pathlib import Path
from datetime import datetime

class localDB:
    
    def __init__(self,xpath):
        self.root_path = Path(xpath)
        self.root_path.mkdir(parents=True, exist_ok=True)
        
    def insert_record(self, xsid,xdate,xmode,xtime,xlate=""):
            dobj = datetime.strptime(xdate, "%Y-%m-%d")
            # Extract year, month, and day
            #filename=str(xsid)+'~'+xmode+'~'+xtime.replace(':','_')+'~'+xlate.replace(':','_')+'.txt'

            #sfilename=str(xsid)+'~'+xmode+'~*'
            
             # Build base path
            res_dir = Path(self.root_path) / str(dobj.year) / str(dobj.month) / str(dobj.day)
            res_dir.mkdir(parents=True, exist_ok=True)

            '''
            res_dir=os.path.join(self.root_path,str(dobj.year),str(dobj.month),str(dobj.day)) 
            file_pattern=os.path.join(self.root_path,str(dobj.year),str(dobj.month),str(dobj.day),sfilename) 
            files = glob.glob(file_pattern)
            # Loop through and remove them
            for file in files:
                if os.path.isfile(file):  # Ensure it's a file
                    os.remove(file)
            
                
            xyz=Path(res_dir)
            xyz.mkdir(parents=True, exist_ok=True)
            '''

             # Create new filename
            safe_time = xtime.replace(':', '_')
            safe_late = xlate.replace(':', '_') if xlate else ''
            filename = f"{xsid}~{xmode}~{safe_time}~{safe_late}.txt"

            # Create empty file
            (res_dir / filename).touch()
            
            #file_path=os.path.join(xyz,filename)
            #Path(file_path).touch()  # Create an empty file 
    
    
    def get_last_records(self,xtoday):
            dobj = datetime.strptime(xtoday, "%Y-%m-%d")
            # Extract year, month, and day

            folder_path=self.root_path / str(dobj.year) / str(dobj.month) / str(dobj.day) 

            # Get all files sorted by creation time
            files = sorted(folder_path.glob("*"), key=lambda f: f.stat().st_ctime, reverse=True)

            # Get the last 10 created files
            last_10_files = files[:11]
        
            return last_10_files
            '''        
            print("Last 10 created files:")
            for file in last_10_files:
                print(file)
            '''

    def get_dayPunches(self,xtoday):
            dobj = datetime.strptime(xtoday, "%Y-%m-%d")
            # Extract year, month, and day
                
            folder_path=self.root_path / str(dobj.year) / str(dobj.month) / str(dobj.day) 
            os.makedirs(folder_path, exist_ok=True)   
            # Count files containing '~IN~' in the filename
            
            checkIN = [f.split('~')[0] for f in os.listdir(folder_path) if '~IN~' in f]            
            checkOUT = [f.split('~')[0] for f in os.listdir(folder_path) if '~OUT~' in f]    
           
            return checkIN, checkOUT


    def get_countedPunches(self,xtoday):
            dobj = datetime.strptime(xtoday, "%Y-%m-%d")
            # Extract year, month, and day

            folder_path=self.root_path / str(dobj.year) / str(dobj.month) / str(dobj.day) 
            os.makedirs(folder_path, exist_ok=True)   
            # Count files containing '~IN~' in the filename
            countIN = sum(1 for filename in os.listdir(folder_path) 
                        if os.path.isfile(os.path.join(folder_path, filename)) and '~IN~' in filename)

            # Count files containing '~IN~' in the filename
            countOUT = sum(1 for filename in os.listdir(folder_path) 
                        if os.path.isfile(os.path.join(folder_path, filename)) and '~OUT~' in filename)

            return countIN, countOUT
    