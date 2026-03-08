#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试主窗口置顶功能
"""

import requests
import time
import json

def test_focus_main():
    """测试主窗口置顶功能"""
    print("=== 测试主窗口置顶功能 ===")
    
    try:
        # 测试HTTP服务器是否运行
        print("1. 检查HTTP服务器状态...")
        response = requests.get('http://localhost:8080/status', timeout=5)
        if response.status_code == 200:
            print("   ✓ HTTP服务器正在运行")
            print(f"   状态: {response.json()}")
        else:
            print(f"   ✗ HTTP服务器响应异常: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"   ✗ HTTP服务器连接失败: {e}")
        print("   请确保指令管理器GUI正在运行")
        return False
    
    try:
        # 测试主窗口置顶功能
        print("\n2. 测试主窗口置顶功能...")
        print("   发送置顶请求...")
        
        response = requests.post('http://localhost:8080/focus_main', 
                               headers={'Content-Type': 'application/json'},
                               timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✓ 主窗口置顶请求成功")
            print(f"   响应: {result}")
            
            if result.get('success'):
                print("   ✓ 主窗口应该已经置顶到桌面最前面")
                print("   请检查指令管理器窗口是否已经显示在最前面")
            else:
                print(f"   ✗ 主窗口置顶失败: {result.get('message', '未知错误')}")
                return False
        else:
            print(f"   ✗ 主窗口置顶请求失败: {response.status_code}")
            print(f"   响应内容: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   ✗ 主窗口置顶请求异常: {e}")
        return False
    
    print("\n=== 测试完成 ===")
    print("如果指令管理器窗口已经显示在最前面，说明功能正常工作！")
    return True

def simulate_complete_flow():
    """模拟完整的元素捕获完成流程"""
    print("\n=== 模拟完整的元素捕获完成流程 ===")
    
    # 模拟保存全局变量
    print("1. 模拟保存全局变量...")
    try:
        variable_data = {
            "name": "test_button",
            "type": "id",
            "value": "submit-btn"
        }
        
        response = requests.post('http://localhost:8080/save_global_variable',
                               headers={'Content-Type': 'application/json'},
                               json={'variable': variable_data},
                               timeout=10)
        
        if response.status_code == 200:
            print("   ✓ 全局变量保存成功")
        else:
            print(f"   ✗ 全局变量保存失败: {response.status_code}")
    except Exception as e:
        print(f"   ✗ 全局变量保存异常: {e}")
    
    # 等待一下
    time.sleep(1)
    
    # 模拟主窗口置顶
    print("2. 模拟主窗口置顶...")
    return test_focus_main()

if __name__ == '__main__':
    print("主窗口置顶功能测试工具")
    print("请确保指令管理器GUI正在运行...")
    print()
    
    # 等待用户确认
    input("按回车键开始测试...")
    
    # 执行测试
    success = simulate_complete_flow()
    
    if success:
        print("\n🎉 测试通过！主窗口置顶功能正常工作")
    else:
        print("\n❌ 测试失败！请检查指令管理器GUI是否正在运行")
