#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试__pycache__预防和清理功能
"""

import os
import sys
import time
import tempfile
import shutil
from pathlib import Path

def create_test_pycache():
    """创建测试用的__pycache__目录"""
    chrome_ext_dir = os.path.join(os.getcwd(), 'chrome_extension')
    test_pycache = os.path.join(chrome_ext_dir, '__pycache__')
    
    if not os.path.exists(test_pycache):
        os.makedirs(test_pycache, exist_ok=True)
        # 创建一个测试文件
        with open(os.path.join(test_pycache, 'test.pyc'), 'w') as f:
            f.write('# test bytecode file')
        print(f"✅ 创建测试__pycache__目录: {test_pycache}")
        return True
    else:
        print(f"⚠️  __pycache__目录已存在: {test_pycache}")
        return True

def test_cleaner_import():
    """测试清理器导入"""
    try:
        from pycache_cleaner import PyCacheCleaner, clean_now
        print("✅ 成功导入pycache_cleaner模块")
        return True
    except ImportError as e:
        print(f"❌ 导入pycache_cleaner失败: {e}")
        return False

def test_immediate_clean():
    """测试立即清理功能"""
    try:
        from pycache_cleaner import clean_now
        
        # 创建测试目录
        create_test_pycache()
        
        # 执行清理
        cleaned_count = clean_now()
        print(f"✅ 立即清理完成，清理了 {cleaned_count} 个目录")
        
        # 检查是否清理成功
        chrome_ext_dir = os.path.join(os.getcwd(), 'chrome_extension')
        test_pycache = os.path.join(chrome_ext_dir, '__pycache__')
        
        if not os.path.exists(test_pycache):
            print("✅ __pycache__目录已成功清理")
            return True
        else:
            print("❌ __pycache__目录仍然存在")
            return False
            
    except Exception as e:
        print(f"❌ 立即清理测试失败: {e}")
        return False

def test_auto_clean():
    """测试自动清理功能"""
    try:
        from pycache_cleaner import start_auto_clean, stop_auto_clean
        
        print("🔄 启动自动清理监控...")
        start_auto_clean(interval=2)  # 2秒间隔用于测试
        
        # 创建测试目录
        print("🔄 创建测试__pycache__目录...")
        create_test_pycache()
        
        # 等待自动清理
        print("⏳ 等待自动清理（5秒）...")
        time.sleep(5)
        
        # 检查结果
        chrome_ext_dir = os.path.join(os.getcwd(), 'chrome_extension')
        test_pycache = os.path.join(chrome_ext_dir, '__pycache__')
        
        success = not os.path.exists(test_pycache)
        
        # 停止监控
        stop_auto_clean()
        
        if success:
            print("✅ 自动清理功能正常工作")
            return True
        else:
            print("❌ 自动清理功能未生效")
            return False
            
    except Exception as e:
        print(f"❌ 自动清理测试失败: {e}")
        return False

def test_prevention_settings():
    """测试预防设置"""
    tests_passed = 0
    
    # 检查sys.dont_write_bytecode
    if sys.dont_write_bytecode:
        print("✅ sys.dont_write_bytecode 已设置")
        tests_passed += 1
    else:
        print("❌ sys.dont_write_bytecode 未设置")
    
    # 检查环境变量
    if os.environ.get('PYTHONDONTWRITEBYTECODE') == '1':
        print("✅ PYTHONDONTWRITEBYTECODE 环境变量已设置")
        tests_passed += 1
    else:
        print("❌ PYTHONDONTWRITEBYTECODE 环境变量未设置")
    
    return tests_passed == 2

def main():
    """主测试函数"""
    print("=" * 60)
    print("__pycache__ 预防和清理功能测试")
    print("=" * 60)
    
    test_results = []
    
    # 测试1: 导入测试
    print("\n[测试1] 模块导入测试")
    test_results.append(test_cleaner_import())
    
    # 测试2: 预防设置测试
    print("\n[测试2] 预防设置测试")
    test_results.append(test_prevention_settings())
    
    # 测试3: 立即清理测试
    print("\n[测试3] 立即清理测试")
    test_results.append(test_immediate_clean())
    
    # 测试4: 自动清理测试
    print("\n[测试4] 自动清理测试")
    test_results.append(test_auto_clean())
    
    # 总结
    passed = sum(test_results)
    total = len(test_results)
    
    print("\n" + "=" * 60)
    print("测试结果总结")
    print("=" * 60)
    print(f"通过: {passed}/{total}")
    
    if passed == total:
        print("🎉 所有测试通过！__pycache__预防和清理功能正常工作")
        print("\n现在可以安全地加载Chrome扩展了：")
        print("1. 打开Chrome浏览器")
        print("2. 进入 chrome://extensions/")
        print("3. 开启'开发者模式'")
        print("4. 点击'加载已解压的扩展程序'")
        print("5. 选择 chrome_extension 目录")
    else:
        print("⚠️  部分测试失败，请检查配置")
    
    return passed == total

if __name__ == "__main__":
    main()
