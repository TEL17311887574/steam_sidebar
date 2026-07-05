import tkinter as tk
from io import BytesIO
from PIL import Image, ImageTk
import requests
import win32gui
import win32con
import win32event
import win32api
import threading
import config
from concurrent.futures import ThreadPoolExecutor

from steam_utils import get_steam_hwnd, set_steam_hwnd, is_steam_valid, is_steam_minimized, find_steam_hwnd, get_steam_pid, is_steam_process_dead
from friends import fetch_friends

# ---------- 常量 ----------
FRIEND_HEIGHT = 52
BAR_WIDTH = 4
AVATAR_SIZE = 36
MAX_AVATAR_WORKERS = 5

# ---------- 全局变量 ----------
root = None
friends_frame = None
avatar_cache = {}
running = True
executor = ThreadPoolExecutor(max_workers=MAX_AVATAR_WORKERS)
pending_futures = []

# ---------- 头像缓存 ----------
def get_avatar_image(url):
    return avatar_cache.get(url)

# ---------- 创建好友项（Frame） ----------
def create_friend_item(friend):
    """创建一个好友的 Frame，返回 (frame, avatar_label, name_label, game_label)"""
    frame = tk.Frame(friends_frame, bg="#2a3f5e", height=FRIEND_HEIGHT)
    frame.pack(fill=tk.X, pady=1, padx=2, ipady=0)
    frame.pack_propagate(False)  # 固定高度

    # 状态条
    bar_color = "#57cb9c" if friend['state'] in ('在线', '游戏中') else "#3a4a5e"
    bar = tk.Frame(frame, bg=bar_color, width=BAR_WIDTH)
    bar.pack(side=tk.LEFT, fill=tk.Y)

    # 头像占位
    avatar_img = avatar_cache.get(friend['avatar_url'])
    if avatar_img:
        avatar_label = tk.Label(frame, image=avatar_img, bg="#2a3f5e")
    else:
        avatar_label = tk.Label(frame, text="👤", bg="#2a3f5e", fg="white", font=("Arial", 14))
    avatar_label.pack(side=tk.LEFT, padx=(4, 8), pady=4)

    # 文字容器
    text_frame = tk.Frame(frame, bg="#2a3f5e")
    text_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

    # 昵称
    name_label = tk.Label(text_frame, text=friend['name'], bg="#2a3f5e", fg="#c7d5e0",
                          font=("微软雅黑", 10, "bold"), anchor="w")
    name_label.pack(anchor="w")

    # 游戏名（若有）
    if friend['state'] == '游戏中' and friend['game']:
        game_label = tk.Label(text_frame, text=friend['game'], bg="#2a3f5e", fg="#57cb9c",
                              font=("微软雅黑", 9), anchor="w")
        game_label.pack(anchor="w")
    else:
        game_label = None

    # 保存引用
    frame.avatar_url = friend.get('avatar_url')
    frame.avatar_label = avatar_label
    frame.game_label = game_label
    return frame

# ---------- 渲染好友列表（完全重建） ----------
def render_friends(data):
    """清空 friends_frame 并重建所有好友项"""
    global friends_frame
    for widget in friends_frame.winfo_children():
        widget.destroy()

    if isinstance(data, dict) and 'error' in data:
        err_label = tk.Label(friends_frame, text=f"⚠ {data['error']}",
                             fg="red", bg="#171a21", font=("微软雅黑", 10))
        err_label.pack(pady=10)
        return

    for friend in data:
        create_friend_item(friend)

# ---------- 更新单个好友的头像 ----------
def update_friend_avatar(frame, photo):
    """更新指定 Frame 中的头像 Label"""
    if frame and photo:
        frame.avatar_label.config(image=photo)
        frame.avatar_label.image = photo  # 防止垃圾回收

