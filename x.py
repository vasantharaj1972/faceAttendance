import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb


# Create main window
root = tk.Tk()
root.title("Treeview Example")
root.geometry("400x250")

# Create Treeview widget
tree = ttk.Treeview(root, columns=("ID", "Name", "Age"), show="headings")

# Define column headings
tree.heading("ID", text="ID")
tree.heading("Name", text="Name")
tree.heading("Age", text="Age")

# Set column width
tree.column("ID", width=50, anchor="center")
tree.column("Name", width=150)
tree.column("Age", width=50, anchor="center")

# Insert data into Treeview
tree.insert("", "end", values=(1, "Alice", 25))
tree.insert("", "end", values=(2, "Bob", 30))
tree.insert("", "end", values=(3, "Charlie", 22))

# Pack the Treeview
tree.pack(pady=10, fill="both", expand=True)

root.mainloop()