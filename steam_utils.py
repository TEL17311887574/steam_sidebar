import win32gui
import win32con
import win32process
import psutil
import os
import winreg
import re

steam_hwnd = None
steam_pid = None


def find_steam_hwnd():
    def enum_callback(hwnd, hwnds):
        if win32gui.IsWindowVisible(hwnd) and not win32gui.IsIconic(hwnd):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc = psutil.Process(pid)
                if proc.name().lower() == "steamwebhelper.exe" and win32gui.GetWindowText(hwnd) == "好友列表":
                    hwnds.append((hwnd, pid))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return True
    hwnds = []
    win32gui.EnumWindows(enum_callback, hwnds)
    if hwnds:
        return hwnds[0]
    return None, None


def is_steam_valid():
    if not steam_hwnd:
        return False
    if not win32gui.IsWindow(steam_hwnd):
        return False
    if win32gui.IsIconic(steam_hwnd):
        return True
    return win32gui.IsWindowVisible(steam_hwnd)


def is_steam_minimized():
    return steam_hwnd and win32gui.IsIconic(steam_hwnd)


def is_steam_process_dead():
    if not steam_pid:
        return True
    return not _is_process_alive(steam_pid)


def _is_process_alive(pid):
    try:
        proc = psutil.Process(pid)
        return proc.is_running()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def get_steam_install_path():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        path = winreg.QueryValueEx(key, "SteamPath")[0]
        winreg.CloseKey(key)
        return path
    except OSError:
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
            path = winreg.QueryValueEx(key, "InstallPath")[0]
            winreg.CloseKey(key)
            return path
        except OSError:
            return None


def get_steam_id():
    path = get_steam_install_path()
    if not path:
        return None
    vdf_path = os.path.join(path, "config", "loginusers.vdf")
    if not os.path.exists(vdf_path):
        return None

    with open(vdf_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r'"(\d+)"\s*\n\s*\{([^}]+)\}'
    matches = re.findall(pattern, content, re.DOTALL)

    for sid, block in matches:
        if re.search(r'"(AutoLogin|AllowAutoLogin)"\s*"1"', block):
            # 当前登录账号
            return sid

    return None


def get_steam_hwnd():
    return steam_hwnd


def get_steam_pid():
    return steam_pid


def set_steam_hwnd(hwnd):
    global steam_hwnd, steam_pid
    steam_hwnd = hwnd
    _, steam_pid = win32process.GetWindowThreadProcessId(hwnd)
