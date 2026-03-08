#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复功能的脚本
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(__file__))

def test_basic_functionality():
    """测试基本功能"""
    print("🔧 测试基本功能启动...")
    
    try:
        # 尝试导入主程序
        from instruction_manager_gui import InstructionManagerGUI
        
        # 创建测试窗口
        root = tk.Tk()
        root.title("测试 - 指令管理器")
        root.geometry("400x300")
        
        # 创建简单的状态显示
        status_frame = tk.Frame(root)
        status_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tk.Label(status_frame, text="指令管理器功能测试", 
                font=('Microsoft YaHei UI', 14, 'bold')).pack(pady=10)
        
        # 测试结果显示
        results = []
        
        # 1. 测试搜索功能
        search_frame = tk.Frame(status_frame)
        search_frame.pack(fill=tk.X, pady=5)
        tk.Label(search_frame, text="🔍 搜索功能:", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
        search_result = tk.Label(search_frame, text="待测试", fg='orange')
        search_result.pack(side=tk.RIGHT)
        
        # 2. 测试变量编辑
        var_frame = tk.Frame(status_frame)
        var_frame.pack(fill=tk.X, pady=5)
        tk.Label(var_frame, text="✏️ 变量编辑:", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
        var_result = tk.Label(var_frame, text="待测试", fg='orange')
        var_result.pack(side=tk.RIGHT)
        
        # 3. 测试列表显示
        list_frame = tk.Frame(status_frame)
        list_frame.pack(fill=tk.X, pady=5)
        tk.Label(list_frame, text="📋 列表显示:", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
        list_result = tk.Label(list_frame, text="待测试", fg='orange')
        list_result.pack(side=tk.RIGHT)
        
        def run_main_app():
            """启动主应用"""
            try:
                root.destroy()
                main_root = tk.Tk()
                app = InstructionManagerGUI(main_root)
                main_root.mainloop()
            except Exception as e:
                print(f"❌ 启动主应用失败: {e}")
        
        # 启动按钮
        tk.Button(status_frame, text="🚀 启动完整应用", 
                 command=run_main_app, bg='#0078D4', fg='white',
                 font=('Microsoft YaHei UI', 12)).pack(pady=20)
        
        # 显示说明
        help_text = """
📝 测试说明：
1. 点击"启动完整应用"打开主程序
2. 测试搜索框：输入文字查看是否弹出5条结果
3. 测试变量编辑：添加指令时点击变量表格单元格
4. 测试列表选择：点击指令项查看右侧是否只显示该项
5. 测试删除变量：选中变量行后点击删除按钮
        """
        
        help_label = tk.Label(status_frame, text=help_text, 
                             font=('Microsoft YaHei UI', 9), 
                             justify=tk.LEFT, fg='#666666')
        help_label.pack(pady=10)
        
        root.mainloop()
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_basic_functionality()