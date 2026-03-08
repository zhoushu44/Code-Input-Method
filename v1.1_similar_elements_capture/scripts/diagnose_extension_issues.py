#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
诊断Chrome扩展高亮问题
"""

import requests
import time
import json

def test_http_server_endpoints():
    """测试HTTP服务器的各个端点"""
    print("=" * 60)
    print("HTTP服务器端点测试")
    print("=" * 60)
    
    endpoints = [
        ("/status", "GET", "服务器状态"),
        ("/start_highlight", "POST", "启动高亮"),
        ("/stop_highlight", "POST", "停止高亮"),
    ]
    
    for endpoint, method, description in endpoints:
        try:
            print(f"\n测试: {description} ({method} {endpoint})")
            
            if method == "GET":
                response = requests.get(f"http://localhost:8080{endpoint}", timeout=5)
            else:
                response = requests.post(f"http://localhost:8080{endpoint}", timeout=5)
            
            print(f"状态码: {response.status_code}")
            print(f"响应头: {dict(response.headers)}")
            print(f"响应内容: {response.text}")
            
            if response.status_code == 200:
                try:
                    json_data = response.json()
                    print(f"JSON解析: ✅ {json_data}")
                except:
                    print("JSON解析: ❌ 无法解析为JSON")
            
        except requests.exceptions.ConnectionError:
            print(f"❌ 连接失败: 无法连接到服务器")
        except Exception as e:
            print(f"❌ 请求失败: {e}")

def test_extension_communication():
    """测试与Chrome扩展的通信"""
    print("\n" + "=" * 60)
    print("Chrome扩展通信测试")
    print("=" * 60)
    
    try:
        print("\n1. 测试启动高亮...")
        response = requests.post("http://localhost:8080/start_highlight", timeout=5)
        print(f"启动高亮响应: {response.status_code} - {response.text}")
        
        time.sleep(2)
        
        print("\n2. 测试停止高亮...")
        response = requests.post("http://localhost:8080/stop_highlight", timeout=5)
        print(f"停止高亮响应: {response.status_code} - {response.text}")
        
    except Exception as e:
        print(f"❌ 扩展通信测试失败: {e}")

def check_extension_requirements():
    """检查扩展运行要求"""
    print("\n" + "=" * 60)
    print("扩展运行要求检查")
    print("=" * 60)
    
    requirements = [
        "指令管理器GUI正在运行",
        "HTTP服务器在端口8080运行",
        "Chrome浏览器已启动",
        "Chrome扩展已正确加载",
        "Chrome扩展已启用",
        "在目标网页上测试（非chrome://页面）"
    ]
    
    print("请确认以下要求:")
    for i, req in enumerate(requirements, 1):
        print(f"{i}. {req}")
    
    print("\n调试步骤:")
    print("1. 打开Chrome开发者工具 (F12)")
    print("2. 切换到Console标签")
    print("3. 点击扩展图标")
    print("4. 查看控制台输出:")
    print("   - [Background] 扩展图标被点击")
    print("   - [Background] 向标签页发送startHighlight消息")
    print("   - [Content] 收到消息: {action: 'startHighlight'}")
    print("   - [Content] 开始启动高亮模式")
    print("   - [Content] 高亮模式启动完成")
    print("   - [Content] 元素高亮模式已启动，事件监听器已添加")

def provide_troubleshooting_guide():
    """提供故障排除指南"""
    print("\n" + "=" * 60)
    print("故障排除指南")
    print("=" * 60)
    
    issues_solutions = [
        {
            "问题": "HTTP服务器连接失败",
            "解决方案": [
                "确保指令管理器GUI正在运行",
                "检查端口8080是否被占用",
                "重启指令管理器GUI"
            ]
        },
        {
            "问题": "扩展图标点击无反应",
            "解决方案": [
                "检查扩展是否正确加载",
                "在chrome://extensions/页面启用扩展",
                "重新加载扩展",
                "确保在普通网页上测试（非chrome://页面）"
            ]
        },
        {
            "问题": "高亮模式不工作",
            "解决方案": [
                "检查浏览器控制台是否有错误",
                "确保content.js已注入到页面",
                "检查页面是否阻止了脚本执行",
                "尝试刷新页面后重新点击扩展"
            ]
        },
        {
            "问题": "HTTP响应解析失败",
            "解决方案": [
                "检查服务器返回的Content-Type头",
                "确认响应是有效的JSON格式",
                "查看详细的错误日志"
            ]
        }
    ]
    
    for issue_info in issues_solutions:
        print(f"\n❓ {issue_info['问题']}:")
        for solution in issue_info['解决方案']:
            print(f"   • {solution}")

def main():
    """主诊断函数"""
    print("Chrome扩展高亮问题诊断工具")
    print("=" * 60)
    
    # 测试HTTP服务器
    test_http_server_endpoints()
    
    # 测试扩展通信
    test_extension_communication()
    
    # 检查要求
    check_extension_requirements()
    
    # 提供故障排除指南
    provide_troubleshooting_guide()
    
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
    print("如果问题仍然存在，请:")
    print("1. 按照上述故障排除指南操作")
    print("2. 查看浏览器控制台的详细日志")
    print("3. 确保所有组件都正确运行")

if __name__ == "__main__":
    main()
