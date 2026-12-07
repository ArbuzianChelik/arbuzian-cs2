import os
import sys
import subprocess
import tkinter as tk
import customtkinter as ctk
import psutil

ctk.set_appearance_mode("dark")

ACCENT = "#22c55e"
ACCENT_DIM = "#166534"
ACCENT_HOVER = "#4ade80"
BG = "#080f08"
CARD = "#0f1a10"
BORDER = "#1e2e20"
TEXT = "#e8f5e8"
SUBTEXT = "#7a8f7a"

# --- ЛОГИКА ПРОВЕРКИ КЛЮЧА ---
def get_user_hash(username):
    return sum(ord(c) for c in username)

def validate_key(username, key_input):
    username = username.strip()
    key_input = key_input.strip().upper()
    
    if len(username) < 3 or not key_input.startswith("ARBZ-"):
        return False
    
    parts = key_input.split("-")
    if len(parts) != 3:
        return False
        
    try:
        x = int(parts[1])
        y = int(parts[2])
    except ValueError:
        return False
        
    if len(parts[1]) != 4 or len(parts[2]) != 4:
        return False
        
    user_hash = get_user_hash(username)
    # Формула: YYYY = (XXXX * 73 + 1337 + user_hash) % 10000
    expected_y = (x * 73 + 1337 + user_hash) % 10000
    return y == expected_y


class AuthWindow:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Arbuzian Auth")
        self.root.configure(fg_color=BG)
        self.root.resizable(False, False)
        self.center_window(360, 320)
        self.authenticated = False
        self._build()
        self.root.mainloop()

    def center_window(self, w, h):
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build(self):
        ctk.CTkLabel(self.root, text="🍉 AUTHENTICATION",
                     font=ctk.CTkFont("Segoe UI Emoji", 20, "bold"),
                     text_color=ACCENT).pack(pady=(25, 5))
                     
        ctk.CTkLabel(self.root, text="Введите логин и ключ:",
                     font=ctk.CTkFont("Segoe UI", 12),
                     text_color=TEXT).pack(pady=(0, 10))

        self.login_entry = ctk.CTkEntry(self.root, width=280, height=36,
                                  placeholder_text="Ваш логин",
                                  fg_color=CARD, border_color=BORDER,
                                  justify="center", font=ctk.CTkFont("Segoe UI", 13))
        self.login_entry.pack(pady=5)

        self.key_entry = ctk.CTkEntry(self.root, width=280, height=36,
                                  placeholder_text="ARBZ-XXXX-YYYY",
                                  fg_color=CARD, border_color=BORDER,
                                  justify="center", font=ctk.CTkFont("Consolas", 13))
        self.key_entry.pack(pady=5)

        self.msg_label = ctk.CTkLabel(self.root, text="", text_color="#ff4444",
                                      font=ctk.CTkFont("Segoe UI", 11))
        self.msg_label.pack(pady=2)

        btn = ctk.CTkButton(self.root, text="Активировать",
                            fg_color=ACCENT_DIM, hover_color=ACCENT,
                            height=38, width=280,
                            font=ctk.CTkFont("Segoe UI", 13, "bold"),
                            command=self.check)
        btn.pack(pady=10)
        
        self.key_entry.bind("<Return>", lambda e: self.check())

    def check(self):
        username = self.login_entry.get()
        key = self.key_entry.get()
        
        if validate_key(username, key):
            self.msg_label.configure(text="Успешно!", text_color=ACCENT)
            with open("license.key", "w") as f:
                f.write(f"{username.strip()}|{key.strip().upper()}")
            self.root.after(500, self.success)
        else:
            self.msg_label.configure(text="Неверный логин или ключ!", text_color="#ff4444")

    def success(self):
        self.authenticated = True
        self.root.destroy()


