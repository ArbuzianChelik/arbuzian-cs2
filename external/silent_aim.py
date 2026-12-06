import time
import threading
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL('user32', use_last_error=True)
VK_LBUTTON = 0x01
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_MOVE = 0x0001
M_YAW = 0.022
VIEW_ANGLES_QANGLE_OFFSET = 0x1C
VIEW_ANGLES_MIRRORS = (0x4C8, 0x570)

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT)]

user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT

def _send_move_split(dx, dy, chunk=1000):
    while dx or dy:
        cx = max(-chunk, min(chunk, int(dx)))
        cy = max(-chunk, min(chunk, int(dy)))
        if cx == 0 and cy == 0:
            break
        inp = INPUT(type=0, mi=MOUSEINPUT(dx=cx, dy=cy, dwFlags=MOUSEEVENTF_MOVE))
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        dx -= cx
        dy -= cy
    if dx or dy:
        time.sleep(0.001)

def _send_click(down):
    inp = INPUT(type=0, mi=MOUSEINPUT(dwFlags=MOUSEEVENTF_LEFTDOWN if down else MOUSEEVENTF_LEFTUP))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

class SilentAim:
    def __init__(self, mem, offset):
        self.mem = mem
        self.client = mem.client_base
        self.off = offset
        self.fov = 15.0
        self.use_360 = False
        self.visible_only = True
        self.hold_s = 0.020
        self.rcs_strength = 1.0
        self.rcs_start_bullet = 1
        self._lock = threading.Lock()
        self._targets = []
        self._sens = 2.0
        self._punch = (0.0, 0.0)
        self._shots = 0
        self._enabled = False
        self._active_ok = False
        self._running = False
        self._thread = None
        self._restore_at = 0.0
        self._pending_reverse = (0, 0)
        self._armed = True
        self.snaps = 0

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        print("[Silent] worker @1250Hz (mouse-flick mode)")

    def stop(self):
        self._running = False

    def is_active(self):
        return self._restore_at > time.time()

    def publish(self, targets, sens, punch, shots, enabled, active_ok=True):
        with self._lock:
            self._targets = targets
            self._sens = sens if sens > 0.1 else 2.0
            self._punch = punch
            self._shots = shots
            self._enabled = enabled
            self._active_ok = active_ok

    def _read_angles(self):
        try:
            ptr = self.mem.read_pointer(self.client + self.off.dwViewAngles)
            if not ptr:
                return (0.0, 0.0)
            yaw = self.mem.read_float(ptr + VIEW_ANGLES_QANGLE_OFFSET)
            pitch = self.mem.read_float(ptr + VIEW_ANGLES_QANGLE_OFFSET + 4)
            if not (-720 <= yaw <= 720):
                yaw = 0.0
            if not (-180 <= pitch <= 180):
                pitch = 0.0
            return (yaw % 360.0, pitch)
        except OSError:
            return (0.0, 0.0)

    def _loop(self):
        while self._running:
            now = time.time()
            if self._restore_at > 0 and now >= self._restore_at:
                rx, ry = self._pending_reverse
                if rx or ry:
                    _send_move_split(rx, ry)
                self._pending_reverse = (0, 0)
                self._restore_at = 0.0
                self._armed = True
            time.sleep(0.0008)

    def trigger(self, fg_ok):
        if not self._enabled or not self._active_ok or not fg_ok:
            return
        if not self._armed:
            return
        with self._lock:
            if not self._targets:
                return
            yaw, pitch, dist = min(self._targets, key=lambda t: t[2])
            sens = self._sens
            punch = self._punch
            shots = self._shots
            rcs = self.rcs_strength
            rcs_start = self.rcs_start_bullet
        if shots >= rcs_start and rcs > 0.01:
            px, py = punch
            pitch -= px * rcs
            yaw -= py * rcs
        dx = int(round(yaw / (M_YAW * sens)))
        dy = int(round(pitch / (M_YAW * sens)))
        if dx == 0 and dy == 0:
            return
        _send_move_split(dx, dy)
        _send_click(True)
        self._pending_reverse = (-dx, -dy)
        self._restore_at = time.time() + self.hold_s
        self._armed = False
        self.snaps += 1