"""
Simple Tkinter GUI for the password generator.
Run with: python password_gui.py
"""
import tkinter as tk
from tkinter import ttk, messagebox
from password_generator import generate_password


def copy_to_clipboard(root, text_var):
    root.clipboard_clear()
    root.clipboard_append(text_var.get())
    root.update()  # now it stays on the clipboard after the window is closed


def generate_and_display(length_var, upper_var, num_var, special_var, result_var):
    try:
        length = int(length_var.get())
        if not (1 <= length <= 256):
            raise ValueError("Length must be between 1 and 256")
    except ValueError as e:
        messagebox.showerror("Invalid length", str(e))
        return

    password = generate_password(
        length=length,
        use_uppercase=bool(upper_var.get()),
        use_numbers=bool(num_var.get()),
        use_special_chars=bool(special_var.get()),
    )
    result_var.set(password)


def build_gui():
    root = tk.Tk()
    root.title("Password Generator")
    root.resizable(False, False)

    main = ttk.Frame(root, padding=12)
    main.grid(row=0, column=0, sticky=("N", "W", "E", "S"))

    ttk.Label(main, text="Password length:").grid(row=0, column=0, sticky="W")
    length_var = tk.StringVar(value="12")
    length_spin = ttk.Spinbox(main, from_=1, to=256, textvariable=length_var, width=6)
    length_spin.grid(row=0, column=1, sticky="W")

    upper_var = tk.IntVar(value=1)
    num_var = tk.IntVar(value=1)
    special_var = tk.IntVar(value=1)

    ttk.Checkbutton(main, text="Include uppercase", variable=upper_var).grid(row=1, column=0, columnspan=2, sticky="W")
    ttk.Checkbutton(main, text="Include numbers", variable=num_var).grid(row=2, column=0, columnspan=2, sticky="W")
    ttk.Checkbutton(main, text="Include special chars", variable=special_var).grid(row=3, column=0, columnspan=2, sticky="W")

    result_var = tk.StringVar()
    ttk.Label(main, text="Generated password:").grid(row=4, column=0, sticky="W", pady=(8, 0))
    result_entry = ttk.Entry(main, textvariable=result_var, width=40)
    result_entry.grid(row=5, column=0, columnspan=2, sticky="W")

    generate_btn = ttk.Button(
        main,
        text="Generate",
        command=lambda: generate_and_display(length_var, upper_var, num_var, special_var, result_var),
    )
    generate_btn.grid(row=6, column=0, pady=(10, 0), sticky="W")

    copy_btn = ttk.Button(
        main,
        text="Copy",
        command=lambda: copy_to_clipboard(root, result_var),
    )
    copy_btn.grid(row=6, column=1, pady=(10, 0), sticky="E")

    # Allow pressing Enter to generate
    root.bind("<Return>", lambda e: generate_and_display(length_var, upper_var, num_var, special_var, result_var))

    root.mainloop()


if __name__ == "__main__":
    build_gui()
