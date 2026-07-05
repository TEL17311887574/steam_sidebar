@echo off
chcp 65001 >nul
title Steam 侧边栏

set "scriptDir=%~dp0"
set "sidebarExe=%scriptDir%steam_sidebar.exe"

:: 判断是不是要部署到桌面快捷方式还是直接启动
if not exist "%USERPROFILE%\Desktop\Steam 侧边栏.lnk" goto :deploy
if "%1"=="--deploy" goto :deploy

:launch
    call :check_steam
    if not exist "%sidebarExe%" (
        echo 未找到 steam_sidebar.exe
        pause & exit /b 1
    )
    echo 正在启动 Steam 和侧边栏...
    if exist "%steamPath%" ( start "" "%steamPath%" ) else echo 警告：未找到 Steam.exe，请手动启动
    start "" "%sidebarExe%"
    exit /b

:deploy
    echo 正在部署 Steam 侧边栏快捷方式...
    if not exist "%sidebarExe%" (
        echo 未找到 steam_sidebar.exe，请将本脚本与 exe 放在同一目录
        pause & exit /b 1
    )
    call :check_steam
    call :create_shortcut
    pause
    exit /b

:check_steam
    :: 查 Steam 路径，先查注册表，再查默认位置
    set "steamPath="
    for /f "skip=2 tokens=2*" %%a in ('reg query "HKCU\Software\Valve\Steam" /v "SteamPath" 2^>nul') do set "steamPath=%%b"
    if defined steamPath (
        set "steamPath=%steamPath%\steam.exe"
    ) else (
        for %%p in (
            "C:\Program Files (x86)\Steam\steam.exe"
            "C:\Program Files\Steam\steam.exe"
            "%ProgramFiles%\Steam\steam.exe"
            "%ProgramFiles(x86)%\Steam\steam.exe"
        ) do if exist "%%~p" set "steamPath=%%~p"
    )
    goto :eof

:create_shortcut
    set "desktop=%USERPROFILE%\Desktop"
    set "shortcutName=Steam 侧边栏.lnk"
    set "shortcutPath=%desktop%\%shortcutName%"
    set "icon=%steamPath%"
    if not defined icon set "icon=shell32.dll, 21"

    :: 用 VBS 建快捷方式（支持带空格路径）
    set "vbsFile=%temp%\make_shortcut.vbs"
    ( echo Set objShell = CreateObject("WScript.Shell"^)
      echo Set objLink = objShell.CreateShortcut("%shortcutPath%"^)
      echo objLink.TargetPath = "%scriptDir%deploy.bat"
      echo objLink.WorkingDirectory = "%scriptDir%"
      echo objLink.IconLocation = "%icon%, 0"
      echo objLink.Save
    ) > "%vbsFile%"
    cscript //nologo "%vbsFile%" 2>nul
    del "%vbsFile%"

    if exist "%shortcutPath%" (
        echo 快捷方式已创建：%shortcutName%
        echo 以后双击即可启动 Steam 和侧边栏
        echo 移动目录后，请再次运行本脚本以更新快捷方式
    ) else (
        echo 快捷方式创建失败，请检查权限
    )
    goto :eof
