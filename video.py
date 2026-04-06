import tkinter as tk
from tkinter import ttk

root = tk.Tk()
root.geometry("500x300")

style = ttk.Style()
style.configure("Treeview", rowheight=30)  # Set row height

tree = ttk.Treeview(root, columns=("Name", "Age"), show="headings",selectmode=tk.BROWSE)

tree.heading("Name", text="Name")
tree.heading("Age", text="Age")

tree.column("Name", width=150)  # Set column width
tree.column("Age", width=100)

tree.insert("", "end", values=("Alice", 25))
tree.insert("", "end", values=("Bob", 30))

tree.pack(expand=True, fill="both")

root.mainloop()