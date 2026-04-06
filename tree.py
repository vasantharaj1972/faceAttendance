import tkinter as tk
from tkinter import ttk, messagebox

from types import SimpleNamespace
from settings import basics
from database import staff



def selectedrow(event):
        rowid=tv.identify_row(event.y)
        colid=tv.identify_column(event.x)[1:]
        
        print(rowid," - ",colid)
        item=tv.item(rowid)
        print('clicked : ',item['values'][int(colid)-1])
        
        #if "-" in rowid:
            #messagebox.showinfo("HM", "Selected : "+rowid)

root=tk.Tk()

db_settings=basics()
db_database=staff(db_settings)
staff_records=db_database.readStaffs()
#print(staff_records[0].keys())
users = {}
for row in staff_records:
    users[row["ID"]] = SimpleNamespace(**row)

print(len(users))

cols=("id","sid","name","contact")


tv=ttk.Treeview(root, columns=cols, selectmode=tk.BROWSE, show="headings")

style=ttk.Style(tv)
style.configure("Treeview", rowheight=35 )


tv.column('#0', anchor="w", width=10)
tv.column('id', anchor="w", width=80)
tv.column('sid', anchor="w", width=150)
tv.column('name', anchor="w", width=250)
tv.column('contact', anchor="w", width=150)


tv.heading('#0', text="" )
tv.heading('id', text="Auto ID", anchor="w")
tv.heading('sid', text="Inst. ID", anchor="w")
tv.heading('name', text="Staff Name", anchor="w")
tv.heading('contact', text="CONTACT", anchor="w")


for key,usr in users.items():
    sfname=usr.SALT+' '+usr.FIRST+' '+usr.LAST
    tv.insert(parent="", index=tk.END, iid=usr.ID, values=(usr.ID,usr.SID,sfname,usr.CONTACT) )
    #tv.insert(parent=usr.ID, index=tk.END, iid=str(usr.ID)+"-E", text="Enroll Face of "+sfname)
    #tv.insert(parent=usr.ID, index=tk.END, iid=str(usr.ID)+"-D", text="Delete Face of "+sfname)

tv.bind("<Button-1>",selectedrow)



tv.pack(fill=tk.BOTH, expand=True)


root.mainloop()