# ---------- 异步加载头像 ----------
def _load_single_avatar(frame):
    """后台线程：加载单个头像，返回 (frame, photo) 或 (frame, None)"""
    url = frame.avatar_url
    if not url:
        return frame, None

    if url in avatar_cache:
        return frame, avatar_cache[url]

    try:
        resp = requests.get(url, timeout=3)
        if resp.status_code == 200:
            img = Image.open(BytesIO(resp.content))
            img = img.resize((AVATAR_SIZE, AVATAR_SIZE), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            avatar_cache[url] = photo
            return frame, photo
        else:
            return frame, None
    except:
        return frame, None

def load_avatars_async():
    """异步加载所有好友的头像（逐个）"""
    global pending_futures
    # 取消之前的任务
    for f in pending_futures:
        f.cancel()
    pending_futures.clear()

    # 收集所有需要加载头像的 Frame
    frames = []
    for child in friends_frame.winfo_children():
        if hasattr(child, 'avatar_url') and child.avatar_url:
            # 如果已缓存，直接更新
            if child.avatar_url in avatar_cache:
                photo = avatar_cache[child.avatar_url]
                root.after(10, lambda f=child, p=photo: update_friend_avatar(f, p))
                continue
            frames.append(child)

    if not frames:
        return

    # 提交任务到线程池
    for frame in frames:
        future = executor.submit(_load_single_avatar, frame)
        pending_futures.append(future)

        def done_callback(fut):
            try:
                frm, photo = fut.result()
                if photo:
                    root.after(10, lambda f=frm, p=photo: update_friend_avatar(f, p))
            except:
                pass
        future.add_done_callback(done_callback)

# ---------- UI 更新入口 ----------
def update_friends_ui(data):
    if not root:
        return
    render_friends(data)
    # 渲染完成后启动异步加载头像
    if isinstance(data, list):
        load_avatars_async()

# ---------- 后台刷新线程 ----------
def update_friends_thread(refresh_interval, url_prefix_ref):
    global running
    if not running:
        return
    if is_steam_minimized():
        if running:
            threading.Timer(refresh_interval, update_friends_thread, args=(refresh_interval, url_prefix_ref)).start()
        return
    data = fetch_friends(url_prefix_ref[0])
    root.after(0, lambda: update_friends_ui(data))
    if running:
        threading.Timer(refresh_interval, update_friends_thread, args=(refresh_interval, url_prefix_ref)).start()

# ---------- 窗口样式 ----------
def set_window_ex_style(hwnd):
    ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
    ex_style = (ex_style | win32con.WS_EX_NOACTIVATE | win32con.WS_EX_TOOLWINDOW) & ~win32con.WS_EX_APPWINDOW
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex_style)

# ---------- 窗口位置跟随 ----------
def update_position(sidebar_width, position_interval):
    global running
    if not root or not running:
        return

    if not is_steam_valid():
        if is_steam_process_dead():
            running = False
            root.after(0, root.destroy)
            return
        new_hwnd, _ = find_steam_hwnd()
        if new_hwnd:
            set_steam_hwnd(new_hwnd)
        else:
            root.withdraw()
            root.after(position_interval, lambda: update_position(sidebar_width, position_interval))
            return

    if win32gui.IsIconic(get_steam_hwnd()):
        root.withdraw()
        root.after(position_interval, lambda: update_position(sidebar_width, position_interval))
        return

    if not root.winfo_ismapped():
        root.deiconify()

    try:
        rect = win32gui.GetWindowRect(get_steam_hwnd())
    except:
        root.after(position_interval, lambda: update_position(sidebar_width, position_interval))
        return

    left, top, right, bottom = rect
    x = right
    y = top
    width = sidebar_width
    height = bottom - top
    root.geometry(f"{width}x{height}+{x}+{y}")

    hwnd = root.winfo_id()
    win32gui.SetWindowPos(hwnd, get_steam_hwnd(), 0, 0, 0, 0,
                          win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)

    set_window_ex_style(hwnd)

    root.after(position_interval, lambda: update_position(sidebar_width, position_interval))

# ---------- 监控 Steam 进程 ----------
def _monitor_steam_process(pid):
    try:
        handle = win32api.OpenProcess(win32con.SYNCHRONIZE, False, pid)
        win32event.WaitForSingleObject(handle, win32event.INFINITE)
        win32api.CloseHandle(handle)
    except:
        return
    global running
    running = False
    root.after(0, root.destroy)

