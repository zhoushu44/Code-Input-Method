#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
__pycache__ 清理器模块
用于自动清理Python缓存文件
"""

import os
import shutil
import threading
import time
from typing import Optional

class PyCacheCleaner:
    """__pycache__ 清理器类"""
    
    def __init__(self):
        self.cleaner_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.interval = 10  # 默认10秒检查一次
    
    def clean_now(self) -> int:
        """立即清理当前目录及子目录的__pycache__文件夹"""
        cleaned_count = 0
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        try:
            for root, dirs, files in os.walk(current_dir):
                # 避免修改正在遍历的目录列表
                dirs_to_remove = []
                for dir_name in dirs:
                    if dir_name == '__pycache__':
                        pycache_path = os.path.join(root, dir_name)
                        try:
                            shutil.rmtree(pycache_path, ignore_errors=True)
                            cleaned_count += 1
                            print(f"[清理器] 已清理: {pycache_path}")
                        except Exception as e:
                            print(f"[清理器] 清理失败 {pycache_path}: {e}")
                        dirs_to_remove.append(dir_name)
                
                # 从dirs列表中移除已处理的__pycache__目录
                for dir_name in dirs_to_remove:
                    dirs.remove(dir_name)
                    
        except Exception as e:
            print(f"[清理器] 清理过程出错: {e}")
        
        return cleaned_count
    
    def _auto_clean_worker(self):
        """自动清理工作线程"""
        while not self.stop_event.is_set():
            try:
                cleaned_count = self.clean_now()
                if cleaned_count > 0:
                    print(f"[清理器] 自动清理完成，清理了 {cleaned_count} 个__pycache__目录")
            except Exception as e:
                print(f"[清理器] 自动清理出错: {e}")
            
            # 等待指定时间或直到停止信号
            if self.stop_event.wait(self.interval):
                break
    
    def start_auto_clean(self, interval: int = 10):
        """启动自动清理"""
        if self.cleaner_thread and self.cleaner_thread.is_alive():
            print("[清理器] 自动清理已在运行")
            return
        
        self.interval = interval
        self.stop_event.clear()
        self.cleaner_thread = threading.Thread(target=self._auto_clean_worker, daemon=True)
        self.cleaner_thread.start()
        print(f"[清理器] 已启动自动清理，间隔 {interval} 秒")
    
    def stop_auto_clean(self):
        """停止自动清理"""
        if self.cleaner_thread and self.cleaner_thread.is_alive():
            self.stop_event.set()
            self.cleaner_thread.join(timeout=2)
            print("[清理器] 已停止自动清理")

# 全局清理器实例
_cleaner = PyCacheCleaner()

def clean_now() -> int:
    """立即清理__pycache__目录"""
    return _cleaner.clean_now()

def start_auto_clean(interval: int = 10):
    """启动自动清理"""
    _cleaner.start_auto_clean(interval)

def stop_auto_clean():
    """停止自动清理"""
    _cleaner.stop_auto_clean()

if __name__ == "__main__":
    # 测试功能
    print("测试__pycache__清理器...")
    cleaned = clean_now()
    print(f"清理了 {cleaned} 个__pycache__目录")
