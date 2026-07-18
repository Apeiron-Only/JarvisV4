#computer_settings.py
import json
import os
import re
import sys
import time
import subprocess
import platform
import shutil
import unicodedata
from pathlib import Path

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE    = 0.05
    _PYAUTOGUI = True
except ImportError:
    _PYAUTOGUI = False

try:
    import pyperclip
    _PYPERCLIP = True
except ImportError:
    _PYPERCLIP = False

try:
    import psutil
    _PSUTIL = True
except ImportError:
    _PSUTIL = False

_OS = platform.system()  # "Windows" | "Darwin" | "Linux"

if _OS == "Windows":
    _WIN_HIDE: dict = {"creationflags": subprocess.CREATE_NO_WINDOW}
else:
    _WIN_HIDE: dict = {}

def _require_pyautogui():
    if not _PYAUTOGUI:
        raise RuntimeError("pyautogui is not installed. Run: pip install pyautogui")


def _fold(text: str) -> str:
    text = (text or "").lower().strip()
    text = text.translate(str.maketrans({
        "ı": "i", "ğ": "g", "ü": "u", "ş": "s", "ö": "o", "ç": "c",
    }))
    text = text.translate(str.maketrans({"ı": "i", "ğ": "g", "ü": "u", "ş": "s", "ö": "o", "ç": "c"}))
    text = re.sub(r"\s+", " ", text)
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", _fold(text))


def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

def _get_api_key() -> str:
    path = _get_base_dir() / "config" / "api_keys.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]

def _get_macos_wifi_interface() -> str:
    try:
        result = subprocess.run(
            ["networksetup", "-listallhardwareports"],
            capture_output=True, text=True, timeout=5
        )
        lines = result.stdout.splitlines()
        for i, line in enumerate(lines):
            if "Wi-Fi" in line or "AirPort" in line:
                for j in range(i, min(i + 4, len(lines))):
                    if lines[j].startswith("Device:"):
                        return lines[j].split(":", 1)[1].strip()
    except Exception:
        pass
    return "en0" 

def volume_up():
    if _OS == "Windows":
        _windows_volume_key(0xAF, presses=5)
    elif _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            "set volume output volume (output volume of (get volume settings) + 10)"],
            capture_output=True)
    else:
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"],
            capture_output=True)

def volume_down():
    if _OS == "Windows":
        _windows_volume_key(0xAE, presses=5)
    elif _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            "set volume output volume (output volume of (get volume settings) - 10)"],
            capture_output=True)
    else:
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"],
            capture_output=True)

def volume_mute():
    if _OS == "Windows":
        _windows_volume_key(0xAD, presses=1)
    elif _OS == "Darwin":
        subprocess.run(["osascript", "-e", "set volume with output muted"],
            capture_output=True)
    else:
        subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"],
            capture_output=True)

def _parse_percent(value, default: int = 50) -> int:
    match = re.search(r"\d{1,3}", str(value))
    return max(0, min(100, int(match.group(0)))) if match else default

def _windows_endpoint_volume():
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    device = AudioUtilities.GetSpeakers()
    endpoint = getattr(device, "EndpointVolume", None)
    if endpoint is not None:
        return endpoint
    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))

def volume_get() -> int | None:
    if _OS == "Windows":
        try:
            vol = _windows_endpoint_volume()
            return round(float(vol.GetMasterVolumeLevelScalar()) * 100)
        except Exception as e:
            print(f"[Settings] volume_get failed: {e}")
            return None
    return None

def volume_set(value: int):
    value = _parse_percent(value)
    if _OS == "Windows":
        try:
            vol = _windows_endpoint_volume()
            vol.SetMute(0, None)
            vol.SetMasterVolumeLevelScalar(value / 100, None)
            time.sleep(0.12)
            actual = volume_get()
            if actual is not None and actual != value:
                vol.SetMasterVolumeLevelScalar(value / 100, None)
                time.sleep(0.12)
            return
        except Exception as e:
            print(f"[Settings] pycaw failed, using keypress fallback: {e}")
            current = volume_get()
            if current is not None:
                diff = value - current
                key = 0xAF if diff > 0 else 0xAE
                _windows_volume_key(key, presses=max(1, abs(diff) // 2))
            else:
                _windows_volume_key(0xAE, presses=60)
                if value > 0:
                    _windows_volume_key(0xAF, presses=max(1, round(value / 2)))
            return
    if _OS == "Darwin":
        subprocess.run(["osascript", "-e", f"set volume output volume {value}"], capture_output=True)
        return
    subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{value}%"], capture_output=True)

def volume_mute_set(muted: bool):
    if _OS == "Windows":
        try:
            vol = _windows_endpoint_volume()
            vol.SetMute(1 if muted else 0, None)
            return
        except Exception as e:
            print(f"[Settings] mute_set failed: {e}")
    volume_mute()

def _windows_volume_key(vk_code: int, presses: int = 1):
    try:
        import ctypes
        user32 = ctypes.windll.user32
        for _ in range(max(1, presses)):
            user32.keybd_event(vk_code, 0, 0, 0)
            user32.keybd_event(vk_code, 0, 2, 0)
            time.sleep(0.03)
    except Exception:
        key = {0xAF: "volumeup", 0xAE: "volumedown", 0xAD: "volumemute"}[vk_code]
        for _ in range(max(1, presses)):
            pyautogui.press(key)

def brightness_up():
    if _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell application "System Events" to key code 144'],
            capture_output=True)
    elif _OS == "Linux":
        if subprocess.run(["which", "brightnessctl"],
                capture_output=True).returncode == 0:
            subprocess.run(["brightnessctl", "set", "+10%"], capture_output=True)
        else:
            subprocess.run(
                'xrandr --output $(xrandr | grep " connected" | head -1 | cut -d " " -f1)'
                ' --brightness $(python3 -c "import subprocess; '
                'b=float(subprocess.check_output([\"xrandr\",\"--verbose\"]).decode()'
                '.split(\"Brightness:\")[1].split()[0]); print(min(1.0,b+0.1))")',
                shell=True, capture_output=True
            )
    else:
        try:
            subprocess.run(
                ["powershell", "-Command",
                 "(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightnessMethods)"
                 ".WmiSetBrightness(1, [math]::Min(100, "
                 "(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightness).CurrentBrightness + 10))"],
                capture_output=True, timeout=5, **_WIN_HIDE
            )
        except Exception as e:
            print(f"[Settings] Brightness up failed on Windows: {e}")

def brightness_down():
    if _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell application "System Events" to key code 145'],
            capture_output=True)
    elif _OS == "Linux":
        if subprocess.run(["which", "brightnessctl"],
                capture_output=True).returncode == 0:
            subprocess.run(["brightnessctl", "set", "10%-"], capture_output=True)
        else:
            subprocess.run(
                'xrandr --output $(xrandr | grep " connected" | head -1 | cut -d " " -f1)'
                ' --brightness $(python3 -c "import subprocess; '
                'b=float(subprocess.check_output([\"xrandr\",\"--verbose\"]).decode()'
                '.split(\"Brightness:\")[1].split()[0]); print(max(0.1,b-0.1))")',
                shell=True, capture_output=True
            )
    else:
        try:
            subprocess.run(
                ["powershell", "-Command",
                 "(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightnessMethods)"
                 ".WmiSetBrightness(1, [math]::Max(0, "
                 "(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightness).CurrentBrightness - 10))"],
                capture_output=True, timeout=5, **_WIN_HIDE
            )
        except Exception as e:
            print(f"[Settings] Brightness down failed on Windows: {e}")

def close_app():
    if _OS == "Darwin": pyautogui.hotkey("command", "q")
    else:               pyautogui.hotkey("alt", "f4")