# ---------- 创建主窗口 ----------
def create_sidebar(sidebar_width, refresh_interval, url_prefix, platform):
    global root, friends_frame
    root = tk.Tk()
    root.title("")
    root.overrideredirect(True)
    root.geometry(f"{sidebar_width}x600+0+0")
    root.configure(bg="#171a21")
    root.attributes('-topmost', True)

    set_window_ex_style(root.winfo_id())

    main = tk.Frame(root, bg="#171a21")
    main.pack(fill=tk.BOTH, expand=True)

    # 标题栏（平台切换）
    title_frame = tk.Frame(main, bg="#171a21")
    title_frame.pack(fill=tk.X, pady=5)

    platform_var = tk.IntVar(value=platform)
    url_prefix_ref = [url_prefix]

    tk.Radiobutton(title_frame, text="Steam好友", variable=platform_var, value=0,
                   bg="#171a21", fg="#c7d5e0", selectcolor="#2a3f5e",
                   font=("微软雅黑", 10, "bold"),
                   activebackground="#2a3f5e", activeforeground="#c7d5e0",
                   padx=10).pack(side=tk.LEFT, padx=2)
    tk.Radiobutton(title_frame, text="蒸汽好友", variable=platform_var, value=1,
                   bg="#171a21", fg="#c7d5e0", selectcolor="#2a3f5e",
                   font=("微软雅黑", 10, "bold"),
                   activebackground="#2a3f5e", activeforeground="#c7d5e0",
                   padx=10).pack(side=tk.LEFT, padx=2)

    def on_platform_change(*_):
        new_val = platform_var.get()
        url_prefix_ref[0] = "https://steamcommunity.com" if new_val == 0 else "https://my.steamchina.com"
        threading.Thread(target=lambda: config.save_config({config.CONFIG_KEY_PLATFORM: new_val}), daemon=True).start()
        # 清空并显示加载中
        for w in friends_frame.winfo_children():
            w.destroy()
        load_label = tk.Label(friends_frame, text="切换中...", fg="#c7d5e0", bg="#171a21", font=("微软雅黑", 10))
        load_label.pack(pady=20)

        def fetch_and_update():
            data = fetch_friends(url_prefix_ref[0])
            root.after(0, lambda: update_friends_ui(data))

        threading.Thread(target=fetch_and_update, daemon=True).start()

    platform_var.trace_add("write", on_platform_change)

    # 好友列表容器（滚动区域）
    canvas = tk.Canvas(main, bg="#171a21", highlightthickness=0)
    scrollbar = tk.Scrollbar(main, orient=tk.VERTICAL, command=canvas.yview)
    friends_frame = tk.Frame(canvas, bg="#171a21")

    # 将 friends_frame 放入 Canvas，并设置其宽度与 Canvas 同步
    canvas_window = canvas.create_window((0, 0), window=friends_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # ----- 关键：当 Canvas 尺寸变化时，更新 friends_frame 的宽度 -----
    def on_canvas_configure(event):
        # 设置 friends_frame 的宽度为 Canvas 的宽度
        canvas.itemconfig(canvas_window, width=event.width)
        # 更新滚动区域
        canvas.configure(scrollregion=canvas.bbox("all"))

    canvas.bind("<Configure>", on_canvas_configure)

    # ----- 滚动区域更新（当 friends_frame 内容变化时） -----
    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    friends_frame.bind("<Configure>", on_frame_configure)

    def on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", on_mousewheel)

    # 监控 Steam 进程退出
    pid = get_steam_pid()
    if pid:
        threading.Thread(target=_monitor_steam_process, args=(pid,), daemon=True).start()

    # 启动位置更新
    POSITION_INTERVAL = 100
    root.after(POSITION_INTERVAL, lambda: update_position(sidebar_width, POSITION_INTERVAL))

    # 首次加载好友
    root.after(1000, lambda: threading.Thread(target=update_friends_thread, args=(refresh_interval, url_prefix_ref),
                                              daemon=True).start())

    root.mainloop()