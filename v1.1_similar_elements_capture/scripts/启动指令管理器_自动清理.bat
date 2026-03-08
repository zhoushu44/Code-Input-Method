@echo off
chcp 65001 >nul
title 指令管理器 - 自动清理版

echo ================================
echo        指令管理器启动器
echo      (集成__pycache__自动清理)
echo ================================
echo.

echo [1/3] 清理__pycache__文件夹...
python pycache_cleaner.py
if %errorlevel% neq 0 (
    echo 警告: 清理工具运行失败，继续启动...
)

echo.
echo [2/3] 启动指令管理器...
python instruction_manager_gui.py

echo.
echo [3/3] 程序已退出，执行最终清理...
python pycache_cleaner.py >nul 2>&1

echo.
echo 再见！
pause
