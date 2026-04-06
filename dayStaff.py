from datetime import datetime

class dayStaff():
    def __init__(self,xtoday,xayear,stf):
        self.id=stf.ID
        self.sid=stf.SID
        self.short=stf.SALT+' '+stf.FIRST
        self.sname=stf.FIRST+' '+stf.LAST
        self.sfname=stf.SALT+' '+self.sname
        self.contact=stf.CONTACT
        self.email=stf.EMAIL
        self.post=stf.POST
        self.cat=stf.CAT
        self.arr=""
        self.dep=""
        self.work='Y'
        self.reason=''
        self.checkin=""
        self.checkout=""
        self.night='N'
        self.late=0
        self.ayear=xayear
        self.today=xtoday
        self.birthday=False
        self.present_today = False
        self.mn_cl=0.0
        self.mn_lp=0.0
        self.mn_ab=0.0
        self.mn_el=0.0
        self.mn_sl=0.0
        self.mn_ml=0.0
        self.yr_cl=0.0
        self.yr_lp=0.0
        self.yr_ab=0.0
        self.yr_el=0.0
        self.yr_sl=0.0
        self.yr_ml=0.0

        if stf.DOB:
            stfDOB=datetime.strptime(stf.DOB, "%Y-%m-%d")
            xday=datetime.strptime(self.today, "%Y-%m-%d")
            self.birthday=(stfDOB.day == xday.day) and (stfDOB.month == xday.month)
            #self.birthday= (stfDOB.month == xday.month)
    
    def update_timingPlanX(self,plan):
        if (plan['STATUS']=='W'):
            self.arr=plan['ARR']
            self.dep=plan['DEP']
            self.late=int(plan['LATE'])
            if (plan['NIGHT']=='Y'):
                    self.night='Y'
        else:
            self.work='N'
            
            

    def update_timingPlan(self,token):
        part=token.split('$')
        if (part[2]=='H'):
            self.work='H'
            self.reason=part[5]
        else :
            self.arr=part[3]
            self.dep=part[4]


    def update_checkedIN(self,token):
        part=token.split('$')
        if part[3].startswith('PR'):
            self.checkin=part[4]
            self.present_today=True
    
    def update_checkedOUT(self,token):
        part=token.split('$')
        if part[3].startswith('PR'):
            self.checkout=part[4]

    def update_leave(self,token,mn,yr):
        parts=token.split('|')
        for line in parts:
            if line is not None:
                part=line.split('$')
                if (len(part)>3):
                    if part[3].startswith('PR'):
                        continue
                    dobj=datetime.strptime(part[1],"%Y-%m-%d")
                    if (dobj.year==yr):
                        if part[3].startswith('CL'):
                            self.yr_cl+=0.5
                        elif part[3].startswith('AB'):
                            self.yr_ab+=0.5
                        elif part[3].startswith('EL'):
                            self.yr_el+=0.5
                        elif part[3].startswith('LP'):
                            self.yr_lp+=0.5
                        elif part[3].startswith('SL'):
                            self.yr_sl+=0.5
                        elif part[3].startswith('ML'):
                            self.yr_ml+=0.5

                        if (dobj.month==mn):
                            if part[3].startswith('CL'):
                                self.mn_cl += 0.5
                            elif part[3].startswith('AB'):
                                self.mn_ab += 0.5
                            elif part[3].startswith('EL'):
                                self.mn_el += 0.5
                            elif part[3].startswith('LP'):
                                self.mn_lp += 0.5
                            elif part[3].startswith('SL'):
                                self.mn_sl += 0.5
                            elif part[3].startswith('ML'):
                                self.mn_ml += 0.5


    def mark_checkedIN(self,cin,dbstaff):
        #format $2025-02-14$OUT$PR$14:30$Sick$|
        if len(self.checkin.strip())==0:
            token='$'+self.today+'$IN$PR-N$'+cin+'$$|'
            dbstaff.updateIN(self.id,self.today,token,self.ayear)
            if self.night=='Y':
                template='$'+str(self.id)+'$IN$'+cin+'$'+str(self.dep)+'$'
                dbstaff.updateNIGHT(self.id,self.today,template)
            self.checkin=cin
            self.present_today=True
            return True
        return False
    
  
    def mark_checkedIN_Late(self,cin,late,dbstaff):
        #format $2025-02-14$OUT$PR$14:30$Sick$|
        if len(self.checkin.strip())==0:
            token='$'+self.today+'$IN$PR-L$'+cin+'$'+late+'$|'
            dbstaff.updateIN(self.id,self.today,token,self.ayear)
            if self.night=='Y':
                template='$'+str(self.id)+'$IN$'+cin+'$'+str(self.dep)+'$'
                dbstaff.updateNIGHT(self.id,self.today,template)
            self.checkin=cin
            return True
        return False
  

    def mark_yesterday_checkedOUT(self,yesterday,cout,dbstaff):
        #format $2025-02-14$OUT$PR$14:30$Sick$|
        token='$'+yesterday+'$OUT$PR-N$'+cout+'$$|'
        dbstaff.updateOUT(self.id,yesterday,token,self.ayear)
        return True
    
            
    def mark_checkedOUT(self,cout,dbstaff):
        #format $2025-02-14$OUT$PR$14:30$Sick$|
        if (len(self.checkout.strip())==0) and (len(self.checkin)!=0):
            token='$'+self.today+'$OUT$PR-N$'+cout+'$$|'
            dbstaff.updateOUT(self.id,self.today,token,self.ayear)
            self.checkout=cout
            return True
        return False
    
    @staticmethod
    def toSeconds(xtime):
        xtime=xtime.strip()
        if len(xtime)==0:
            return 0
        t=xtime.split(':')
        frmt=""
        if len(t)==3:
            frmt="%H:%M:%S"
        elif len(t)==2:
            frmt="%H:%M"
        else:
            return 0
        
        time_obj = datetime.strptime(xtime, frmt)
        seconds=time_obj.hour*3600+time_obj.minute*60+time_obj.second
        wish="Good Morning"
        if (seconds>=57600):
            wish="Good Evening"
        elif (seconds>43200):
            wish="Good Afternoon"
        return seconds
    
    @staticmethod
    def greetings(xtime):
        xtime=xtime.strip()
        wish="Good Morning"
        if len(xtime)==0:
            return 0, wish
        t=xtime.split(':')
        frmt=""
        if len(t)==3:
            frmt="%H:%M:%S"
        elif len(t)==2:
            frmt="%H:%M"
        else:
            return 0, wish
        
        time_obj = datetime.strptime(xtime, frmt)
        seconds=time_obj.hour*3600+time_obj.minute*60+time_obj.second
        
        if (seconds>=57600):
            wish="Good Evening"
        elif (seconds>=43200):
            wish="Good Afternoon"
        return seconds, wish
    