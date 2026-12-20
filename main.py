"""
REX-X Banana Auto Clicker
Windows 10/11 | Python 3.10+
Uses RegisterHotKey and SendInput (Windows native APIs).
"""
from __future__ import annotations

import ctypes
import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

if sys.platform != "win32":
    raise SystemExit("REX-X Banana Auto Clicker is a Windows-only application.")

from ctypes import wintypes

APP_NAME = "REX-X Banana Auto Clicker"
MUTEX_NAME = r"Local\REXX_Banana_Auto_Clicker_Single_Instance"
HOTKEY_ID_F6 = 0xB601
HOTKEY_ID_F7 = 0xB702
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
PM_REMOVE = 0x0001
VK_F6 = 0x75
VK_F7 = 0x76
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

logging.basicConfig(
    filename=os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "rex_x_clicker.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]

class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", INPUT_UNION)]

class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND), ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM), ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD), ("pt", POINT),
    ]

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.GetLastError.restype = wintypes.DWORD
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

def native_left_click() -> None:
    """Send one left-button click at the current cursor position."""
    events = (INPUT * 2)()
    events[0].type = INPUT_MOUSE
    events[0].mi = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTDOWN, 0, None)
    events[1].type = INPUT_MOUSE
    events[1].mi = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTUP, 0, None)
    sent = user32.SendInput(2, events, ctypes.sizeof(INPUT))
    if sent != 2:
        raise ctypes.WinError(ctypes.get_last_error())

class GlobalHotkeys:
    """Registers F6/F7 on a dedicated Windows message-loop thread."""
    WM_QUIT = 0x0012

    def __init__(self, event_queue):
        self.event_queue = event_queue
        self.ready = threading.Event()
        self.thread_id = 0
        self.error = None
        self.thread = threading.Thread(target=self._run, name="REXXGlobalHotkeys", daemon=True)
        self.thread.start()
        if not self.ready.wait(3):
            raise RuntimeError("Global hotkey thread did not initialize.")
        if self.error:
            raise RuntimeError(self.error)

    def _run(self):
        self.thread_id = kernel32.GetCurrentThreadId()
        f6 = f7 = False
        try:
            if not user32.RegisterHotKey(None, HOTKEY_ID_F6, MOD_NOREPEAT, VK_F6):
                raise ctypes.WinError(ctypes.get_last_error())
            f6 = True
            if not user32.RegisterHotKey(None, HOTKEY_ID_F7, MOD_NOREPEAT, VK_F7):
                raise ctypes.WinError(ctypes.get_last_error())
            f7 = True
            self.ready.set()
            msg = MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    self.event_queue.put(("hotkey", int(msg.wParam)))
        except Exception as exc:
            self.error = f"Could not register global F6/F7 hotkeys: {exc}"
            self.ready.set()
            self.event_queue.put(("error", self.error))
        finally:
            if f6:
                user32.UnregisterHotKey(None, HOTKEY_ID_F6)
            if f7:
                user32.UnregisterHotKey(None, HOTKEY_ID_F7)

    def close(self):
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, self.WM_QUIT, 0, 0)
        self.thread.join(timeout=1.5)


class ClickEngine:
    def __init__(self, on_count):
        self._on_count = on_count
        self._stop = threading.Event()
        self._active = threading.Event()
        self._thread = threading.Thread(target=self._run, name="REXXClickEngine", daemon=True)
        self._thread.start()
        self.total = 0
        self.interval_ms = 100
        self.error_queue = queue.Queue()

    @property
    def active(self):
        return self._active.is_set()

    def start(self):
        self._active.set()

    def stop(self):
        self._active.clear()

    def toggle(self):
        if self.active:
            self.stop()
        else:
            self.start()

    def close(self):
        self._stop.set()
        self._active.clear()
        self._thread.join(timeout=1.5)

    def _run(self):
        while not self._stop.is_set():
            if not self._active.wait(timeout=0.1):
                continue
            try:
                native_left_click()
                self.total += 1
                self._on_count(self.total)
            except Exception as exc:
                self._active.clear()
                self.error_queue.put(str(exc))
                logging.exception("Mouse click failed")
            delay = max(0.010, min(1.000, self.interval_ms / 1000.0))
            self._stop.wait(delay)

