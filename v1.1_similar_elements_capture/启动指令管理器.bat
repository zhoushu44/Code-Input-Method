@echo off
chcp 65001 >nul
title 指令管理器启动器
color 0A

echo.
echo ========================================
echo           指令管理器启动器
echo ========================================
echo.

:: 切换到脚本所在目录
cd /d "%~dp0"

:: 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.7+
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: 检查依赖是否安装
echo [检查] 正在检查依赖包...
python -c "import pyperclip, pandas, openpyxl, websocket, requests" >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装依赖包...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖包安装失败，请检查网络连接
        pause
        exit /b 1
    )
    echo [完成] 依赖包安装完成
)

:: 清理缓存文件
echo [清理] 正在清理缓存文件...
python -c "import os, shutil; [shutil.rmtree(root) for root, dirs, files in os.walk('.') for dir in dirs if dir == '__pycache__']" >nul 2>&1

:: 启动程序
echo [启动] 正在启动指令管理器...
echo.
python instruction_manager_gui.py

:: 程序退出后清理
echo.
echo [清理] 程序已退出，正在清理缓存...
python -c "import os, shutil; [shutil.rmtree(root) for root, dirs, files in os.walk('.') for dir in dirs if dir == '__pycache__']" >nul 2>&1

echo [完成] 缓存清理完成
echo.
pause

