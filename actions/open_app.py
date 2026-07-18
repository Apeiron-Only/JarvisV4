import time
import subprocess
import platform
import shutil
import os
import unicodedata
from pathlib import Path

try:
    import psutil
    _PSUTIL = True
except ImportError:
    _PSUTIL = False

try:
    import pyperclip
    _PYPERCLIP = True
except ImportError:
    _PYPERCLIP = False

_SYSTEM = platform.system()

_APP_ALIASES: dict[str, dict[str, str]] = {

    "chrome":             {"Windows": "chrome",                  "Darwin": "Google Chrome",        "Linux": "google-chrome"},
    "google chrome":      {"Windows": "chrome",                  "Darwin": "Google Chrome",        "Linux": "google-chrome"},
    "firefox":            {"Windows": "firefox",                 "Darwin": "Firefox",              "Linux": "firefox"},
    "edge":               {"Windows": "msedge",                  "Darwin": "Microsoft Edge",       "Linux": "microsoft-edge"},
    "brave":              {"Windows": "brave",                   "Darwin": "Brave Browser",        "Linux": "brave-browser"},
    "brave browser":      {"Windows": "brave",                   "Darwin": "Brave Browser",        "Linux": "brave-browser"},
    "tarayıcı":           {"Windows": "brave",                   "Darwin": "Brave Browser",        "Linux": "brave-browser"},
    "tarayici":           {"Windows": "brave",                   "Darwin": "Brave Browser",        "Linux": "brave-browser"},
    "browser":            {"Windows": "brave",                   "Darwin": "Brave Browser",        "Linux": "brave-browser"},
    "safari":             {"Windows": "msedge",                  "Darwin": "Safari",               "Linux": "firefox"},
    "opera":              {"Windows": "opera",                   "Darwin": "Opera",                "Linux": "opera"},
    "whatsapp":           {"Windows": "WhatsApp",                "Darwin": "WhatsApp",             "Linux": "whatsapp"},
    "telegram":           {"Windows": "Telegram",                "Darwin": "Telegram",             "Linux": "telegram"},
    "discord":            {"Windows": "Discord",                 "Darwin": "Discord",              "Linux": "discord"},
    "slack":              {"Windows": "Slack",                   "Darwin": "Slack",                "Linux": "slack"},
    "zoom":               {"Windows": "Zoom",                    "Darwin": "zoom.us",              "Linux": "zoom"},
    "teams":              {"Windows": "msteams",                 "Darwin": "Microsoft Teams",      "Linux": "teams"},
    "skype":              {"Windows": "skype",                   "Darwin": "Skype",                "Linux": "skype"},
    "signal":             {"Windows": "signal",                  "Darwin": "Signal",               "Linux": "signal"},
    "spotify":            {"Windows": "Spotify",                 "Darwin": "Spotify",              "Linux": "spotify"},
    "vlc":                {"Windows": "vlc",                     "Darwin": "VLC",                  "Linux": "vlc"},
    "netflix":            {"Windows": "Netflix",                 "Darwin": "Netflix",              "Linux": "firefox"},
    "vscode":             {"Windows": "code",                    "Darwin": "Visual Studio Code",   "Linux": "code"},
    "visual studio code": {"Windows": "code",                    "Darwin": "Visual Studio Code",   "Linux": "code"},
    "code":               {"Windows": "code",                    "Darwin": "Visual Studio Code",   "Linux": "code"},
    "terminal":           {"Windows": "wt",                      "Darwin": "Terminal",             "Linux": "gnome-terminal"},
    "cmd":                {"Windows": "cmd.exe",                 "Darwin": "Terminal",             "Linux": "bash"},
    "powershell":         {"Windows": "powershell.exe",          "Darwin": "Terminal",             "Linux": "bash"},
    "postman":            {"Windows": "Postman",                 "Darwin": "Postman",              "Linux": "postman"},
    "git":                {"Windows": "git-bash",                "Darwin": "Terminal",             "Linux": "bash"},
    "figma":              {"Windows": "Figma",                   "Darwin": "Figma",                "Linux": "figma"},
    "blender":            {"Windows": "blender",                 "Darwin": "Blender",              "Linux": "blender"},
    "word":               {"Windows": "winword",                 "Darwin": "Microsoft Word",       "Linux": "libreoffice --writer"},
    "excel":              {"Windows": "excel",                   "Darwin": "Microsoft Excel",      "Linux": "libreoffice --calc"},
    "powerpoint":         {"Windows": "powerpnt",                "Darwin": "Microsoft PowerPoint", "Linux": "libreoffice --impress"},
    "libreoffice":        {"Windows": "soffice",                 "Darwin": "LibreOffice",          "Linux": "libreoffice"},
    "notepad":            {"Windows": "notepad.exe",             "Darwin": "TextEdit",             "Linux": "gedit"},
    "textedit":           {"Windows": "notepad.exe",             "Darwin": "TextEdit",             "Linux": "gedit"},
    "explorer":           {"Windows": "explorer.exe",            "Darwin": "Finder",               "Linux": "nautilus"},
    "file explorer":      {"Windows": "explorer.exe",            "Darwin": "Finder",               "Linux": "nautilus"},
    "finder":             {"Windows": "explorer.exe",            "Darwin": "Finder",               "Linux": "nautilus"},
    "task manager":       {"Windows": "taskmgr.exe",             "Darwin": "Activity Monitor",     "Linux": "gnome-system-monitor"},
    "settings":           {"Windows": "ms-settings:",            "Darwin": "System Preferences",   "Linux": "gnome-control-center"},
    "calculator":         {"Windows": "calc.exe",                "Darwin": "Calculator",           "Linux": "gnome-calculator"},
    "remote desktop":     {"Windows": "mstsc.exe",               "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "remote desktop connection": {"Windows": "mstsc.exe",        "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "uzak masaüstü bağlantısı": {"Windows": "mstsc.exe",         "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "uzak masaustu baglantisi": {"Windows": "mstsc.exe",         "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "uzak masaüstü":      {"Windows": "mstsc.exe",               "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "uzak masaustu":      {"Windows": "mstsc.exe",               "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "güç seçenekleri":    {"Windows": "powercfg.cpl",            "Darwin": "System Settings",       "Linux": "gnome-control-center"},
    "guc secenekleri":    {"Windows": "powercfg.cpl",            "Darwin": "System Settings",       "Linux": "gnome-control-center"},
    "güç planı seçin":   {"Windows": "powercfg.cpl",            "Darwin": "System Settings",       "Linux": "gnome-control-center"},
    "guc plani secin":   {"Windows": "powercfg.cpl",            "Darwin": "System Settings",       "Linux": "gnome-control-center"},
    "paint":              {"Windows": "mspaint.exe",             "Darwin": "Preview",              "Linux": "gimp"},
    "instagram":          {"Windows": "Instagram",               "Darwin": "Instagram",            "Linux": "firefox"},
    "tiktok":             {"Windows": "TikTok",                  "Darwin": "TikTok",               "Linux": "firefox"},
    "notion":             {"Windows": "Notion",                  "Darwin": "Notion",               "Linux": "notion"},
    "obsidian":           {"Windows": "Obsidian",                "Darwin": "Obsidian",             "Linux": "obsidian"},
    "capcut":             {"Windows": "CapCut",                  "Darwin": "CapCut",               "Linux": "capcut"},
    "steam":              {"Windows": "steam",                   "Darwin": "Steam",                "Linux": "steam"},
    "epic":               {"Windows": "EpicGamesLauncher",       "Darwin": "Epic Games Launcher",  "Linux": "legendary"},
    "epic games":         {"Windows": "EpicGamesLauncher",       "Darwin": "Epic Games Launcher",  "Linux": "legendary"},
}

_APP_ALIASES.update({
    "tarayıcı": {"Windows": "brave", "Darwin": "Brave Browser", "Linux": "brave-browser"},
    "görev yöneticisi": {"Windows": "taskmgr.exe", "Darwin": "Activity Monitor", "Linux": "gnome-system-monitor"},
    "gorev yoneticisi": {"Windows": "taskmgr.exe", "Darwin": "Activity Monitor", "Linux": "gnome-system-monitor"},
    "uzak masaüstü bağlantısı": {"Windows": "mstsc.exe", "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "uzak masaüstü": {"Windows": "mstsc.exe", "Darwin": "Microsoft Remote Desktop", "Linux": "remmina"},
    "güç seçenekleri": {"Windows": "powercfg.cpl", "Darwin": "System Settings", "Linux": "gnome-control-center"},
    "güç planı seçin": {"Windows": "powercfg.cpl", "Darwin": "System Settings", "Linux": "gnome-control-center"},
})

_APP_ALIASES.update({
    "denetim masası": {"Windows": "control.exe", "Darwin": "System Settings", "Linux": "gnome-control-center"},
    "denetim masasi": {"Windows": "control.exe", "Darwin": "System Settings", "Linux": "gnome-control-center"},
    "control panel": {"Windows": "control.exe", "Darwin": "System Settings", "Linux": "gnome-control-center"},
    "cursor": {"Windows": "cursor", "Darwin": "Cursor", "Linux": "cursor"},
    "antigravity": {"Windows": "antigravity", "Darwin": "Antigravity", "Linux": "antigravity"},
})


def _fold(text: str) -> str:
    text = (text or "").lower().strip()
    text = text.translate(str.maketrans({"ı": "i", "ğ": "g", "ü": "u", "ş": "s", "ö": "o", "ç": "c"}))
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def _normalize(raw: str) -> str:
    key = raw.lower().strip()

    if key in _APP_ALIASES:
        return _APP_ALIASES[key].get(_SYSTEM, raw)

    folded = _fold(key)
    if folded.startswith("denetim mas") or "control panel" in folded:
        return "control.exe"
    for alias_key, os_map in _APP_ALIASES.items():
        folded_alias = _fold(alias_key)
        if alias_key in key or key in alias_key or folded_alias in folded or folded in folded_alias:
            return os_map.get(_SYSTEM, raw)

    return raw  

def _process_names_for(app_name: str) -> set[str]:
    key = app_name.lower().strip()
    mapping = {
        "brave": {"brave.exe", "brave"},
        "chrome": {"chrome.exe", "chrome"},
        "msedge": {"msedge.exe", "msedge"},
        "firefox": {"firefox.exe", "firefox"},
        "mstsc.exe": {"mstsc.exe", "mstsc"},
        "taskmgr.exe": {"taskmgr.exe", "taskmgr"},
        "task manager": {"taskmgr.exe", "taskmgr"},
        "notepad.exe": {"notepad.exe", "notepad"},
        "explorer.exe": {"explorer.exe", "explorer"},
        "calc.exe": {"calculatorapp.exe", "calc.exe", "calculator"},
    }
    return mapping.get(key, {key, f"{key}.exe"})

def _is_running(app_name: str) -> bool:
    if not _PSUTIL:
        return True
    wanted = _process_names_for(app_name)
    try:
        for proc in psutil.process_iter(["name", "exe"]):
            name = (proc.info.get("name") or "").lower()
            exe = Path(proc.info.get("exe") or "").name.lower()
            if name in wanted or exe in wanted:
                return True
    except Exception:
        return False
    return False

def _wait_until_running(app_name: str, timeout: float = 4.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if _is_running(app_name):
            return True
        time.sleep(0.25)
    return _is_running(app_name)

def _window_title_exists(text: str) -> bool:
    text = (text or "").lower().strip()
    if not text:
        return False
    try:
        import pygetwindow as gw
        for title in gw.getAllTitles():
            if text in (title or "").lower():
                return True
    except Exception:
        pass
    return False

def _focus_windows_app(title_or_process: str) -> bool:
    if _SYSTEM != "Windows":
        return False
    try:
        import pygetwindow as gw
        wanted = _fold(title_or_process)
        for win in gw.getAllWindows():
            title = getattr(win, "title", "") or ""
            if wanted and wanted in _fold(title):
                if getattr(win, "isMinimized", False):
                    win.restore()
                win.activate()
                time.sleep(0.2)
                return True
    except Exception:
        pass
    try:
        safe_title = title_or_process.replace("'", "''")
        script = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$ws.AppActivate('{safe_title}')"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=3
        )
        return result.returncode == 0 and "True" in (result.stdout + result.stderr)
    except Exception:
        return False

def _open_windows_start_search(app_name: str, verify_name: str | None = None) -> bool:
    try:
        import pyautogui
        pyautogui.PAUSE = 0.05
        pyautogui.press("win")
        time.sleep(0.35)
        if _PYPERCLIP:
            pyperclip.copy(app_name)
            pyautogui.hotkey("ctrl", "v")
        else:
            pyautogui.write(_fold(app_name), interval=0.02)
        time.sleep(0.45)
        pyautogui.press("enter")
        return _wait_until_running(verify_name or app_name, timeout=6)
    except Exception as e:
        print(f"[open_app] Start search failed: {e}")
        return False

def _windows_executable(app_name: str) -> str | None:
    candidates = []
    if app_name.lower() in {"brave", "brave.exe"}:
        local = os.environ.get("LOCALAPPDATA", "")
        prog = os.environ.get("PROGRAMFILES", "")
        prog86 = os.environ.get("PROGRAMFILES(X86)", "")
        candidates.extend([
            Path(local) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
            Path(prog) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
            Path(prog86) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
        ])
    if app_name.lower() in {"mstsc", "mstsc.exe"}:
        candidates.append(Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "mstsc.exe")
    if app_name.lower() in {"powercfg.cpl", "powercfg"}:
        candidates.append(Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "powercfg.cpl")

    for p in candidates:
        if p.exists():
            return str(p)

    found = shutil.which(app_name) or shutil.which(app_name.split(".")[0])
    return found

def _launch_windows(app_name: str) -> bool:
    if app_name.lower().endswith(".cpl"):
        try:
            subprocess.Popen(["control.exe", app_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1)
            return True
        except Exception:
            pass

    if app_name.lower() in {"brave", "brave.exe"}:
        if _is_running("brave") and (_focus_windows_app("Brave") or _focus_windows_app("brave")):
            return True
        # User prefers the same path as manual launching: Win key -> Brave -> Enter.
        if _open_windows_start_search("brave", verify_name="brave"):
            return True

    executable = _windows_executable(app_name)
    if executable:
        try:
            subprocess.Popen(
                [executable],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return _wait_until_running(app_name)
        except Exception as e:
            print(f"[open_app] subprocess failed: {e}")

    if ":" in app_name:
        try:
            subprocess.Popen(f"start {app_name}", shell=True)
            return _wait_until_running(app_name, timeout=3)
        except Exception:
            pass

    try:
        import pyautogui
        pyautogui.PAUSE = 0.1
        pyautogui.press("win")
        time.sleep(0.7)
        if _PYPERCLIP:
            pyperclip.copy(app_name)
            pyautogui.hotkey("ctrl", "v")
        else:
            pyautogui.write(_fold(app_name), interval=0.05)
        time.sleep(0.9)
        pyautogui.press("enter")
        return _wait_until_running(app_name, timeout=5)
    except Exception as e:
        print(f"[open_app] Start Menu search failed: {e}")

    return False


def _launch_macos(app_name: str) -> bool:

    try:
        result = subprocess.run(
            ["open", "-a", app_name],
            capture_output=True, timeout=8
        )
        if result.returncode == 0:
            time.sleep(1.0)
            return True
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["open", "-a", f"{app_name}.app"],
            capture_output=True, timeout=8
        )
        if result.returncode == 0:
            time.sleep(1.0)
            return True
    except Exception:
        pass

    binary = shutil.which(app_name) or shutil.which(app_name.lower())
    if binary:
        try:
            subprocess.Popen(
                [binary],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(1.0)
            return True
        except Exception:
            pass

    try:
        import pyautogui
        pyautogui.hotkey("command", "space")
        time.sleep(0.6)
        pyautogui.write(app_name, interval=0.05)
        time.sleep(0.8)
        pyautogui.press("enter")
        time.sleep(1.5)
        return True
    except Exception as e:
        print(f"[open_app] Spotlight failed: {e}")

    return False


def _launch_linux(app_name: str) -> bool:

    binary = (
        shutil.which(app_name) or
        shutil.which(app_name.lower()) or
        shutil.which(app_name.lower().replace(" ", "-")) or
        shutil.which(app_name.lower().replace(" ", "_"))
    )
    if binary:
        try:
            subprocess.Popen(
                [binary],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(1.0)
            return True
        except Exception:
            pass

    try:
        subprocess.run(
            ["xdg-open", app_name],
            capture_output=True, timeout=5
        )
        return True
    except Exception:
        pass

    for desktop_name in [
        app_name.lower(),
        app_name.lower().replace(" ", "-"),
        app_name.lower().replace(" ", ""),
    ]:
        try:
            result = subprocess.run(
                ["gtk-launch", desktop_name],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                return True
        except Exception:
            pass

    return False


_OS_LAUNCHERS = {
    "Windows": _launch_windows,
    "Darwin":  _launch_macos,
    "Linux":   _launch_linux,
}

def open_app(
    parameters=None,
    response=None,
    player=None,
    session_memory=None,
) -> str:
    app_name = (parameters or {}).get("app_name", "").strip()

    if not app_name:
        return "No application name provided."

    launcher = _OS_LAUNCHERS.get(_SYSTEM)
    if launcher is None:
        return f"Unsupported operating system: {_SYSTEM}"

    normalized = _normalize(app_name)
    print(f"[open_app] Launching: '{app_name}' → '{normalized}' ({_SYSTEM})")

    if player:
        player.write_log(f"[open_app] {app_name}")

    try:
        if launcher(normalized) or _window_title_exists(app_name) or _window_title_exists(normalized):
            return f"Opened {app_name}."
        if normalized.lower() != app_name.lower():
            if launcher(app_name) or _window_title_exists(app_name):
                return f"Opened {app_name}."
        return (
            f"Could not confirm that {app_name} launched. "
            f"It may still be loading, or it might not be installed."
        )
    except Exception as e:
        print(f"[open_app] Error: {e}")
        return f"Failed to open {app_name}: {e}"