class BananaClickerApp:
    BG = "#090B16"
    PANEL = "#121629"
    PANEL_2 = "#191E36"
    TEXT = "#F3F5FF"
    MUTED = "#929BB8"
    BLUE = "#39B8FF"
    PURPLE = "#9B6CFF"
    GREEN = "#45E0A8"
    RED = "#FF5F7A"

    def __init__(self, root, mutex_handle):
        self.root = root
        self.mutex_handle = mutex_handle
        self.count_queue = queue.Queue()
        self.hotkey_queue = queue.Queue()
        self.engine = ClickEngine(self.count_queue.put)
        self.closing = False
        self._build_ui()
        self.hotkeys = GlobalHotkeys(self.hotkey_queue)
        self.root.after(40, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)

    def _build_ui(self):
        self.root.title(APP_NAME)
        self.root.geometry("520x470")
        self.root.minsize(480, 440)
        self.root.configure(bg=self.BG)
        # Use Tk default font in the option database; explicit widgets set Segoe UI safely.

        outer = tk.Frame(self.root, bg=self.BG, padx=24, pady=22)
        outer.pack(fill="both", expand=True)
        header = tk.Frame(outer, bg=self.BG)
        header.pack(fill="x")
        tk.Label(header, text="REX-X", fg=self.BLUE, bg=self.BG,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(header, text="BANANA AUTO CLICKER", fg=self.TEXT, bg=self.BG,
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(2, 0))
        tk.Label(header, text="PRECISION CLICK CONTROL  /  WINDOWS NATIVE INPUT",
                 fg=self.MUTED, bg=self.BG, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(3, 15))

        panel = tk.Frame(outer, bg=self.PANEL, padx=18, pady=17,
                         highlightthickness=1, highlightbackground="#282F50")
        panel.pack(fill="x")
        status_row = tk.Frame(panel, bg=self.PANEL)
        status_row.pack(fill="x")
        tk.Label(status_row, text="CLICK ENGINE", fg=self.MUTED, bg=self.PANEL,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.status_dot = tk.Label(status_row, text="●", fg=self.RED, bg=self.PANEL,
                                   font=("Segoe UI", 13))
        self.status_dot.pack(side="right")
        self.status_var = tk.StringVar(value="STOPPED")
        tk.Label(panel, textvariable=self.status_var, fg=self.TEXT, bg=self.PANEL,
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(8, 14))

        stats = tk.Frame(panel, bg=self.PANEL_2, padx=13, pady=10)
        stats.pack(fill="x")
        tk.Label(stats, text="TOTAL CLICKS", fg=self.MUTED, bg=self.PANEL_2,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.count_var = tk.StringVar(value="0")
        tk.Label(stats, textvariable=self.count_var, fg=self.BLUE, bg=self.PANEL_2,
                 font=("Segoe UI", 23, "bold")).pack(anchor="w")

        speed = tk.Frame(outer, bg=self.BG)
        speed.pack(fill="x", pady=(18, 8))
        tk.Label(speed, text="CLICK INTERVAL", fg=self.TEXT, bg=self.BG,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        self.interval_var = tk.IntVar(value=100)
        self.interval_label = tk.Label(speed, text="100 ms", fg=self.PURPLE, bg=self.BG,
                                       font=("Segoe UI", 11, "bold"))
        self.interval_label.pack(side="right")
        self.scale = tk.Scale(outer, from_=10, to=1000, orient="horizontal",
                              variable=self.interval_var, command=self._speed_changed,
                              showvalue=False, resolution=10, bg=self.BG, fg=self.TEXT,
                              troughcolor="#252B49", activebackground=self.PURPLE,
                              highlightthickness=0, bd=0)
        self.scale.pack(fill="x")
        tk.Label(outer, text="10 ms  ·  FASTER                                      1000 ms  ·  SLOWER",
                 fg=self.MUTED, bg=self.BG, font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 16))

        buttons = tk.Frame(outer, bg=self.BG)
        buttons.pack(fill="x")
        self.start_button = tk.Button(buttons, text="▶   START", command=self.start,
                                      bg="#174C68", fg="#EAF8FF", activebackground="#216A8E",
                                      activeforeground="white", relief="flat", bd=0,
                                      font=("Segoe UI", 11, "bold"), padx=15, pady=12, cursor="hand2")
        self.start_button.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.stop_button = tk.Button(buttons, text="■   STOP", command=self.stop,
                                     bg="#39233F", fg="#F5E9FF", activebackground="#59315F",
                                     activeforeground="white", relief="flat", bd=0,
                                     font=("Segoe UI", 11, "bold"), padx=15, pady=12, cursor="hand2")
        self.stop_button.pack(side="left", fill="x", expand=True, padx=(6, 0))

        footer = tk.Frame(outer, bg=self.BG)
        footer.pack(fill="x", pady=(18, 0))
        tk.Label(footer, text="F6  TOGGLE CLICKING", fg=self.BLUE, bg=self.BG,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(footer, text="F7  EXIT APP", fg=self.PURPLE, bg=self.BG,
                 font=("Segoe UI", 9, "bold")).pack(side="right")
        tk.Label(outer, text="Clicks are sent at your live cursor position. Move away to stop targeting.",
                 fg=self.MUTED, bg=self.BG, font=("Segoe UI", 8), wraplength=450,
                 justify="left").pack(anchor="w", pady=(14, 0))

    def _speed_changed(self, _value):
        value = int(self.interval_var.get())
        self.engine.interval_ms = max(10, min(1000, value))
        self.interval_label.config(text=f"{self.engine.interval_ms} ms")

    def start(self):
        self.engine.start()
        self._set_status(True)

    def stop(self):
        self.engine.stop()
        self._set_status(False)

    def _set_status(self, active):
        self.status_var.set("CLICKING ACTIVE" if active else "STOPPED")
        self.status_dot.config(fg=self.GREEN if active else self.RED)

    def _poll(self):
        if self.closing:
            return
        try:
            while True:
                kind, value = self.hotkey_queue.get_nowait()
                if kind == "hotkey" and value == HOTKEY_ID_F6:
                    self.engine.toggle()
                    self._set_status(self.engine.active)
                elif kind == "hotkey" and value == HOTKEY_ID_F7:
                    self.exit_app()
                    return
                elif kind == "error":
                    messagebox.showerror(APP_NAME, value)
        except queue.Empty:
            pass
        try:
            while True:
                self.count_var.set(f"{self.count_queue.get_nowait():,}")
        except queue.Empty:
            pass
        try:
            error = self.engine.error_queue.get_nowait()
            self._set_status(False)
            messagebox.showerror(APP_NAME, f"Windows could not send the mouse click:\n{error}")
        except queue.Empty:
            pass
        self.root.after(40, self._poll)

    def exit_app(self):
        if self.closing:
            return
        self.closing = True
        if hasattr(self, "hotkeys"):
            self.hotkeys.close()
        self.engine.close()
        if self.mutex_handle:
            kernel32.CloseHandle(self.mutex_handle)
        self.root.destroy()

def main():
    mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not mutex:
        messagebox.showerror(APP_NAME, "Could not create the single-instance lock.")
        return
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        kernel32.CloseHandle(mutex)
        temp = tk.Tk()
        temp.withdraw()
        messagebox.showinfo(APP_NAME, "REX-X Banana Auto Clicker is already running.")
        temp.destroy()
        return
    root = tk.Tk()
    try:
        BananaClickerApp(root, mutex)
    except Exception as exc:
        kernel32.CloseHandle(mutex)
        root.destroy()
        logging.exception("Application startup failed")
        messagebox.showerror(APP_NAME, f"Startup failed:\n{exc}\n\nCheck rex_x_clicker.log.")
        return
    root.mainloop()

if __name__ == "__main__":
    main()