class Loader:
    def __init__(self):
        if not self._check_saved_key():
            auth = AuthWindow()
            if not auth.authenticated:
                sys.exit(0)

        self.root = ctk.CTk()
        self.root.title("Arbuzian Loader")
        self.root.configure(fg_color=BG)
        self.root.resizable(False, False)
        self.center_window(self.root, 480, 420)

        self.proc_ext = None
        self.proc_int = None
        self._build()
        self.root.mainloop()

    def _check_saved_key(self):
        if os.path.exists("license.key"):
            with open("license.key", "r") as f:
                lines = f.read().strip()
                if "|" in lines:
                    user, key = lines.split("|")
                    return validate_key(user, key)
        return False

    def center_window(self, window, width, height):
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f"{width}x{height}+{x}+{y}")

    def _build(self):
        ctk.CTkLabel(self.root, text="🍉 ARBUZIAN", font=ctk.CTkFont("Segoe UI Emoji", 32, "bold"), text_color=ACCENT).pack(pady=(30, 2))
        ctk.CTkLabel(self.root, text="CS2 Cheat Loader (Authorized)", font=ctk.CTkFont("Segoe UI", 13), text_color=SUBTEXT).pack(pady=(0, 20))

        card = ctk.CTkFrame(self.root, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
        card.pack(fill="x", padx=40, pady=8)

        self.btn_ext = ctk.CTkButton(card, text="🚀 Launch External", font=ctk.CTkFont("Segoe UI", 15, "bold"), fg_color=ACCENT_DIM, hover_color=ACCENT, height=50, corner_radius=8, command=self.launch_ext)
        self.btn_ext.pack(fill="x", padx=16, pady=(16, 10))

        self.btn_int = ctk.CTkButton(card, text="🔧 Inject Internal (C++)", font=ctk.CTkFont("Segoe UI", 15, "bold"), fg_color="#1a1a1a", hover_color="#2a2a2a", text_color=SUBTEXT, height=50, corner_radius=8, command=self.launch_int)
        self.btn_int.pack(fill="x", padx=16, pady=(0, 10))

        self.btn_kill = ctk.CTkButton(card, text="⛔ Stop / Unload All", font=ctk.CTkFont("Segoe UI", 14, "bold"), fg_color="#4a1515", hover_color="#7a2020", text_color="#ff8888", height=40, corner_radius=8, command=self.kill_all)
        self.btn_kill.pack(fill="x", padx=16, pady=(5, 16))

        self.status_lbl = ctk.CTkLabel(self.root, text="Ready", text_color=SUBTEXT)
        self.status_lbl.pack(side="bottom", pady=10)
        self.update_status()

    def launch_ext(self):
        if self.proc_ext and self.proc_ext.poll() is None: return
        try:
            self.proc_ext = subprocess.Popen([sys.executable, "main.py"], cwd="external", creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="red")

    def launch_int(self):
        if self.proc_int and self.proc_int.poll() is None: return
        path = os.path.join("internal", "injector.py")
        if not os.path.exists(path):
            self.status_lbl.configure(text="Internal not compiled yet!", text_color="orange")
            return
        try:
            self.proc_int = subprocess.Popen([sys.executable, "injector.py"], cwd="internal", creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception as e:
            self.status_lbl.configure(text=f"Error: {e}", text_color="red")

    def kill_all(self):
        if self.proc_ext and self.proc_ext.poll() is None:
            self.proc_ext.terminate()
            self.proc_ext = None
        if self.proc_int and self.proc_int.poll() is None:
            self.proc_int.terminate()
            self.proc_int = None
        self.status_lbl.configure(text="All processes stopped", text_color=ACCENT)

    def update_status(self):
        ext_alive = self.proc_ext and self.proc_ext.poll() is None
        int_alive = self.proc_int and self.proc_int.poll() is None
        if ext_alive and int_alive: self.status_lbl.configure(text="● External + Internal Running", text_color=ACCENT)
        elif ext_alive: self.status_lbl.configure(text="● External Running", text_color=ACCENT)
        elif int_alive: self.status_lbl.configure(text="● Internal Injected", text_color=ACCENT)
        else: self.status_lbl.configure(text="Ready", text_color=SUBTEXT)
        self.root.after(1000, self.update_status)

if __name__ == "__main__":
    Loader()