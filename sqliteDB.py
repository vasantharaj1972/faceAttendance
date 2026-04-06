import sqlite3

class sqliteDB:
    
    def __init__(self):
        self.database="attendance.db"
        self.connection=sqlite3.connect(self.database)
        self.cursor=self.connection.cursor()
        self.create_table()
    
    def create_table(self):
        self.cursor.execute(""" CREATE TABLE IF NOT EXISTS attendance (
                         id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
                         sid INTEGER,
                         adate TEXT,
                         amode TEXT,
                         atime TEXT,
                         alate TEXT
                         )
                     """)
        self.connection.commit()
    
    def insert_record(self, xsid,xdate,xmode,xtime,xlate=None):
        self.cursor.execute("INSERT INTO attendance (sid,adate,amode,atime,alate) VALUES (:xsid, :xdate, :xmode, :xtime, :xlate)", {'xsid':xsid, 'xdate' : xdate, 'xmode' : xmode, 'xtime' : xtime, 'xlate' : xlate })
        self.connection.commit()
        self.cursor.lastrowid
    
    def get_last_records(self,xdate):
        self.cursor.execute(f"SELECT ID,SID,ADATE,AMODE,ATIME,ALATE FROM attendance WHERE ADATE='{xdate}' ORDER BY id DESC")
        return self.cursor.fetchmany(10)
        
    def  close(self):
        self.connection.close()
        