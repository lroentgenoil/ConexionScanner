import tkinter as tk
from tkinter import ttk, messagebox
import os, sys

class AppView:

    def __init__(self, start_server_callback, test_scan_callback, exit_callback):
        self.start_server_callback = start_server_callback
        self.test_scan_callback = test_scan_callback
        self.exit_callback = exit_callback

        self.root = tk.Tk()
        self.root.title("ConexionScaner")
        self.root.protocol("WM_DELETE_WINDOW", self.exit_callback)

        # Icono
        icon_path = self.resource_path("assets/icon.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except:
                pass

        # UI Base
        self.root.geometry("160x100")
        self.root.resizable(False, False)

        self.canvas_icon = tk.Canvas(self.root, width=15, height=15)
        self.canvas_icon.grid(column=1, row=0, padx=10, pady=10)

        # Luz de estado
        self.circulo = self.canvas_icon.create_oval(5, 5, 11, 11, fill="red", outline="red", width=2)

        frame_botones = ttk.Frame(self.root)
        frame_botones.grid(row=0, column=0, padx=10, pady=10, sticky='n')

        self.btn_start = ttk.Button(frame_botones, text="Iniciar Servidor", command=self.start_server)
        self.btn_start.grid(row=1, column=0, padx=5, pady=5)

        self.btn_test = ttk.Button(frame_botones, text="Probar Scanner", command=self.test_scan)
        self.btn_test.grid(row=2, column=0, padx=5, pady=5)

    # Métodos de UI ===========================

    def start_server(self):
        self.start_server_callback()
        self.set_indicator("green")
        messagebox.showinfo("Servidor", "Servidor iniciado")

    def test_scan(self):
        self.test_scan_callback()

    def set_indicator(self, color):
        self.canvas_icon.itemconfig(self.circulo, fill=color, outline=color)

    def run(self):
        self.root.mainloop()

    @staticmethod
    def resource_path(relative_path):
        if hasattr(sys, '_MEIPASS'):  # PyInstaller
            return os.path.join(sys._MEIPASS, relative_path)
        return os.path.join(os.path.abspath("."), relative_path)
