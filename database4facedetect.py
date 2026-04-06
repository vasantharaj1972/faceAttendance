import mysql.connector
from types import SimpleNamespace

from settings import basics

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
            self.cursor = self.cxn.cursor(dictionary=True,buffered=True)  # Fetch rows as dictionaries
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
            #print("Database connection closed.")        

    def getActiveSession(self):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,AYEAR,NAME,ADDRESS,START,FINISH, CONTACT, EMAIL FROM session WHERE ACTIVE='Y' LIMIT 1"
            
            self.cursor.execute(query)
            x=self.cursor.fetchone()
            self.close_connection()  
            return x
           
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
        
   
    def readPosts(self):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,HEAD FROM post "
            
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x

            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
        

    def readCats(self):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,HEAD FROM sub_cat "
            
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")   



    def readStaffs(self):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,SID,SALT,FIRST,LAST,CONTACT,EMAIL,POST,CAT,DOB FROM userprofile WHERE ACTIVE='Y' ORDER BY CONCAT(FIRST,LAST)"
            
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x

            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
        


    def getStaffTimingX(self,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query=f"""SELECT SHIFT,PDATE,CIN,COUT,LATE,NIGHT,FOLLOWERS, ONLEAVE, DAYOFF, STATUS
                        FROM dayplan WHERE PDATE="{cdate}"
                  """
           
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            timing={}
            for row in x:
                  fol=row['FOLLOWERS']  
                  fl=fol.split("|")
                  for f in fl:
                      if len(f.strip())>0:
                        tok=f.split("$")
                        sid=tok[1]
                        if int(sid) not in timing:
                            timing[int(sid)]={ 'STATUS' : row['STATUS'], 'ARR' : row['CIN'], 'DEP' : row['COUT'], 'LATE' : row['LATE'], 'NIGHT' : row['NIGHT'] }
                  dof=row['DAYOFF']
                  df=dof.split("|")
                  for f in df:
                      tok=f.split("$")
                      if len(f.strip())>0:
                        sid=tok[1]
                        if int(sid) not in timing:
                            timing[int(sid)]={ 'STATUS' : 'O', 'ARR' : row['CIN'], 'DEP' : row['COUT'], 'LATE' : row['LATE'], 'NIGHT' : row['NIGHT'] }
                  onl=row['ONLEAVE']
                  ol=onl.split("|")
                  for f in ol:
                      tok=f.split("$")
                      if len(f.strip())>0:
                        sid=tok[1]
                        if int(sid) not in timing:
                            timing[int(sid)]={ 'STATUS' : 'L', 'ARR' : row['CIN'], 'DEP' : row['COUT'], 'LATE' : row['LATE'], 'NIGHT' : row['NIGHT'] }

            return timing
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      


    def getStaffTiming(self,cdate,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$'
        try:
            query=f"""SELECT SID,SUBSTRING({yr}, INSTR({yr},'{pdate}'), 
                        (LOCATE('|',{yr}, INSTR({yr},'{pdate}'))
                        - INSTR({yr}, '{pdate}'))) AS XPLAN 
                        FROM planner WHERE 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')>0
                  """
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      


    def createStaffRecord(self,id):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        try:
            query=f"INSERT INTO attendance (SID) VALUES ( {id} ) "
            self.cursor.execute(query)
            self.cxn.commit()
            self.close_connection()
            return 
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    
    def createNIGHTRecord(self,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        try:
            query=f"INSERT INTO night_duty (CDATE,CHECKEDINS) VALUES ('{cdate}','') "
            self.cursor.execute(query)
            self.cxn.commit()
            self.close_connection()
            return 
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    def nightRecordExists(self,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        try:
            query=f"SELECT * FROM night_duty WHERE CDATE='{cdate}' "
            self.cursor.execute(query)
            x=self.cursor.fetchone()
            self.close_connection()
            return x
 
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    def staffRecordExists(self,id):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        try:
            query=f"SELECT * FROM attendance WHERE SID={id} "
            self.cursor.execute(query)
            x=self.cursor.fetchone()
            self.close_connection()
            return x
 
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 
 
    #THE FOLLOWING ONE IS TO GET ALL STAFF ATTENDANCE RECORD TO COUNT THE CL,EL,...
    def getStaffLeaveSummary(self,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        try:
            query=f"""SELECT SID, {yr} AS XATT
                        FROM attendance 
                  """
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 



    #THIS IS TO GET ALL STAFF IN/OUT ATTENDANCE AS PER THE MODE=IN / OUT
    def getStaffAttendance(self,cdate,mode,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$'+mode+'$'
        try:
            query=f"""SELECT SID,SUBSTRING({yr}, INSTR({yr},'{pdate}'), 
                        (LOCATE('|',{yr}, INSTR({yr},'{pdate}'))
                        - INSTR({yr}, '{pdate}'))) AS XCHECK
                        FROM attendance WHERE 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')>0
                  """
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    def getNightDutyStaffs(self,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        
        try:
            query=f"""SELECT CDATE,CHECKEDINS
                        FROM night_duty WHERE CDATE='{cdate}'
                  """
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 


    def getDayOffStaffs(self,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        
        try:
            query=f"""SELECT *
                        FROM dayplan WHERE PDATE='{cdate}' AND DAYOFF!=''
                  """
            self.cursor.execute(query)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 


    def updateNIGHT(self,id,cdate,template):
         ext=self.nightRecordExists(cdate)
         if ext:
            self.updateNIGHTDuty(id,cdate,template)
         else:
            self.createNIGHTRecord(cdate)
            self.updateNIGHTDuty(id,cdate,template)

    def updateNIGHTDuty(self,id,cdate,template):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        istaff='$'+str(id)+'$IN$'
        #template structure is $id$IN$cintime$couttime$
        template=template+'|'        
        try:
            query=f""" UPDATE night_duty SET  CHECKEDINS=CONCAT(IFNULL(CHECKEDINS,''),'{template}')
                          WHERE CDATE='{cdate}' AND 
                        INSTR(CONCAT('|',IFNULL(CHECKEDINS,'')),'{istaff}')<1
                   """
            self.cursor.execute(query)
            self.cxn.commit()
            self.close_connection()
            return
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 


    def dropNIGHTDutyAttendance(self,id,cdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        pdate='$'+str(id)+'$IN$'
        
        try:
            query=f"""UPDATE night_duty SET  CHECKEDINS=REPLACE(CHECKEDINS, 
          	            SUBSTRING(CHECKEDINS, 
          	                      INSTR(CHECKEDINS,'{pdate}'),
          	                      (LOCATE('|',CHECKEDINS, INSTR(CHECKEDINS,'{pdate}')) - INSTR(CHECKEDINS,'{pdate}'))+1) , '') 
                        WHERE CDATE='{cdate}' AND 
                        INSTR(CONCAT('|',IFNULL(CHECKEDINS,'')),'{pdate}')>0
                   """
            self.cursor.execute(query)
            x=self.cxn.commit()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 




    def updateIN(self,id,cdate,template,ayear):
         ext=self.staffRecordExists(id)
         if ext:
            self.updateINAttendance(id,cdate,template,ayear)
         else:
            self.createStaffRecord(id)
            self.updateINAttendance(id,cdate,template,ayear)


    def updateINAttendance(self,id,cdate,template,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$IN$'
        
        try:
            query=f"""UPDATE attendance SET  {yr}=CONCAT(IFNULL({yr},''),'{template}')
                          WHERE SID={id} AND 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')<1
                   """
            self.cursor.execute(query)
            self.cxn.commit()
            self.close_connection()
            return
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    def dropINAttendance(self,id,cdate,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$IN$'
        
        try:
            query=f"""UPDATE attendance SET  {yr}=REPLACE({yr}, 
          	            SUBSTRING({yr}, 
          	                      INSTR({yr},'{pdate}'),
          	                      (LOCATE('|',{yr}, INSTR({yr},'{pdate}')) - INSTR({yr},'{pdate}'))+1) , '') 
                        WHERE SID={id} AND 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')>0
                   """
            self.cursor.execute(query)
            x=self.cxn.commit()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 


        
            
            
    def updateOUT(self,id,cdate,template,ayear):
         ext=self.staffRecordExists(id)
         if ext:
            self.updateOUTAttendance(id,cdate,template,ayear)
         else:
            self.createStaffRecord(id)
            self.updateOUTAttendance(id,cdate,template,ayear)


    def updateOUTAttendance(self,id,cdate,template,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$OUT$'
        
        try:
            query=f"""UPDATE attendance SET  {yr}=CONCAT(IFNULL({yr},''),'{template}')
                          WHERE SID={id} AND 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')<1
                   """
            self.cursor.execute(query)
            self.cxn.commit()
            self.close_connection()
            return
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 


    def dropOUTAttendance(self,id,cdate,ayear):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open
        yr='Y'+ayear
        pdate='$'+cdate+'$OUT$'
        
        try:
            query=f"""UPDATE attendance SET  {yr}=REPLACE({yr}, 
          	            SUBSTRING({yr}, 
          	                      INSTR({yr},'{pdate}'),
          	                      (LOCATE('|',{yr}, INSTR({yr},'{pdate}')) - INSTR({yr},'{pdate}'))+1) , '') 
                        WHERE SID={id} AND 
                        INSTR(CONCAT('|',IFNULL({yr},'')),'{pdate}')>0
                   """
            self.cursor.execute(query)
            x=self.cxn.commit()
            self.close_connection()
            return x
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}") 

    #THIS IS FOR ENROLLING THROUGH IMAGE
  
    def getPendingEnrollment(self,mcode):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="SELECT ID,SID,MID,RDATE,FPATH FROM enroll WHERE MID=%s AND ( UDATE IS NULL OR UDATE='' )"
            data=(mcode,)  
            self.cursor.execute(query,data)
            x=self.cursor.fetchall()
            self.close_connection()
            return x
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
            


    def updateEnrollStatus(self,id,tdate):
        if self.cxn is None:
            self.open_connection()  # Open connection if not already open

        try:
            query="UPDATE enroll SET UDATE=%s WHERE ID=%s"
            data=(str(tdate),id,)            
            self.cursor.execute(query,data)
            self.cxn.commit()
            self.close_connection()
            return True
            #self.cxn.commit()  # Commit changes for INSERT, UPDATE, DELETE
            
        except mysql.connector.Error as err:
            print(f"Query Error: {err}")      
            