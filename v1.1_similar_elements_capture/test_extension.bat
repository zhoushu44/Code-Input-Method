@echo off
echo 启动Chrome开发者工具风格元素捕获测试...
echo.

echo 1. 请确保Chrome扩展已加载
echo 2. 打开 test_uibot_style.html 文件
echo 3. 点击扩展图标，然后点击"启动高亮"按钮
echo 4. 将鼠标移动到页面元素上，会看到蓝色高亮边框（类似Chrome开发者工具）
echo 5. 按Ctrl+点击任何元素来捕获其ID
echo 6. 按ESC键退出高亮模式
echo.

echo 按任意键打开测试页面...
pause >nul

start test_uibot_style.html

echo.
echo Chrome开发者工具风格测试页面已打开！
echo 现在可以测试蓝色高亮边框和元素捕获功能
echo 如果遇到问题，请检查Chrome开发者工具的控制台输出
echo.
pause
