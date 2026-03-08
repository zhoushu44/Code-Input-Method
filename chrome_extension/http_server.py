#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chrome插件HTTP服务器
用于与指令管理器应用程序通信
"""

import sys
import os

# 防止在chrome_extension目录生成__pycache__
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

# 立即清理当前目录的__pycache__（如果存在）
current_dir = os.path.dirname(os.path.abspath(__file__))
pycache_path = os.path.join(current_dir, '__pycache__')
if os.path.exists(pycache_path):
    import shutil
    try:
        shutil.rmtree(pycache_path, ignore_errors=True)
        print(f"[HTTP服务器] 已清理__pycache__目录")
    except:
        pass

import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import webbrowser

class ChromeExtensionHandler(BaseHTTPRequestHandler):
    """Chrome插件HTTP请求处理器"""
    
    # 类变量，用于存储回调函数
    close_instruction_callback = None
    save_global_variable_callback = None
    focus_main_callback = None
    pending_highlight_action = None
    
    def __init__(self, *args, **kwargs):
        self.highlight_mode = False
        self.captured_element = None
        super().__init__(*args, **kwargs)
    
    def _create_highlight_trigger(self, action):
        """创建高亮触发文件"""
        try:
            # 在chrome_extension目录创建触发文件
            trigger_file = os.path.join(os.path.dirname(__file__), 'highlight_trigger.json')
            trigger_data = {
                'action': action,
                'timestamp': time.time(),
                'processed': False
            }
            with open(trigger_file, 'w', encoding='utf-8') as f:
                json.dump(trigger_data, f)
            print(f"[HTTP服务器] 创建高亮触发文件: {action}")
            
            # 同时设置类变量，用于HTTP状态查询
            ChromeExtensionHandler.pending_highlight_action = {
                'action': action,
                'timestamp': time.time(),
                'processed': False
            }
        except Exception as e:
            print(f"[HTTP服务器] 创建触发文件失败: {e}")
    
    def _notify_extension(self, action):
        """通知Chrome扩展执行操作"""
        try:
            # 这里我们通过文件系统或其他方式与扩展通信
            # 由于Chrome扩展的安全限制，我们使用一个简单的状态文件
            import tempfile
            state_file = os.path.join(tempfile.gettempdir(), 'chrome_extension_state.json')
            state = {
                'action': action,
                'timestamp': time.time(),
                'highlight_mode': self.highlight_mode
            }
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f)
            print(f"[HTTP服务器] 已通知扩展执行: {action}")
        except Exception as e:
            print(f"[HTTP服务器] 通知扩展失败: {e}")
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/status':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                'connected': True,
                'highlightMode': self.highlight_mode,
                'hasElement': self.captured_element is not None,
                'timestamp': time.time()
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif path == '/get_highlight_status':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            # 检查是否有待处理的高亮动作
            if (ChromeExtensionHandler.pending_highlight_action and 
                not ChromeExtensionHandler.pending_highlight_action.get('processed', True)):
                response = {
                    'has_pending_action': True,
                    'action': ChromeExtensionHandler.pending_highlight_action['action'],
                    'timestamp': ChromeExtensionHandler.pending_highlight_action['timestamp']
                }
                print(f"[HTTP服务器] 返回待处理的高亮动作: {response}")
            else:
                response = {'has_pending_action': False}
            
            self.wfile.write(json.dumps(response).encode())
            
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())
    
    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # 读取请求体
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode()) if post_data else {}
        except:
            data = {}
        
        if path == '/start_highlight':
            self.highlight_mode = True
            # 创建一个状态文件，让Chrome扩展知道需要启动高亮
            self._create_highlight_trigger('start')
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            response = {'success': True, 'message': '高亮模式已启动'}
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            print(f"[HTTP服务器] 启动高亮模式请求已处理: {response}")
            
        elif path == '/stop_highlight':
            self.highlight_mode = False
            self.captured_element = None
            # 创建一个状态文件，让Chrome扩展知道需要停止高亮
            self._create_highlight_trigger('stop')
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            response = {'success': True, 'message': '高亮模式已停止'}
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            print(f"[HTTP服务器] 停止高亮模式请求已处理: {response}")
            
        elif path == '/mark_trigger_processed':
            # 标记触发文件为已处理
            try:
                trigger_file = os.path.join(os.path.dirname(__file__), 'highlight_trigger.json')
                if os.path.exists(trigger_file):
                    with open(trigger_file, 'r', encoding='utf-8') as f:
                        trigger_data = json.load(f)
                    trigger_data['processed'] = True
                    with open(trigger_file, 'w', encoding='utf-8') as f:
                        json.dump(trigger_data, f)
                    print("[HTTP服务器] 触发文件已标记为已处理")
                
                # 同时标记类变量为已处理
                if ChromeExtensionHandler.pending_highlight_action:
                    ChromeExtensionHandler.pending_highlight_action['processed'] = True
                    print("[HTTP服务器] 类变量状态已标记为已处理")
                    
            except Exception as e:
                print(f"[HTTP服务器] 标记触发文件失败: {e}")
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            response = {'success': True}
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
        elif path == '/capture':
            if self.captured_element:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(self.captured_element).encode())
            else:
                self.send_response(404)
                self.end_headers()
                response = {'error': '没有选中的元素'}
                self.wfile.write(json.dumps(response).encode())
                
        elif path == '/set_element':
            self.captured_element = data.get('element')
            self.send_response(200)
            self.end_headers()
            response = {'success': True, 'message': '元素信息已更新'}
            self.wfile.write(json.dumps(response).encode())
            
        elif path == '/close_instruction':
            # 关闭指令窗口
            if ChromeExtensionHandler.close_instruction_callback:
                try:
                    ChromeExtensionHandler.close_instruction_callback()
                    self.send_response(200)
                    self.end_headers()
                    response = {'success': True, 'message': '指令窗口已关闭'}
                except Exception as e:
                    self.send_response(500)
                    self.end_headers()
                    response = {'success': False, 'message': f'关闭窗口失败: {str(e)}'}
            else:
                self.send_response(404)
                self.end_headers()
                response = {'success': False, 'message': '回调函数未设置'}
            self.wfile.write(json.dumps(response).encode())

        elif path == '/focus_main':
            # 将主程序窗口置前
            print(f"[HTTP服务器] 接收到主窗口置前请求")
            if ChromeExtensionHandler.focus_main_callback:
                try:
                    print(f"[HTTP服务器] 执行主窗口置前回调...")
                    ChromeExtensionHandler.focus_main_callback()
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    response = {'success': True, 'message': '主窗口置前请求已处理'}
                    print(f"[HTTP服务器] 主窗口置前请求处理成功")
                except Exception as e:
                    print(f"[HTTP服务器] 主窗口置前回调执行失败: {e}")
                    self.send_response(500)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    response = {'success': False, 'message': str(e)}
            else:
                print(f"[HTTP服务器] 主窗口置前回调函数未设置")
                self.send_response(404)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                response = {'success': False, 'message': '回调函数未设置'}
            self.wfile.write(json.dumps(response).encode())
            
        elif path == '/save_global_variable':
            # 保存全局变量
            print(f"[HTTP] 接收到保存全局变量请求: {data}")
            if ChromeExtensionHandler.save_global_variable_callback:
                try:
                    variable_data = data.get('variable', {})
                    print(f"[HTTP] 解析变量数据: {variable_data}")
                    ChromeExtensionHandler.save_global_variable_callback(variable_data)
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    response = {'success': True, 'message': '全局变量已保存'}
                    print(f"[HTTP] 全局变量保存成功")
                except Exception as e:
                    print(f"[HTTP] 保存全局变量异常: {str(e)}")
                    self.send_response(500)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    response = {'success': False, 'message': f'保存全局变量失败: {str(e)}'}
            else:
                print(f"[HTTP] 回调函数未设置")
                self.send_response(404)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                response = {'success': False, 'message': '回调函数未设置'}
            self.wfile.write(json.dumps(response).encode())
            
        else:
            self.send_response(404)
            self.end_headers()
            response = {'error': '路径不存在'}
            self.wfile.write(json.dumps(response).encode())
    
    def do_OPTIONS(self):
        """处理OPTIONS请求（CORS预检）"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        """自定义日志格式"""
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")

def start_server(port=8080, close_callback=None, save_variable_callback=None, focus_main_callback=None):
    """启动HTTP服务器"""
    # 设置回调函数
    ChromeExtensionHandler.close_instruction_callback = close_callback
    ChromeExtensionHandler.save_global_variable_callback = save_variable_callback
    ChromeExtensionHandler.focus_main_callback = focus_main_callback
    
    server_address = ('localhost', port)
    httpd = HTTPServer(server_address, ChromeExtensionHandler)
    
    print(f"Chrome插件HTTP服务器已启动")
    print(f"服务器地址: http://localhost:{port}")
    print(f"状态检查: http://localhost:{port}/status")
    print("按 Ctrl+C 停止服务器")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
        httpd.shutdown()

if __name__ == '__main__':
    import sys
    
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("端口号必须是数字")
            sys.exit(1)
    
    start_server(port)