_PROCESS_ALIASES = {
    "brave": ["brave.exe", "brave"],
    "chrome": ["chrome.exe", "chrome"],
    "edge": ["msedge.exe", "msedge"],
    "firefox": ["firefox.exe", "firefox"],
    "opera": ["opera.exe", "opera"],
    "discord": ["discord.exe", "discord"],
    "spotify": ["spotify.exe", "spotify"],
    "notepad": ["notepad.exe", "notepad"],
    "uzak masaüstü bağlantısı": ["mstsc.exe", "mstsc"],
    "uzak masaustu baglantisi": ["mstsc.exe", "mstsc"],
    "remote desktop": ["mstsc.exe", "mstsc"],
    "remote desktop connection": ["mstsc.exe", "mstsc"],
}

_PROCESS_ALIASES.update({
    "task manager": ["taskmgr.exe", "taskmgr"],
    "görev yöneticisi": ["taskmgr.exe", "taskmgr"],
    "gorev yoneticisi": ["taskmgr.exe", "taskmgr"],
    "görseller": ["photos.exe", "microsoft.photos.exe", "applicationframehost.exe"],
    "gorseller": ["photos.exe", "microsoft.photos.exe", "applicationframehost.exe"],
    "fotoğraflar": ["photos.exe", "microsoft.photos.exe", "applicationframehost.exe"],
    "fotograflar": ["photos.exe", "microsoft.photos.exe", "applicationframehost.exe"],
    "photos": ["photos.exe", "microsoft.photos.exe", "applicationframehost.exe"],
    "dosya gezgini": ["explorer.exe", "explorer"],
    "explorer": ["explorer.exe", "explorer"],
    "uzak masaüstü bağlantısı": ["mstsc.exe", "mstsc"],
})

_TITLE_ALIASES = {
    "task manager": ["Task Manager", "Görev Yöneticisi"],
    "görev yöneticisi": ["Task Manager", "Görev Yöneticisi"],
    "gorev yoneticisi": ["Task Manager", "Görev Yöneticisi"],
    "discord": ["Discord"],
    "brave": ["YouTube", "Brave"],
    "görseller": ["Fotoğraflar", "Photos", "Görseller"],
    "gorseller": ["Fotoğraflar", "Photos", "Görseller"],
    "fotoğraflar": ["Fotoğraflar", "Photos", "Görseller"],
    "fotograflar": ["Fotoğraflar", "Photos", "Görseller"],
    "explorer": ["Dosya Gezgini", "File Explorer"],
    "dosya gezgini": ["Dosya Gezgini", "File Explorer"],
    "uzak masaüstü bağlantısı": ["Uzak Masaüstü Bağlantısı", "Remote Desktop Connection"],
    "uzak masaustu baglantisi": ["Uzak Masaüstü Bağlantısı", "Remote Desktop Connection"],
    "denetim masası": ["Denetim Masası", "Control Panel"],
    "denetim masasi": ["Denetim Masası", "Control Panel"],
}


def _canonical_app_name(app_name: str) -> str:
    raw = (app_name or "").strip()
    folded = _fold(raw)
    compact = _compact(raw)
    aliases = {
        "gorev yoneticisi": "görev yöneticisi",
        "gorevyoneticisi": "görev yöneticisi",
        "taskmanager": "task manager",
        "gorseller": "görseller",
        "fotograflar": "fotoğraflar",
        "dosyagezgini": "explorer",
        "tarayici": "brave",
        "browser": "brave",
    }
    return aliases.get(folded) or aliases.get(compact) or raw.lower()


def _activate_window_by_titles(titles: list[str]) -> bool:
    folded_titles = [_fold(t) for t in titles if t]
    if not folded_titles:
        return False
    try:
        import pygetwindow as gw
        for win in gw.getAllWindows():
            title = getattr(win, "title", "") or ""
            folded = _fold(title)
            if title and any(t in folded for t in folded_titles):
                try:
                    if getattr(win, "isMinimized", False):
                        win.restore()
                    win.activate()
                    time.sleep(0.2)
                    return True
                except Exception:
                    pass
    except Exception:
        pass
    if _OS == "Windows":
        for title in titles:
            try:
                safe_title = title.replace("'", "''")
                script = "$ws = New-Object -ComObject WScript.Shell; " + f"$ws.AppActivate('{safe_title}')"
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                    capture_output=True, text=True, timeout=3, **_WIN_HIDE
                )
                if "True" in (result.stdout + result.stderr):
                    time.sleep(0.2)
                    return True
            except Exception:
                pass
    return False


def close_app_by_name(app_name: str) -> str:
    app_name = _canonical_app_name(app_name)
    if not app_name:
        close_app()
        return "Aktif uygulama/pencere kapatıldı."

    wanted = set(_PROCESS_ALIASES.get(app_name, [app_name, f"{app_name}.exe"]))
    matches = []
    if _PSUTIL:
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                name = (proc.info.get("name") or "").lower()
                exe = Path(proc.info.get("exe") or "").name.lower()
                if name in wanted or exe in wanted or any(w in name for w in wanted if len(w) > 3):
                    matches.append(proc)
            except Exception:
                continue

    if not matches:
        titles = _TITLE_ALIASES.get(app_name, [app_name])
        if _activate_window_by_titles(titles):
            close_window() if app_name in ("görseller", "fotoğraflar", "explorer") else close_app()
            return f"{app_name} penceresi kapatıldı."
        return f"Çalışan uygulama/pencere bulunamadı: {app_name}"

    for proc in matches:
        try:
            proc.terminate()
        except Exception:
            pass
    gone, alive = psutil.wait_procs(matches, timeout=3)
    for proc in alive:
        try:
            proc.kill()
        except Exception:
            pass
    return f"{app_name} kapatıldı. Kapatılan işlem: {len(matches)}"

def close_window():
    if _OS == "Darwin":
        pyautogui.hotkey("command", "w")
        return
    try:
        import pygetwindow as gw
        win = gw.getActiveWindow()
        if win:
            win.close()
            time.sleep(0.15)
            return
    except Exception:
        pass
    pyautogui.hotkey("alt", "f4")

def full_screen():
    if _OS == "Darwin": pyautogui.hotkey("ctrl", "command", "f")
    else:               pyautogui.press("f11")

def minimize_window():
    if _OS == "Darwin": pyautogui.hotkey("command", "m")
    else:               pyautogui.hotkey("win", "down")

def maximize_window():
    if _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell application "System Events" to keystroke "f" '
            'using {control down, command down}'],
            capture_output=True)
    elif _OS == "Windows":
        try:
            import pygetwindow as gw
            win = gw.getActiveWindow()
            if win:
                if getattr(win, "isMinimized", False):
                    win.restore()
                    time.sleep(0.08)
                win.maximize()
                return
        except Exception:
            pass
        pyautogui.hotkey("win", "up")
    else:
        try:
            subprocess.run(["wmctrl", "-r", ":ACTIVE:", "-b", "add,maximized_vert,maximized_horz"],
                capture_output=True)
        except Exception:
            pyautogui.hotkey("super", "up")

def snap_left():
    if _OS == "Windows":
        pyautogui.hotkey("win", "left")
    elif _OS == "Linux":
        try:
            subprocess.run(["wmctrl", "-r", ":ACTIVE:", "-e", "0,0,0,960,1080"],
                capture_output=True)
        except Exception:
            pass

def snap_right():
    if _OS == "Windows":
        pyautogui.hotkey("win", "right")
    elif _OS == "Linux":
        try:
            subprocess.run(["wmctrl", "-r", ":ACTIVE:", "-e", "0,960,0,960,1080"],
                capture_output=True)
        except Exception:
            pass

def switch_window():
    if _OS == "Darwin": pyautogui.hotkey("command", "tab")
    else:               pyautogui.hotkey("alt", "tab")

