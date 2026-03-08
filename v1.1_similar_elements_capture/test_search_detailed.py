#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
详细测试搜索功能修复
逐步验证单击复制后重新输入关键词的搜索功能
"""

import sys
import time
import tkinter as tk
from instruction_manager_gui import InstructionManagerGUI

def test_search_step_by_step():
    """逐步测试搜索功能"""
    print("=" * 50)
    print("开始详细测试搜索功能...")
    print("=" * 50)
    
    # 创建根窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口
    
    # 创建应用实例
    app = InstructionManagerGUI(root)
    
    # 等待界面初始化
    app.root.update()
    time.sleep(1)
    
    print("\n1. 检查初始状态...")
    initial_text = app.search_entry.get()
    print(f"   搜索框初始内容: '{initial_text}'")
    print(f"   搜索结果数量: {len(app.search_results)}")
    print(f"   搜索弹出框存在: {app.search_popup is not None}")
    
    print("\n2. 第一次搜索测试...")
    # 清空并输入关键词
    app.search_entry.delete(0, tk.END)
    app.search_entry.insert(0, "测试")
    app.search_entry.configure(fg=app.colors['text'])
    app.search_var.set("测试")
    
    # 触发搜索
    print("   触发搜索...")
    app._perform_search()
    time.sleep(0.5)
    
    print(f"   搜索结果数量: {len(app.search_results)}")
    print(f"   搜索弹出框存在: {app.search_popup is not None}")
    
    if not app.search_results:
        print("   ✗ 第一次搜索失败，没有找到结果")
        return False
    
    print("   ✓ 第一次搜索成功")
    
    print("\n3. 单击复制测试...")
    # 选择第一个结果
    app.search_listbox.selection_set(0)
    print("   模拟单击第一个结果...")
    
    # 记录复制前的状态
    before_copy_text = app.search_entry.get()
    before_copy_results = len(app.search_results)
    before_copy_popup = app.search_popup is not None
    
    print(f"   复制前搜索框内容: '{before_copy_text}'")
    print(f"   复制前搜索结果数量: {before_copy_results}")
    print(f"   复制前搜索弹出框存在: {before_copy_popup}")
    
    # 执行单击复制
    app._handle_single_click_delayed()
    time.sleep(0.5)
    
    # 记录复制后的状态
    after_copy_text = app.search_entry.get()
    after_copy_results = len(app.search_results)
    after_copy_popup = app.search_popup is not None
    
    print(f"   复制后搜索框内容: '{after_copy_text}'")
    print(f"   复制后搜索结果数量: {after_copy_results}")
    print(f"   复制后搜索弹出框存在: {after_copy_popup}")
    
    if after_copy_text == "" and after_copy_results == 0 and not after_copy_popup:
        print("   ✓ 单击复制后状态重置成功")
    else:
        print("   ✗ 单击复制后状态重置失败")
        return False
    
    print("\n4. 重新输入关键词测试...")
    # 重新输入关键词
    app.search_entry.delete(0, tk.END)
    app.search_entry.insert(0, "指令")
    app.search_entry.configure(fg=app.colors['text'])
    app.search_var.set("指令")
    
    print("   重新输入关键词: '指令'")
    print("   触发重新搜索...")
    
    # 触发重新搜索
    app._perform_search()
    time.sleep(0.5)
    
    # 记录重新搜索后的状态
    final_text = app.search_entry.get()
    final_results = len(app.search_results)
    final_popup = app.search_popup is not None
    
    print(f"   重新搜索后搜索框内容: '{final_text}'")
    print(f"   重新搜索后结果数量: {final_results}")
    print(f"   重新搜索后弹出框存在: {final_popup}")
    
    if final_results > 0 and final_popup:
        print("   ✓ 重新搜索成功！")
        return True
    else:
        print("   ✗ 重新搜索失败！")
        return False

def test_double_click_comparison():
    """测试双击功能作为对比"""
    print("\n" + "=" * 50)
    print("测试双击功能作为对比...")
    print("=" * 50)
    
    # 创建根窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口
    
    # 创建应用实例
    app = InstructionManagerGUI(root)
    
    # 等待界面初始化
    app.root.update()
    time.sleep(1)
    
    print("\n1. 准备双击测试...")
    # 输入关键词
    app.search_entry.delete(0, tk.END)
    app.search_entry.insert(0, "测试")
    app.search_entry.configure(fg=app.colors['text'])
    app.search_var.set("测试")
    
    # 触发搜索
    app._perform_search()
    time.sleep(0.5)
    
    if not app.search_results:
        print("   ✗ 无法进行双击测试，没有搜索结果")
        return False
    
    print("   ✓ 搜索准备完成")
    
    print("\n2. 双击测试...")
    # 选择第一个结果
    app.search_listbox.selection_set(0)
    print("   模拟双击第一个结果...")
    
    # 记录双击前的状态
    before_double_text = app.search_entry.get()
    before_double_results = len(app.search_results)
    before_double_popup = app.search_popup is not None
    
    print(f"   双击前搜索框内容: '{before_double_text}'")
    print(f"   双击前搜索结果数量: {before_double_results}")
    print(f"   双击前搜索弹出框存在: {before_double_popup}")
    
    # 执行双击
    app.on_search_listbox_double_click(None)
    time.sleep(0.5)
    
    # 记录双击后的状态
    after_double_text = app.search_entry.get()
    after_double_results = len(app.search_results)
    after_double_popup = app.search_popup is not None
    
    print(f"   双击后搜索框内容: '{after_double_text}'")
    print(f"   双击后搜索结果数量: {after_double_results}")
    print(f"   双击后搜索弹出框存在: {after_double_popup}")
    
    if after_double_text == "" and after_double_results == 0 and not after_double_popup:
        print("   ✓ 双击后状态重置成功")
        return True
    else:
        print("   ✗ 双击后状态重置失败")
        return False

if __name__ == "__main__":
    try:
        print("开始详细测试搜索功能修复...")
        
        # 测试单击复制后重新搜索
        click_test_result = test_search_step_by_step()
        
        # 测试双击功能作为对比
        double_test_result = test_double_click_comparison()
        
        print("\n" + "=" * 50)
        print("测试结果总结:")
        print("=" * 50)
        print(f"单击复制后重新搜索: {'✓ 成功' if click_test_result else '✗ 失败'}")
        print(f"双击功能: {'✓ 成功' if double_test_result else '✗ 失败'}")
        
        if click_test_result and double_test_result:
            print("\n🎉 所有测试通过！搜索功能修复成功！")
        else:
            print("\n❌ 部分测试失败，需要进一步修复")
            
    except Exception as e:
        print(f"\n测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n按任意键退出...")
        input()
