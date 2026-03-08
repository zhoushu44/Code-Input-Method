@echo off
chcp 65001 >nul
echo 正在启动指令管理器...
cd /d "%~dp0"

:: 清理__pycache__文件夹
echo 清理__pycache__文件夹...
python pycache_cleaner.py >nul 2>&1

:: 启动指令管理器
python instruction_manager_gui.py

:: 程序退出后再次清理
python pycache_cleaner.py >nul 2>&1

pause