def show_desktop():
    if _OS == "Darwin":   pyautogui.hotkey("fn", "f11")
    elif _OS == "Windows": pyautogui.hotkey("win", "d")
    else:                  pyautogui.hotkey("super", "d")

def open_task_manager():
    if _OS == "Windows":
        pyautogui.hotkey("ctrl", "shift", "esc")
    elif _OS == "Darwin":
        subprocess.Popen(["open", "-a", "Activity Monitor"])
    else:
        for cmd in [["gnome-system-monitor"], ["xfce4-taskmanager"], ["htop"]]:
            if subprocess.run(["which", cmd[0]], capture_output=True).returncode == 0:
                subprocess.Popen(cmd)
                break


def focus_search():
    if _OS == "Darwin": pyautogui.hotkey("command", "l")
    else:               pyautogui.hotkey("ctrl", "l")

def _windows_media_key(vk_code: int):
    if _OS == "Windows":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            user32.keybd_event(vk_code, 0, 0, 0)
            user32.keybd_event(vk_code, 0, 2, 0)
            return True
        except Exception:
            return False
    return False

def _focus_brave_if_possible():
    try:
        from actions.open_app import open_app
        open_app({"app_name": "brave"})
        time.sleep(0.15)
    except Exception:
        pass

def pause_video():
    _require_pyautogui()
    _focus_brave_if_possible()
    if not _windows_media_key(0xB3):  # VK_MEDIA_PLAY_PAUSE
        pyautogui.press("k")
    return "Medya oynat/duraklat komutu gönderildi."

def media_play():       return pause_video()
def media_pause():      return pause_video()

def youtube_skip_ad_active_window():
    _require_pyautogui()
    _focus_brave_if_possible()
    w, h = pyautogui.size()
    pyautogui.click(int(w * 0.86), int(h * 0.72))
    return "YouTube reklam atlama bölgesine tıklandı."

def refresh_page():
    if _OS == "Darwin": pyautogui.hotkey("command", "r")
    else:               pyautogui.press("f5")

def close_tab():
    if _OS == "Darwin": pyautogui.hotkey("command", "w")
    else:               pyautogui.hotkey("ctrl", "w")

def new_tab():
    if _OS == "Darwin": pyautogui.hotkey("command", "t")
    else:               pyautogui.hotkey("ctrl", "t")

def next_tab():
    if _OS == "Darwin": pyautogui.hotkey("command", "shift", "bracketright")
    else:               pyautogui.hotkey("ctrl", "tab")

def prev_tab():
    if _OS == "Darwin": pyautogui.hotkey("command", "shift", "bracketleft")
    else:               pyautogui.hotkey("ctrl", "shift", "tab")

def go_back():
    if _OS == "Darwin": pyautogui.hotkey("command", "left")
    else:               pyautogui.hotkey("alt", "left")

def go_forward():
    if _OS == "Darwin": pyautogui.hotkey("command", "right")
    else:               pyautogui.hotkey("alt", "right")

def zoom_in():
    if _OS == "Darwin": pyautogui.hotkey("command", "equal")
    else:               pyautogui.hotkey("ctrl", "equal")

def zoom_out():
    if _OS == "Darwin": pyautogui.hotkey("command", "minus")
    else:               pyautogui.hotkey("ctrl", "minus")

def zoom_reset():
    if _OS == "Darwin": pyautogui.hotkey("command", "0")
    else:               pyautogui.hotkey("ctrl", "0")

def find_on_page():
    if _OS == "Darwin": pyautogui.hotkey("command", "f")
    else:               pyautogui.hotkey("ctrl", "f")

def reload_page_n(n: int):
    for _ in range(max(1, n)):
        refresh_page()
        time.sleep(0.8)


def scroll_up(amount: int = 500):    pyautogui.scroll(amount)
def scroll_down(amount: int = 500):  pyautogui.scroll(-amount)

def scroll_top():
    if _OS == "Darwin": pyautogui.hotkey("command", "up")
    else:               pyautogui.hotkey("ctrl", "home")

def scroll_bottom():
    if _OS == "Darwin": pyautogui.hotkey("command", "down")
    else:               pyautogui.hotkey("ctrl", "end")

def page_up():   pyautogui.press("pageup")
def page_down(): pyautogui.press("pagedown")


def copy():
    if _OS == "Darwin": pyautogui.hotkey("command", "c")
    else:               pyautogui.hotkey("ctrl", "c")

def paste():
    if _OS == "Darwin": pyautogui.hotkey("command", "v")
    else:               pyautogui.hotkey("ctrl", "v")

def cut():
    if _OS == "Darwin": pyautogui.hotkey("command", "x")
    else:               pyautogui.hotkey("ctrl", "x")

def undo():
    if _OS == "Darwin": pyautogui.hotkey("command", "z")
    else:               pyautogui.hotkey("ctrl", "z")

def redo():
    if _OS == "Darwin": pyautogui.hotkey("command", "shift", "z")
    else:               pyautogui.hotkey("ctrl", "y")

def select_all():
    if _OS == "Darwin": pyautogui.hotkey("command", "a")
    else:               pyautogui.hotkey("ctrl", "a")

def save_file():
    if _OS == "Darwin": pyautogui.hotkey("command", "s")
    else:               pyautogui.hotkey("ctrl", "s")

def press_enter():   pyautogui.press("enter")
def press_escape():  pyautogui.press("escape")
def press_key(key: str): pyautogui.press(key)

def type_text(text: str, press_enter_after: bool = False):
    if not text:
        return
    if _PYPERCLIP:
        pyperclip.copy(str(text))
        time.sleep(0.15)
        paste()
    else:
        pyautogui.write(str(text), interval=0.03)
    if press_enter_after:
        time.sleep(0.1)
        pyautogui.press("enter")

def take_screenshot():
    out_dir = _get_base_dir() / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"screenshot_{time.strftime('%Y%m%d_%H%M%S')}.png"
    img = pyautogui.screenshot()
    img.save(str(path))
    return f"Screenshot saved: {path}"

def lock_screen():
    if _OS == "Windows":
        pyautogui.hotkey("win", "l")
    elif _OS == "Darwin":
        subprocess.run(["pmset", "displaysleepnow"], capture_output=True)
    else:
        for cmd in [
            ["gnome-screensaver-command", "-l"],
            ["xdg-screensaver", "lock"],
            ["loginctl", "lock-session"],
        ]:
            if subprocess.run(["which", cmd[0]], capture_output=True).returncode == 0:
                subprocess.run(cmd, capture_output=True)
                return

def open_system_settings():
    if _OS == "Windows":
        pyautogui.hotkey("win", "i")
    elif _OS == "Darwin":
        subprocess.Popen(["open", "-a", "System Preferences"])
    else:
        for cmd in [["gnome-control-center"], ["xfce4-settings-manager"], ["kcmshell5"]]:
            if subprocess.run(["which", cmd[0]], capture_output=True).returncode == 0:
                subprocess.Popen(cmd)
                return

def open_file_explorer():
    if _OS == "Windows":
        pyautogui.hotkey("win", "e")
    elif _OS == "Darwin":
        subprocess.Popen(["open", str(Path.home())])
    else:
        for cmd in [["nautilus"], ["thunar"], ["dolphin"], ["nemo"]]:
            if subprocess.run(["which", cmd[0]], capture_output=True).returncode == 0:
                subprocess.Popen(cmd)
                return
        subprocess.Popen(["xdg-open", str(Path.home())])

