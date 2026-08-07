# Steam 吸附侧边栏 (Steam Snap Sidebar)

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-orange)](LICENSE)

一个吸附在 Steam 好友列表右侧的侧边栏工具。

![screenshot](screenshot.png)

## 功能

- 自动吸附到 Steam 好友列表右侧，跟随窗口移动/缩放
- 实时显示 Steam 好友列表（在线状态、当前游戏）
- 支持 Steam 社区 / 蒸汽平台 切换
- 自动加载好友头像
- 支持滚动浏览好友列表
- Steam 进程关闭时自动退出
- 窗口最小化时自动隐藏，恢复时自动显示

## 使用方法

### 方式一：直接运行 Python 脚本

1. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

2. 运行：
   ```bash
   python main.py
   ```

3. 打包编译：
   ```bash
   python -m PyInstaller --onefile --noconsole --name steam侧边栏 main.py
   ```
### 方式二：使用编译好的 exe

1. 从 [Releases](https://github.com/yourname/steam-snap-sidebar/releases) 下载 `steam侧边栏.exe`
2. 运行 `快捷键部署启动快捷键.bat` 创建桌面快捷方式（可选）

### 配置说明

编辑 `config.ini` 可自定义：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `平台选择(0表示Steam,1表示蒸汽)` | 0=Steam社区, 1=蒸汽平台 | 1 |
| `侧边栏宽度` | 侧边栏宽度(像素) | 290 |
| `好友刷新间隔秒` | 好友列表刷新间隔(秒) | 60 |

或者直接在侧边栏中点击顶部的 RadioButton 切换平台。

## 为什么需要这个项目

```
Steam 好友列表窗口 ──► [蒸汽平台 好友] ──► 只能看蒸汽好友
                                        
Steam 好友列表窗口 ──► [Steam平台 好友] ──► 只能看Steam好友
                                        
         ┌──────────────────────────────┐
         │   两个平台数据不互通          │
         │   好友状态无法同时查看        │
         └──────────────────────────────┘
                   │
                   ▼
         ┌──────────────────────────────┐
         │   [steam吸附侧边栏]          │
         │   吸附在好友列表窗口右侧      │
         │   一键切换 Steam/蒸汽平台     │
         │   随时查看好友状态            │
         └──────────────────────────────┘
                   │
                   ▼
Steam 好友 ──► 在线 / 游戏中 / 离线 ◄── 蒸汽好友
```

## 项目结构

```
steam吸附窗口/
├── main.py          # 程序入口
├── config.py        # 配置读写
├── config.ini       # 用户配置
├── steam_utils.py   # Steam 窗口/进程工具函数
├── friends.py       # 好友列表抓取
├── ui.py            # Tkinter 侧边栏 UI
├── requirements.txt # Python 依赖
└── README.md        # 本文件
```

## 依赖

- Python 3.8+
- Windows (依赖 win32 API)
- [requests](https://pypi.org/project/requests/)
- [beautifulsoup4](https://pypi.org/project/beautifulsoup4/)
- [pywin32](https://pypi.org/project/pywin32/)
- [psutil](https://pypi.org/project/psutil/)
- [Pillow](https://pypi.org/project/Pillow/)

## 技术交流

加我微信：TEL17311887574

<img src="wechat_qrcode.png" alt="微信二维码" width="200">

## 开源协议

[MIT](LICENSE)
