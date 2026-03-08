#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试搜索功能修复
验证单击复制后重新输入关键词是否能正常搜索
"""

import sys
import time
import tkinter as tk
from instruction_manager_gui import InstructionManagerGUI

def test_search_functionality():
    """测试搜索功能"""
    print("开始测试搜索功能...")
    
    # 创建根窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口
    
    # 创建应用实例
    app = InstructionManagerGUI(root)
    
    # 等待界面初始化
    app.root.update()
    time.sleep(1)
    
    print("1. 测试初始状态...")
    # 检查搜索框初始状态
    search_text = app.search_entry.get()
    print(f"   搜索框初始内容: '{search_text}'")
    
    print("2. 测试输入关键词...")
    # 模拟输入关键词
    app.search_entry.delete(0, tk.END)
    app.search_entry.insert(0, "测试")
    app.search_entry.configure(fg=app.colors['text'])
    app.search_var.set("测试")
    
    # 触发搜索
    app._perform_search()
    time.sleep(0.5)
    
    print(f"   搜索结果数量: {len(app.search_results)}")
    print(f"   搜索弹出框存在: {app.search_popup is not None}")
    
    if app.search_results:
        print("3. 测试单击复制...")
        # 模拟单击第一个结果
        app.search_listbox.selection_set(0)
        app._handle_single_click_delayed()
        time.sleep(0.5)
        
        print("4. 测试复制后重新输入...")
        # 检查搜索状态是否已重置
        search_text_after = app.search_entry.get()
        print(f"   复制后搜索框内容: '{search_text_after}'")
        print(f"   搜索结果已清空: {len(app.search_results) == 0}")
        print(f"   搜索弹出框已隐藏: {app.search_popup is None}")
        
        # 重新输入关键词测试
        app.search_entry.delete(0, tk.END)
        app.search_entry.insert(0, "指令")
        app.search_entry.configure(fg=app.colors['text'])
        app.search_var.set("指令")
        
        # 触发搜索
        app._perform_search()
        time.sleep(0.5)
        
        print(f"   重新搜索后结果数量: {len(app.search_results)}")
        print(f"   重新搜索后弹出框存在: {app.search_popup is not None}")
        
        if len(app.search_results) > 0:
            print("✓ 搜索功能修复成功！单击复制后可以正常重新搜索")
        else:
            print("✗ 搜索功能仍有问题，重新搜索失败")
    else:
        print("✗ 初始搜索失败，无法进行后续测试")
    
    print("5. 测试双击功能...")
    if app.search_results:
        # 模拟双击第一个结果
        app.search_listbox.selection_set(0)
        app.on_search_listbox_double_click(None)
        time.sleep(0.5)
        
        print(f"   双击后搜索框内容: '{app.search_entry.get()}'")
        print(f"   双击后搜索结果已清空: {len(app.search_results) == 0}")
        print(f"   双击后搜索弹出框已隐藏: {app.search_popup is None}")
    
    print("测试完成")
    
    # 清理资源
    try:
        app.root.destroy()
    except:
        pass
    
    return True

if __name__ == "__main__":
    try:
        test_search_functionality()
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("按任意键退出...")
        input()