def open_this_pc():
    if _OS == "Windows":
        subprocess.Popen(["explorer.exe", "shell:ThisPCFolder"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Bu bilgisayar açıldı."
    open_file_explorer()
    return "Dosya yöneticisi açıldı."

def open_this_pc_properties():
    if _OS == "Windows":
        subprocess.Popen(["cmd", "/c", "start", "", "ms-settings:about"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.8)
        maximize_window()
        return "Bu bilgisayar özellikleri açıldı ve pencere büyütüldü."
    return "Bu özellik sadece Windows için destekleniyor."

def open_power_options():
    if _OS == "Windows":
        subprocess.Popen(["control.exe", "powercfg.cpl"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Güç seçenekleri açıldı."
    open_system_settings()
    return "Sistem ayarları açıldı."

def empty_recycle_bin():
    if _OS == "Windows":
        cmd = "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, timeout=20, **_WIN_HIDE
        )
        if result.returncode == 0:
            return "Recycle Bin emptied."
        return f"Could not empty Recycle Bin: {result.stderr.strip() or result.stdout.strip()}"
    if _OS == "Darwin":
        trash = Path.home() / ".Trash"
        for item in trash.iterdir() if trash.exists() else []:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)
        return "Trash emptied."
    trash_paths = [
        Path.home() / ".local" / "share" / "Trash" / "files",
        Path.home() / ".local" / "share" / "Trash" / "info",
    ]
    for trash in trash_paths:
        if trash.exists():
            for item in trash.iterdir():
                if item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                else:
                    item.unlink(missing_ok=True)
    return "Trash emptied."

def sleep_display():
    if _OS == "Windows":
        try:
            import ctypes
            ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
        except Exception as e:
            print(f"[Settings] sleep_display failed: {e}")
    elif _OS == "Darwin":
        subprocess.run(["pmset", "displaysleepnow"], capture_output=True)
    else:
        subprocess.run(["xset", "dpms", "force", "off"], capture_output=True)

def open_run():
    if _OS == "Windows":
        pyautogui.hotkey("win", "r")

def dark_mode():
    if _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell app "System Events" to tell appearance preferences '
            'to set dark mode to not dark mode'],
            capture_output=True)
    elif _OS == "Windows":
        try:
            import winreg
            key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            current, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, 1 - current)
            winreg.SetValueEx(key, "SystemUsesLightTheme", 0, winreg.REG_DWORD, 1 - current)
            winreg.CloseKey(key)
        except Exception as e:
            print(f"[Settings] dark_mode registry failed: {e}")
    else:
        try:
            result = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                capture_output=True, text=True
            )
            current = result.stdout.strip()
            new_scheme = "'default'" if "dark" in current else "'prefer-dark'"
            subprocess.run(
                ["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", new_scheme],
                capture_output=True
            )
        except Exception as e:
            print(f"[Settings] dark_mode Linux failed: {e}")

def toggle_wifi():
    if _OS == "Darwin":
        iface = _get_macos_wifi_interface()
        result = subprocess.run(
            ["networksetup", "-getairportpower", iface],
            capture_output=True, text=True
        )
        state = "off" if "On" in result.stdout else "on"
        subprocess.run(["networksetup", "-setairportpower", iface, state],
            capture_output=True)
    elif _OS == "Windows":
        try:
            subprocess.run(
                ["powershell", "-Command",
                 "$adapter = Get-NetAdapter | Where-Object {$_.PhysicalMediaType -eq 'Native 802.11'};"
                 "if ($adapter.Status -eq 'Up') { Disable-NetAdapter -Name $adapter.Name -Confirm:$false }"
                 "else { Enable-NetAdapter -Name $adapter.Name -Confirm:$false }"],
                capture_output=True, timeout=10, **_WIN_HIDE
            )
        except Exception as e:
            print(f"[Settings] toggle_wifi Windows failed: {e}")
    else:
        try:
            result = subprocess.run(["nmcli", "radio", "wifi"], capture_output=True, text=True)
            state  = "off" if "enabled" in result.stdout else "on"
            subprocess.run(["nmcli", "radio", "wifi", state], capture_output=True)
        except Exception as e:
            print(f"[Settings] toggle_wifi Linux failed: {e}")

def restart_computer():
    if _OS == "Windows":
        subprocess.run(["shutdown", "/r", "/t", "10"], capture_output=True, **_WIN_HIDE)
    elif _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell application "System Events" to restart'],
            capture_output=True)
    else:
        subprocess.run(["systemctl", "reboot"], capture_output=True)

def shutdown_computer():
    if _OS == "Windows":
        subprocess.run(["shutdown", "/s", "/t", "10"], capture_output=True)
    elif _OS == "Darwin":
        subprocess.run(["osascript", "-e",
            'tell application "System Events" to shut down'],
            capture_output=True)
    else:
        subprocess.run(["systemctl", "poweroff"], capture_output=True)


def close_app_by_name(app_name: str) -> str:
    app_name = _canonical_app_name(app_name)
    if not app_name:
        close_app()
        return "Aktif uygulama/pencere kapatıldı."

    titles = _TITLE_ALIASES.get(app_name, [app_name])
    window_first = app_name in _TITLE_ALIASES or app_name in {
        "görev yöneticisi", "task manager", "discord", "görseller",
        "gorseller", "fotoğraflar", "fotograflar", "explorer", "dosya gezgini",
    }
    if window_first and _activate_window_by_titles(titles):
        if app_name in {"görseller", "gorseller", "fotoğraflar", "fotograflar", "explorer", "dosya gezgini"}:
            close_window()
        else:
            close_app()
        time.sleep(0.8)

    wanted = set(_PROCESS_ALIASES.get(app_name, [app_name, f"{app_name}.exe"]))
    matches = []
    if _PSUTIL:
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                name = (proc.info.get("name") or "").lower()
                exe = Path(proc.info.get("exe") or "").name.lower()
                if name in wanted or exe in wanted or any(w in name for w in wanted if len(w) > 3):
                    matches.append(proc)
            except Exception:
                continue

    if not matches:
        if _activate_window_by_titles(titles):
            close_window() if app_name in {"görseller", "gorseller", "fotoğraflar", "fotograflar", "explorer", "dosya gezgini"} else close_app()
            return f"{app_name} penceresi kapatıldı."
        return f"Çalışan uygulama/pencere bulunamadı: {app_name}"

    closed = 0
    denied = 0
    alive = []
    for proc in matches:
        try:
            proc.terminate()
            closed += 1
        except psutil.AccessDenied:
            denied += 1
        except Exception:
            pass

    for proc in matches:
        try:
            proc.wait(timeout=1.5)
        except psutil.TimeoutExpired:
            alive.append(proc)
        except psutil.AccessDenied:
            denied += 1
        except Exception:
            pass

    for proc in alive:
        try:
            proc.kill()
        except psutil.AccessDenied:
            denied += 1
        except Exception:
            pass

    if denied and closed == 0:
        if _activate_window_by_titles(titles):
            close_app()
            return f"{app_name} penceresi kapatma komutuyla kapatıldı."
        return f"{app_name} için erişim engellendi; araç çökmeden devam etti."
    return f"{app_name} kapatıldı. Kapatılan işlem: {closed}"


def close_active_browser_tab():
    _require_pyautogui()
    _activate_window_by_titles(["YouTube", "Brave"])
    close_tab()
    return "Aktif tarayıcı sekmesi kapatıldı."


# Robust active-media controls used by ACTION_MAP below. They intentionally avoid
# Playwright so an already open Brave/YouTube window can be controlled directly.
def _focus_active_youtube_or_brave() -> bool:
    if _activate_window_by_titles(["YouTube", "Brave"]):
        return True
    try:
        from actions.open_app import open_app
        open_app({"app_name": "brave"})
        time.sleep(0.2)
        return True
    except Exception:
        return False

