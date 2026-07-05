import time
from config import load_config
from steam_utils import find_steam_hwnd, set_steam_hwnd
from ui import create_sidebar

if __name__ == "__main__":
    config = load_config()

    platform = config.get("平台选择(0表示Steam,1表示蒸汽)", 1)
    sidebar_width = config.get("侧边栏宽度", 290)
    refresh_interval = config.get("好友刷新间隔秒", 60)

    if platform == 0:
        url_prefix = "https://steamcommunity.com"
    else:
        url_prefix = "https://my.steamchina.com"

    print("等待 Steam 窗口出现...")
    while True:
        hwnd, _ = find_steam_hwnd()
        if hwnd:
            set_steam_hwnd(hwnd)
            print("找到 Steam 窗口，开始尝试吸附。")
            break
        time.sleep(1)

    create_sidebar(sidebar_width, refresh_interval, url_prefix, platform)