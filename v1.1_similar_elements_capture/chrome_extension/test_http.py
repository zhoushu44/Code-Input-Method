#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试HTTP服务器连接
"""

import requests
import json

def test_http_server():
    """测试HTTP服务器连接"""
    try:
        # 测试状态端点
        print("测试状态端点...")
        response = requests.get('http://localhost:8080/status')
        if response.status_code == 200:
            print(f"✅ 状态端点正常: {response.json()}")
        else:
            print(f"❌ 状态端点失败: {response.status_code}")
        
        # 测试保存全局变量端点
        print("\n测试保存全局变量端点...")
        test_variable = {
            'name': 'test_button',
            'type': 'id',
            'value': 'id:submit_btn'
        }
        
        response = requests.post('http://localhost:8080/save_global_variable',
                               headers={'Content-Type': 'application/json'},
                               data=json.dumps({'variable': test_variable}))
        
        if response.status_code == 200:
            print(f"✅ 保存全局变量成功: {response.json()}")
        else:
            print(f"❌ 保存全局变量失败: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到HTTP服务器 (localhost:8080)")
        print("请确保Python主程序正在运行")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == '__main__':
    test_http_server()