def _run_active_browser_js(script: str, prefer_youtube: bool = False) -> bool:
    _require_pyautogui()
    if not _PYPERCLIP:
        return False
    if prefer_youtube:
        _focus_active_youtube_or_brave()
    else:
        _activate_window_by_titles(["Brave", "Google", "Bing", "DuckDuckGo", "YouTube"])
    try:
        code = script.strip().replace("\n", " ")
        pyperclip.copy(code)
        pyautogui.hotkey("ctrl", "l")
        time.sleep(0.04)
        pyautogui.write("javascript:", interval=0)
        time.sleep(0.02)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.04)
        pyautogui.press("enter")
        time.sleep(0.25)
        return True
    except Exception as e:
        print(f"[Settings] browser JS failed: {e}")
        return False

def switch_browser_tab(query: str = "") -> str:
    _require_pyautogui()
    q = (query or "").strip() or "youtube"
    try:
        from actions.open_app import open_app
        open_app({"app_name": "brave"})
        time.sleep(0.15)
        if _PYPERCLIP:
            pyautogui.hotkey("ctrl", "shift", "a")
            time.sleep(0.15)
            pyperclip.copy(q)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.12)
            pyautogui.press("enter")
            return f"Tarayıcı sekmesi arandı ve açılmaya çalışıldı: {q}"
        pyautogui.hotkey("ctrl", "tab")
        return "Sonraki tarayıcı sekmesine geçildi."
    except Exception as e:
        return f"Tarayıcı sekmesine geçilemedi: {e}"

def _click_active_player_center() -> bool:
    _require_pyautogui()
    try:
        w, h = pyautogui.size()
        pyautogui.click(int(w * 0.50), int(h * 0.48))
        time.sleep(0.08)
        return True
    except Exception:
        return False


def active_media_play_pause():
    _require_pyautogui()
    _focus_active_youtube_or_brave()
    if _windows_media_key(0xB3):  # VK_MEDIA_PLAY_PAUSE
        return "Aktif medya oynat/duraklat komutu gönderildi."
    try:
        pyautogui.press("playpause")
        return "Aktif medya oynat/duraklat komutu gönderildi."
    except Exception:
        pass
    if _activate_window_by_titles(["YouTube", "Brave"]):
        try:
            pyautogui.press("k")
            return "Aktif YouTube oynatıcısına oynat/duraklat komutu gönderildi."
        except Exception:
            pass
    if _activate_window_by_titles(["YouTube", "Brave"]) and _click_active_player_center():
        return "Aktif YouTube oynatıcısına oynat/duraklat komutu gönderildi."
    return "Aktif medya komutu gönderilemedi."


def pause_video():
    return active_media_play_pause()


def media_play():
    return active_media_play_pause()


def media_pause():
    return active_media_play_pause()


def youtube_volume_up():
    _require_pyautogui()
    if _run_active_browser_js(
        """(()=>{const v=document.querySelector('video,audio');if(v){v.muted=false;v.volume=Math.min(1,Math.round((v.volume+0.10)*100)/100);}})()""",
        prefer_youtube=True,
    ):
        return "Aktif YouTube oynatıcısının sesi yükseltildi."
    _focus_active_youtube_or_brave()
    for _ in range(2):
        pyautogui.press("up")
    return "Aktif YouTube oynatıcısının sesi yükseltildi."


def youtube_volume_down():
    _require_pyautogui()
    if _run_active_browser_js(
        """(()=>{const v=document.querySelector('video,audio');if(v){v.muted=false;v.volume=Math.max(0,Math.round((v.volume-0.10)*100)/100);}})()""",
        prefer_youtube=True,
    ):
        return "Aktif YouTube oynatıcısının sesi azaltıldı."
    _focus_active_youtube_or_brave()
    for _ in range(2):
        pyautogui.press("down")
    return "Aktif YouTube oynatıcısının sesi azaltıldı."


def youtube_volume_set(value: int | str = 50):
    _require_pyautogui()
    target = _parse_percent(value)
    js_value = f"{target / 100:.2f}"
    if _run_active_browser_js(
        f"""(()=>{{const v=document.querySelector('video,audio');if(v){{v.muted=false;v.volume=Math.max(0,Math.min(1,{js_value}));}}}})()""",
        prefer_youtube=True,
    ):
        return f"Aktif YouTube oynatıcısının sesi %{target} olarak ayarlandı."
    _focus_active_youtube_or_brave()
    for _ in range(20):
        pyautogui.press("down")
    steps = max(0, min(20, round(target / 5)))
    for _ in range(steps):
        pyautogui.press("up")
    return f"Aktif YouTube oynatıcısının sesi yaklaşık %{target} seviyesine ayarlandı."


def youtube_volume_set(value: int | str = 50):
    _require_pyautogui()
    target = _parse_percent(value)
    js_value = f"{target / 100:.2f}"
    if _run_active_browser_js(
        f"""(()=>{{const v=document.querySelector('video,audio');if(v){{v.muted=false;v.volume=Math.max(0,Math.min(1,{js_value}));}}}})()""",
        prefer_youtube=True,
    ):
        return f"Aktif YouTube oynatıcısının sesi %{target} olarak ayarlandı."
    _focus_active_youtube_or_brave()
    steps = max(0, min(20, round(target / 5)))
    for _ in range(20):
        pyautogui.press("down")
    for _ in range(steps):
        pyautogui.press("up")
    return f"Aktif YouTube oynatıcısının sesi yaklaşık %{target} seviyesine ayarlandı."


def bring_window_to_front(target: str = "") -> str:
    target = _canonical_app_name(target or "")
    if not target:
        return "Öne getirilecek pencere belirtilmedi."
    titles = _TITLE_ALIASES.get(target, [target])
    if _activate_window_by_titles(titles):
        return f"{target} penceresi öne getirildi."
    try:
        from actions.open_app import open_app
        result = open_app({"app_name": target})
        return f"{target} odaklanmaya çalışıldı. {result}"
    except Exception as e:
        return f"Pencere öne getirilemedi: {e}"


def open_control_panel():
    if _OS == "Windows":
        subprocess.Popen(["control.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Denetim Masası açıldı."
    open_system_settings()
    return "Sistem ayarları açıldı."


def close_all_user_apps() -> str:
    _require_pyautogui()
    excluded = {
        "jarvis", "apeiron", "codex", "powershell", "windows powershell",
        "program manager", "desktop", "gorev cubugu", "taskbar",
    }
    closed = 0
    try:
        import pygetwindow as gw
        windows = [w for w in gw.getAllWindows() if (getattr(w, "title", "") or "").strip()]
        for win in windows:
            title = (getattr(win, "title", "") or "").strip()
            folded = _fold(title)
            if any(x in folded for x in excluded):
                continue
            try:
                if getattr(win, "isMinimized", False):
                    win.restore()
                win.activate()
                time.sleep(0.08)
                pyautogui.hotkey("alt", "f4")
                closed += 1
                time.sleep(0.12)
            except Exception:
                continue
        return f"Jarvis hariç aktif pencereler kapatıldı. Denenen pencere: {closed}"
    except Exception as e:
        return f"Aktif pencereler kapatılamadı: {e}"


def minimize_all_user_apps() -> str:
    _require_pyautogui()
    try:
        # Win+D is the most reliable "show desktop" path on Windows and does not
        # close anything. It minimizes/backs active windows away from the user.
        if _OS == "Windows":
            pyautogui.hotkey("win", "d")
            return "Aktif pencereler alta alındı, masaüstü gösterildi."
        show_desktop()
        return "Aktif pencereler alta alındı."
    except Exception as e:
        return f"Pencereler alta alınamadı: {e}"


def maximize_named_window(target: str = "") -> str:
    target = _canonical_app_name(target or "")
    if target:
        bring_window_to_front(target)
        time.sleep(0.15)
    maximize_window()
    return f"{target or 'aktif pencere'} büyütüldü."


def click_youtube_sidebar_item(index: int | str = 1) -> str:
    _require_pyautogui()
    try:
        n = max(1, min(12, int(index)))
    except Exception:
        n = 1
    js = f"""(()=>{{const rows=[...document.querySelectorAll('ytd-compact-video-renderer,ytd-compact-radio-renderer,ytd-compact-playlist-renderer')].filter(e=>e.offsetParent!==null);const row=rows[{n-1}];if(row){{const a=row.querySelector('a#thumbnail,a#video-title,a[href*="/watch?v="]');if(a)a.click();}}}})()"""
    if _run_active_browser_js(js, prefer_youtube=True):
        return f"YouTube sağ listedeki {n}. öğe açıldı."
    _focus_active_youtube_or_brave()
    w, h = pyautogui.size()
    x = int(w * 0.78)
    y = int(h * 0.22 + (n - 1) * h * 0.105)
    pyautogui.click(x, y)
    return f"YouTube sağ listedeki {n}. öğeye tıklandı."


def click_search_result(index: int | str = 1) -> str:
    _require_pyautogui()
    try:
        n = max(1, min(10, int(index)))
    except Exception:
        n = 1
    js = f"""(()=>{{function visible(a){{const r=a.getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight*3;}}const sels=['#search a:has(h3)','a[data-testid="result-title-a"]','article a[href]','li.b_algo h2 a','a.result__a','a[href]'];let links=[];for(const s of sels){{try{{links=[...document.querySelectorAll(s)].filter(a=>a.href&&visible(a)&&!a.href.includes('google.com/search')&&!a.href.startsWith('javascript:'));if(links.length)break;}}catch(e){{}}}}const a=links[{n-1}];if(a)a.click();}})()"""
    if _run_active_browser_js(js):
        return f"Arama sonuçlarındaki {n}. link açıldı."
    _activate_window_by_titles(["Brave", "Google", "YouTube"])
    w, h = pyautogui.size()
    x = int(w * 0.38)
    y = int(h * 0.24 + (n - 1) * h * 0.115)
    pyautogui.click(x, y)
    return f"Arama sonuçlarındaki {n}. öğeye tıklandı."


def enable_startup_fullscreen() -> str:
    if _OS != "Windows":
        return "Otomatik başlatma şu anda Windows için destekleniyor."
    try:
        base = _get_base_dir()
        startup = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        startup.mkdir(parents=True, exist_ok=True)
        # For safety, do NOT create startup entries automatically.
        # If a startup script already exists, remove it to ensure the app
        # does NOT start automatically on boot.
        script = startup / "Apeiron Jarvis.bat"
        if script.exists():
            try:
                script.unlink()
                return f"Otomatik başlatma devre dışı bırakıldı (silindi): {script}"
            except Exception as e:
                return f"Otomatik başlatma dosyası silinemedi: {e}"
        return "Otomatik başlatma şu anda devre dışı. Etkinleştirmek için elle bir kısayol oluşturun."
    except Exception as e:
        return f"Otomatik başlatma ayarlanamadı: {e}"


ACTION_MAP: dict[str, callable] = {
    "volume_up":           volume_up,
    "volume_down":         volume_down,
    "mute":                volume_mute,
    "unmute":              volume_mute,
    "toggle_mute":         volume_mute,
    "brightness_up":       brightness_up,
    "brightness_down":     brightness_down,
    "sleep_display":       sleep_display,
    "screen_off":          sleep_display,
    "pause_video":         pause_video,
    "play_pause":          pause_video,
    "media_play":          media_play,
    "media_pause":         media_pause,
    "youtube_volume_up":   youtube_volume_up,
    "youtube_volume_down": youtube_volume_down,
    "youtube_volume_set":  youtube_volume_set,
    "media_volume_up":     youtube_volume_up,
    "media_volume_down":   youtube_volume_down,
    "youtube_skip_ad":     youtube_skip_ad_active_window,
    "skip_ad":             youtube_skip_ad_active_window,
    "close_app":           close_app,
    "empty_recycle_bin":   empty_recycle_bin,
    "empty_trash":         empty_recycle_bin,
    "clear_recycle_bin":   empty_recycle_bin,
    "close_window":        close_window,
    "full_screen":         full_screen,
    "fullscreen":          full_screen,
    "minimize":            minimize_window,
    "maximize":            maximize_window,
    "maximize_app":        maximize_named_window,
    "maximize_window":     maximize_named_window,
    "snap_left":           snap_left,
    "snap_right":          snap_right,
    "switch_window":       switch_window,
    "show_desktop":        show_desktop,
    "minimize_all":        minimize_all_user_apps,
    "minimize_all_windows": minimize_all_user_apps,
    "task_manager":        open_task_manager,
    "focus_search":        focus_search,
    "refresh_page":        refresh_page,
    "reload":              refresh_page,
    "close_tab":           close_active_browser_tab,
    "new_tab":             new_tab,
    "next_tab":            next_tab,
    "prev_tab":            prev_tab,
    "switch_browser_tab":  switch_browser_tab,
    "switch_tab":          switch_browser_tab,
    "go_to_tab":           switch_browser_tab,
    "go_back":             go_back,
    "go_forward":          go_forward,
    "zoom_in":             zoom_in,
    "zoom_out":            zoom_out,
    "zoom_reset":          zoom_reset,
    "find_on_page":        find_on_page,
    "scroll_up":           scroll_up,
    "scroll_down":         scroll_down,
    "scroll_top":          scroll_top,
    "scroll_bottom":       scroll_bottom,
    "page_up":             page_up,
    "page_down":           page_down,
    "copy":                copy,
    "paste":               paste,
    "cut":                 cut,
    "undo":                undo,
    "redo":                redo,
    "select_all":          select_all,
    "save":                save_file,
    "enter":               press_enter,
    "escape":              press_escape,
    "screenshot":          take_screenshot,
    "lock_screen":         lock_screen,
    "open_settings":       open_system_settings,
    "control_panel":       open_control_panel,
    "open_control_panel":  open_control_panel,
    "file_explorer":       open_file_explorer,
    "this_pc":             open_this_pc,
    "open_this_pc":        open_this_pc,
    "this_pc_properties":  open_this_pc_properties,
    "power_options":      open_power_options,
    "open_power_options": open_power_options,
    "open_run":            open_run,
    "dark_mode":           dark_mode,
    "toggle_wifi":         toggle_wifi,
    "bring_to_front":      bring_window_to_front,
    "focus_app":           bring_window_to_front,
    "focus_window":        bring_window_to_front,
    "close_all_user_apps": close_all_user_apps,
    "close_all_apps":      close_all_user_apps,
    "youtube_sidebar_item": click_youtube_sidebar_item,
    "click_youtube_sidebar_item": click_youtube_sidebar_item,
    "click_search_result": click_search_result,
    "open_search_result": click_search_result,
    "enable_startup_fullscreen": enable_startup_fullscreen,
    "restart":             restart_computer,
    "shutdown":            shutdown_computer,
}

_DANGEROUS_ACTIONS = {"restart", "shutdown"}



def _detect_action(description: str) -> dict:

    from google import genai as _genai
    _client = _genai.Client(api_key=_get_api_key())

    available = ", ".join(sorted(ACTION_MAP.keys())) + \
                ", volume_set, type_text, press_key, reload_n, close_app_named"

    prompt = f"""You are an intent detector for a computer control assistant.

The user issued a command (possibly in any language): "{description}"

Available actions: {available}

Return ONLY a valid JSON object:
{{"action": "action_name", "value": null_or_value}}

Rules:
- Pick the single best matching action from the available list.
- For volume_set: value is an integer 0-100.
- For type_text: value is the exact text to type.
- For press_key: value is the key name (e.g. "f5", "tab", "enter").
- For reload_n: value is an integer (number of times to reload).
- For close_app_named: value is the application name to close.
- For "geri dönüşüm kutusunu boşalt" / "empty recycle bin", action is empty_recycle_bin.
- If no clear match, return {"action":"unknown","value":null}.
- Return ONLY the JSON, no explanation, no markdown."""

    try:
        resp = _client.models.generate_content(model="gemini-2.5-flash-lite", contents=prompt)
        text = re.sub(r"```(?:json)?", "", resp.text).strip().rstrip("`").strip()
        return json.loads(text)
    except Exception as e:
        print(f"[Settings] Intent detection failed: {e}")
        return {"action": description.lower().replace(" ", "_"), "value": None}

def _quick_detect(description: str) -> dict | None:
    d = (description or "").lower()
    f = _fold(description or "")
    c = _compact(description or "")
    if not d:
        return None
    number_words = {
        "ilk": 1, "birinci": 1, "1": 1,
        "ikinci": 2, "2": 2,
        "ucuncu": 3, "üçüncü": 3, "3": 3,
        "dorduncu": 4, "dördüncü": 4, "4": 4,
        "besinci": 5, "beşinci": 5, "5": 5,
        "altinci": 6, "altıncı": 6, "6": 6,
        "yedinci": 7, "7": 7,
        "sekizinci": 8, "8": 8,
        "dokuzuncu": 9, "9": 9,
        "onuncu": 10, "10": 10,
    }
    number_words.update({
        "üçüncü": 3, "ucuncu": 3,
        "dördüncü": 4, "dorduncu": 4,
        "beşinci": 5, "besinci": 5,
        "altıncı": 6, "altinci": 6,
    })
    def _spoken_number(default: int = 1) -> int:
        m_num = re.search(r"\b(\d{1,2})\b", f)
        if m_num:
            return max(1, min(12, int(m_num.group(1))))
        for word, num in number_words.items():
            if word in f:
                return num
        return default

    if any(x in f for x in ("alta al", "asagi al", "minimize", "masaustunu goster", "masaustu goster", "desktop goster")):
        return {"action": "minimize_all", "value": None}
    if any(x in f for x in ("sekmesine gec", "sekmeye gec", "tabina gec", "tab a gec", "tab'a gec", "sekmesini ac")):
        target = f
        for token in ("sekmesine gec", "sekmeye gec", "tabina gec", "tab a gec", "tab'a gec", "sekmesini ac", "tarayicida", "tarayici", "brave"):
            target = target.replace(token, " ")
        target = re.sub(r"\s+", " ", target).strip()
        if "youtube" in f:
            target = "youtube"
        elif "google" in f:
            target = "google"
        return {"action": "switch_browser_tab", "value": target or "youtube"}
    if any(x in f for x in ("tam ekran yap", "buyut", "maximize", "ekrani kapla")):
        target = f
        for token in ("tam ekran yap", "buyut", "maximize", "ekrani kapla", "uygulamasini", "uygulamayi", "pencereyi", "penceresini", "programi"):
            target = target.replace(token, " ")
        target = re.sub(r"\s+", " ", target).strip()
        if "discord" in f:
            target = "discord"
        elif "uzak masaustu" in f or "remote desktop" in f:
            target = "uzak masaüstü bağlantısı"
        elif "brave" in f or "tarayici" in f:
            target = "brave"
        elif "gorev yoneticisi" in f or "task manager" in f:
            target = "görev yöneticisi"
        return {"action": "maximize_app", "value": target}
    if any(x in f for x in ("sagdan", "sagdaki", "yan listedeki", "onerilerdeki", "youtube sag")) and any(x in f for x in ("sarki", "video", "oge", "öğe")):
        return {"action": "youtube_sidebar_item", "value": _spoken_number(1)}
    if any(x in f for x in ("siteye gir", "sonuca gir", "sonucu ac", "siteyi ac", "arama sonuc", "linke tikla", "siteye tikla", "sonuca tikla", "linki ac")):
        return {"action": "click_search_result", "value": _spoken_number(1)}
    if any(x in f for x in ("aktif pencereyi kapat", "su pencereyi kapat", "bu pencereyi kapat", "baska pencereyi kapat", "diger pencereyi kapat", "ondeki pencereyi kapat", "mevcut pencereyi kapat", "aktif pencere kapat", "pencereyi kapat")):
        return {"action": "close_window", "value": None}
    if any(x in f for x in ("denetim masasi", "control panel")) and any(x in f for x in ("ac", "open", "getir", "baslat")):
        return {"action": "control_panel", "value": None}
    if any(x in f for x in ("one getir", "öne getir", "ekranima getir", "ekrana getir", "aktif et", "odakla", "focus")):
        target = f
        for token in ("one getir", "öne getir", "ekranima getir", "ekrana getir", "aktif et", "odakla", "focus", "uygulamasini", "uygulamayi", "pencereyi", "penceresini"):
            target = target.replace(token, " ")
        target = re.sub(r"\s+", " ", target).strip()
        if "uzak masaustu" in f or "remote desktop" in f:
            target = "uzak masaüstü bağlantısı"
        elif "brave" in f or "tarayici" in f:
            target = "brave"
        return {"action": "bring_to_front", "value": target}
    if any(x in f for x in ("aktif olan tum programlari kapat", "aktif tum programlari kapat", "tum programlari kapat", "tum uygulamalari kapat", "aktif pencereleri kapat")):
        return {"action": "close_all_user_apps", "value": None}
    if any(x in f for x in ("baslangicta ac", "bilgisayar acilinca baslat", "windows baslangicina ekle", "otomatik baslat")):
        return {"action": "enable_startup_fullscreen", "value": None}
    if any(x in f for x in ("gorev yoneticisi", "task manager")) and any(x in f for x in ("kapat", "kapa", "close")):
        return {"action": "close_app_named", "value": "görev yöneticisi"}
    if any(x in f for x in ("discord",)) and any(x in f for x in ("kapat", "kapa", "close")):
        return {"action": "close_app_named", "value": "discord"}
    if any(x in f for x in ("gorseller", "fotograflar", "photos")) and any(x in f for x in ("kapat", "kapa", "close")):
        return {"action": "close_app_named", "value": "görseller"}
    if any(x in f for x in ("youtube", "video", "sarki", "muzik", "muzigi", "sarkiyi")) and any(x in f for x in ("sesini yukselt", "sesi yukselt", "ses yukselt", "volume up")):
        return {"action": "youtube_volume_up", "value": None}
    if any(x in f for x in ("youtube", "video", "sarki", "muzik", "muzigi", "sarkiyi")) and any(x in f for x in ("sesini azalt", "sesini kis", "sesi kis", "volume down")):
        return {"action": "youtube_volume_down", "value": None}
    m_media_volume = re.search(r"(?:youtube|video|sarki|muzik).*?(?:ses|volume).*?(\d{1,3})", f)
    if m_media_volume:
        return {"action": "youtube_volume_set", "value": int(m_media_volume.group(1))}
    if any(x in f for x in ("guc secenek", "guc plan", "power option", "power plan")) or "gucplanisecin" in c:
        return {"action": "power_options", "value": None}
    if any(x in f for x in ("sarkiyi durdur", "muzigi durdur", "videoyu durdur", "sarkiyi baslat", "muzigi baslat", "videoyu baslat", "sarkiyi kapat", "muzigi kapat", "videoyu kapat")):
        return {"action": "play_pause", "value": None}
    if "youtube" in f and any(x in f for x in ("sekmesini kapat", "sekmeyi kapat", "tab kapat", "sayfayi kapat", "sayfayı kapat")):
        return {"action": "close_tab", "value": None}
    if any(x in d for x in ("geri dönüşüm", "geri donusum", "donusum kutusu", "recycle bin", "çöp kutusu", "cop kutusu", "trash")) and any(x in d for x in ("boşalt", "bosalt", "empty", "clear")):
        return {"action": "empty_recycle_bin", "value": None}
    if any(x in d for x in ("sesi yükselt", "ses yükselt", "sesi yukselt", "ses yukselt", "sesi arttır", "ses arttır", "sesi arttir", "ses arttir", "volume up", "increase volume")):
        return {"action": "volume_up", "value": None}
    if any(x in d for x in ("sesi azalt", "ses azalt", "sesi kıs", "ses kıs", "sesi kis", "ses kis", "volume down", "decrease volume")):
        return {"action": "volume_down", "value": None}
    if any(x in d for x in ("sesi kapat", "ses kapat", "mute", "sessize al")):
        return {"action": "mute", "value": None}
    if any(x in d for x in ("sesi aç", "ses aç", "sesi ac", "ses ac", "unmute", "sessizden çıkar", "sessizden cikar")):
        return {"action": "unmute", "value": None}
    m = re.search(r"(?:ses|volume).*?(\d{1,3})", d)
    if m:
        return {"action": "volume_set", "value": int(m.group(1))}
    if any(x in d for x in ("yeni sekme", "new tab")):
        return {"action": "new_tab", "value": None}
    if any(x in d for x in ("güç seçenek", "guc secenek", "güç plan", "guc plan", "power option", "power plan")):
        return {"action": "power_options", "value": None}
    if any(x in d for x in ("bu bilgisayar özellik", "bu bilgisayar ozellik", "this pc properties", "my computer properties")):
        return {"action": "this_pc_properties", "value": None}
    if any(x in d for x in ("bu bilgisayar", "this pc", "my computer")):
        return {"action": "open_this_pc", "value": None}
    if any(x in d for x in ("bilgisayarim", "bilgisayarım")) and any(x in d for x in ("aç", "ac", "open", "klasör", "klasor")):
        return {"action": "open_this_pc", "value": None}
    if any(x in d for x in ("reklam atla", "reklami atla", "skip ad", "skip ads")):
        return {"action": "youtube_skip_ad", "value": None}
    if any(x in d for x in ("şarkıyı durdur", "sarkiyi durdur", "müziği durdur", "muzigi durdur", "videoyu durdur", "pause")):
        return {"action": "play_pause", "value": None}
    if any(x in d for x in ("şarkıyı başlat", "sarkiyi baslat", "müziği başlat", "muzigi baslat", "videoyu başlat", "play")):
        return {"action": "play_pause", "value": None}
    if any(x in d for x in ("ss al", "screenshot", "ekran görüntüsü", "ekran goruntusu", "ekran resmi")):
        return {"action": "screenshot", "value": None}
    if any(x in d for x in ("kapat", "close", "kapa")):
        cleaned = re.sub(r"\b(kapat|kapa|close|programı|programini|programını|uygulamayı|uygulamayi|şu|su|lütfen|lutfen)\b", " ", d).strip()
        if cleaned:
            return {"action": "close_app_named", "value": cleaned}
    return None

def computer_settings(
    parameters: dict = None,
    response=None,
    player=None,
    session_memory=None,
) -> str:
    if not _PYAUTOGUI:
        return "pyautogui is not installed. Run: pip install pyautogui"

    params      = parameters or {}
    raw_action  = params.get("action", "").strip()
    description = params.get("description", "").strip()
    value       = params.get("value", None)

    if not raw_action and description:
        detected   = _quick_detect(description) or _detect_action(description)
        raw_action = detected.get("action", "")
        if value is None:
            value = detected.get("value")

    action = raw_action.lower().strip().replace(" ", "_").replace("-", "_")

    if not action:
        return "No action could be determined."

    print(f"[Settings] Action: {action}  Value: {value}  OS: {_OS}")
    if player:
        player.write_log(f"[Settings] {action}")

    if action in _DANGEROUS_ACTIONS:
        confirmed = str(params.get("confirmed", "")).lower()
        if confirmed not in ("yes", "true", "1", "confirm"):
            return (
                f"Bu işlem bilgisayarda '{action}' uygulayacak. "
                f"Onay için confirmed=yes ile tekrar çağırın."
            )

    if action == "volume_set":
        try:
            target_volume = _parse_percent(value or 50)
            volume_set(target_volume)
            actual = volume_get()
            suffix = f" Mevcut: %{actual}." if actual is not None else ""
            return f"Ses seviyesi %{target_volume} olarak ayarlandı.{suffix}"
        except Exception as e:
            return f"Ses seviyesi ayarlanamadı: {e}"

    if action == "mute":
        volume_mute_set(True)
        return "Sistem sesi kapatıldı."

    if action == "unmute":
        volume_mute_set(False)
        actual = volume_get()
        suffix = f" Mevcut: %{actual}." if actual is not None else ""
        return "Sistem sesi açıldı." + suffix

    if action in ("youtube_volume_set", "media_volume_set"):
        target_volume = _parse_percent(value or params.get("amount") or 50)
        return youtube_volume_set(target_volume)

    if action in ("bring_to_front", "focus_app", "focus_window"):
        target = str(value or params.get("app_name", "") or params.get("target", "") or params.get("title", "")).strip()
        return bring_window_to_front(target)

    if action in ("maximize_app", "maximize_window"):
        target = str(value or params.get("app_name", "") or params.get("target", "") or params.get("title", "")).strip()
        return maximize_named_window(target)

    if action in ("youtube_sidebar_item", "click_youtube_sidebar_item"):
        return click_youtube_sidebar_item(value or params.get("index") or params.get("number") or 1)

    if action in ("click_search_result", "open_search_result"):
        return click_search_result(value or params.get("index") or params.get("number") or 1)

    if action in ("switch_browser_tab", "switch_tab", "go_to_tab"):
        target = str(value or params.get("query", "") or params.get("tab", "") or params.get("target", "") or params.get("title", "")).strip()
        return switch_browser_tab(target or "youtube")

    if action in ("close_app_named", "close_named_app", "close_program", "kill_app"):
        app = str(value or params.get("app_name", "") or params.get("target", "")).strip()
        return close_app_by_name(app)

    if action == "close_app" and (value or params.get("app_name") or params.get("target")):
        app = str(value or params.get("app_name", "") or params.get("target", "")).strip()
        return close_app_by_name(app)

    if action in ("type_text", "write_on_screen", "type", "write"):
        text = str(value or params.get("text", "")).strip()
        if not text:
            return "Yazılacak metin belirtilmedi."
        enter_after = str(params.get("press_enter", "false")).lower() in ("true", "1", "yes")
        type_text(text, press_enter_after=enter_after)
        return f"Yazıldı: {text[:80]}"

    if action == "press_key":
        key = str(value or params.get("key", "")).strip()
        if not key:
            return "Basılacak tuş belirtilmedi."
        press_key(key)
        return f"Tuşa basıldı: {key}"

    if action in ("reload_n", "refresh_n", "reload_page_n"):
        try:
            reload_page_n(int(value or 1))
            return f"Sayfa {value or 1} kez yenilendi."
        except Exception as e:
            return f"Yenileme başarısız: {e}"

    if action == "scroll_up":
        scroll_up(int(value or 500))
        return "Yukarı kaydırıldı."

    if action == "scroll_down":
        scroll_down(int(value or 500))
        return "Aşağı kaydırıldı."

    func = ACTION_MAP.get(action)
    if not func:
        return f"Bilinmeyen işlem: '{raw_action}'."

    try:
        result = func()
        return str(result) if result else f"Tamamlandı: {action}."
    except Exception as e:
        print(f"[Settings] Action failed ({action}): {e}")
        return f"İşlem başarısız ({action}): {e}"
