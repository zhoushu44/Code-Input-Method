#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
指令管理器 - 仿照用户图片的树形界面设计
支持拖拽排序、点击复制内容、树形分类管理
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import os
from datetime import datetime
import pyperclip
import pandas as pd
import threading
import time
import sys

# 防止生成__pycache__文件
sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

# 导入并启动__pycache__清理器
try:
    from pycache_cleaner import start_auto_clean, clean_now
    # 立即清理一次
    cleaned_count = clean_now()
    if cleaned_count > 0:
        print(f"[系统] 已清理 {cleaned_count} 个__pycache__目录")
except ImportError:
    print("[系统] 警告：无法导入pycache_cleaner模块")
    # 定义占位符函数
    def start_auto_clean():
        pass
    def clean_now():
        return 0
except Exception as e:
    print(f"[系统] __pycache__清理异常: {e}")
    # 定义占位符函数
    def start_auto_clean():
        pass
    def clean_now():
        return 0

class ChromeDevTools:
    """Chrome DevTools 通信类"""
    
    def __init__(self):
        self.connected = False
        self.debug_port = 9222
        self.tabs = []
        self.current_tab = None
        self.highlight_active = False
        
    def connect(self):
        """连接到Chrome DevTools"""
        try:
            import requests
            response = requests.get(f"http://localhost:{self.debug_port}/json", timeout=0.8)
            if response.status_code == 200:
                self.tabs = response.json()
                if self.tabs:
                    # 选择第一个标签页
                    self.current_tab = self.tabs[0]
                    self.connected = True
                    print(f"Chrome DevTools连接成功，发现 {len(self.tabs)} 个标签页")
                    return True
        except Exception as e:
            print(f"Chrome DevTools连接失败: {e}")
            print("请确保Chrome已启动并开启调试模式：")
            print("chrome --remote-debugging-port=9222")
        return False
    
    def get_tab_by_url(self, url_pattern):
        """根据URL模式查找标签页"""
        for tab in self.tabs:
            if url_pattern in tab.get('url', ''):
                return tab
        return None
    
    def start_highlight_mode(self):
        """启动元素高亮模式"""
        if not self.connected:
            print("Chrome DevTools未连接")
            return False
            
        try:
            import requests
            # 注入高亮脚本到页面
            script = """
            window.elementCapture = {
                highlightMode: true,
                highlightedElement: null,
                overlay: null,
                
                startHighlight: function() {
                    this.highlightMode = true;
                    document.addEventListener('mouseover', this.handleMouseOver.bind(this));
                    document.addEventListener('mouseout', this.handleMouseOut.bind(this));
                    console.log('元素高亮模式已启动');
                },
                
                stopHighlight: function() {
                    this.highlightMode = false;
                    document.removeEventListener('mouseover', this.handleMouseOver.bind(this));
                    document.removeEventListener('mouseout', this.handleMouseOut.bind(this));
                    if (this.overlay) {
                        this.overlay.remove();
                        this.overlay = null;
                    }
                    console.log('元素高亮模式已停止');
                },
                
                handleMouseOver: function(event) {
                    if (!this.highlightMode) return;
                    var element = event.target;
                    if (element === document.body || element === document.documentElement) return;
                    
                    if (this.overlay) {
                        this.overlay.remove();
                    }
                    
                    this.overlay = this.createHighlightOverlay(element);
                    document.body.appendChild(this.overlay);
                    this.highlightedElement = element;
                },
                
                handleMouseOut: function(event) {
                    if (!this.highlightMode) return;
                    var self = this;
                    setTimeout(function() {
                        if (self.overlay && !self.overlay.matches(':hover')) {
                            self.overlay.remove();
                            self.overlay = null;
                        }
                    }, 100);
                },
                
                createHighlightOverlay: function(element) {
                    var rect = element.getBoundingClientRect();
                    var overlay = document.createElement('div');
                    overlay.style.cssText = 
                        'position: fixed;' +
                        'top: ' + (rect.top + window.scrollY) + 'px;' +
                        'left: ' + (rect.left + window.scrollX) + 'px;' +
                        'width: ' + rect.width + 'px;' +
                        'height: ' + rect.height + 'px;' +
                        'border: 2px solid #ff0000;' +
                        'background-color: rgba(255, 0, 0, 0.1);' +
                        'pointer-events: none;' +
                        'z-index: 999999;' +
                        'box-sizing: border-box;';
                    return overlay;
                },
                
                captureElement: function(x, y) {
                    var element = document.elementFromPoint(x, y);
                    if (!element) return null;
                    
                    var rect = element.getBoundingClientRect();
                    return {
                        id: element.id || '',
                        tagName: element.tagName.toLowerCase(),
                        className: element.className || '',
                        textContent: element.textContent ? element.textContent.trim().substring(0, 100) : '',
                        innerText: element.innerText ? element.innerText.trim().substring(0, 100) : '',
                        xpath: this.getXPath(element),
                        cssSelector: this.getCSSSelector(element),
                        position: {
                            x: rect.left + window.scrollX,
                            y: rect.top + window.scrollY,
                            width: rect.width,
                            height: rect.height
                        }
                    };
                },
                
                getXPath: function(element) {
                    if (element.id) {
                        return '//*[@id="' + element.id + '"]';
                    }
                    var path = [];
                    while (element && element.nodeType === Node.ELEMENT_NODE) {
                        var selector = element.nodeName.toLowerCase();
                        if (element.id) {
                            selector += '[@id="' + element.id + '"]';
                            path.unshift(selector);
                            break;
                        } else {
                            var sibling = element;
                            var nth = 1;
                            while (sibling = sibling.previousElementSibling) {
                                if (sibling.nodeName.toLowerCase() === selector) {
                                    nth++;
                                }
                            }
                            if (nth !== 1) {
                                selector += '[' + nth + ']';
                            }
                        }
                        path.unshift(selector);
                        element = element.parentElement;
                    }
                    return '/' + path.join('/');
                },
                
                getCSSSelector: function(element) {
                    if (element.id) {
                        return '#' + element.id;
                    }
                    var path = [];
                    while (element && element.nodeType === Node.ELEMENT_NODE) {
                        var selector = element.nodeName.toLowerCase();
                        if (element.className) {
                            var classes = element.className.trim().split(/\\s+/);
                            selector += '.' + classes.join('.');
                        }
                        path.unshift(selector);
                        element = element.parentElement;
                    }
                    return path.join(' > ');
                }
            };
            
            window.elementCapture.startHighlight();
            """
            
            # 执行脚本
            response = requests.post(
                f"http://localhost:{self.debug_port}/json/runtime/evaluate",
                json={"expression": script}, timeout=0.8)
            
            if response.status_code == 200:
                self.highlight_active = True
                print("元素高亮模式启动成功")
                return True
            else:
                print(f"启动高亮模式失败: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"启动高亮模式失败: {e}")
            return False
    
    def stop_highlight_mode(self):
        """停止元素高亮模式"""
        if not self.connected:
            return False
            
        try:
            import requests
            response = requests.post(
                f"http://localhost:{self.debug_port}/json/runtime/evaluate",
                json={"expression": "window.elementCapture && window.elementCapture.stopHighlight()"}, timeout=0.8)
            
            if response.status_code == 200:
                self.highlight_active = False
                print("元素高亮模式停止成功")
                return True
            else:
                print(f"停止高亮模式失败: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"停止高亮模式失败: {e}")
            return False
    
    def capture_element(self, x, y):
        """捕获指定坐标的元素"""
        if not self.connected:
            return None
            
        try:
            import requests
            response = requests.post(
                f"http://localhost:{self.debug_port}/json/runtime/evaluate",
                json={"expression": f"window.elementCapture && window.elementCapture.captureElement({x}, {y})"}, timeout=0.8)
            
            if response.status_code == 200:
                result = response.json()
                element_data = result.get('result', {}).get('value')
                if element_data:
                    return element_data
                    
        except Exception as e:
            print(f"捕获元素失败: {e}")
        
        # 返回模拟数据
        return {
            'id': f'element_{x}_{y}',
            'tagName': 'div',
            'className': 'example-class',
            'textContent': '示例元素文本',
            'innerText': '示例元素文本',
            'xpath': f'//div[@id="element_{x}_{y}"]',
            'cssSelector': f'#element_{x}_{y}',
            'position': {'x': x, 'y': y, 'width': 100, 'height': 30}
        }

class InstructionManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("指令")
        self.root.geometry("1000x800")  # 增加窗口高度，确保弹窗完全显示
        self.root.minsize(800, 600)     # 提高最小尺寸
        # 统一UI令牌（后续统一用这些数值，便于风格对齐）
        self.tokens = {
            'radius': 4,
            'gap_x': 10,
            'gap_y': 8,
            'section_gap_y': 15,
            'search_height': 54,
            'toolbar_gap': 8,
            'card_padding': (10, 8),
        }
        
        # 定义变量类型选项
        self.variable_types = [
            "id",
            "class", 
            "TagName",
            "id列表",
            "class列表",
            "TagName列表",
            "字符串",
            "整数",
            "浮点数",
            "布尔值",
            "列表",
            "字典",
            "任意类型"
        ]
        
        # Chrome DevTools实例
        self.chrome_devtools = ChromeDevTools()
        self.mouse_tracking = False
        self.last_mouse_pos = None
        
        # HTTP服务器相关
        self.http_server_thread = None
        self.start_http_server()
        
        # 数据存储
        self.instructions = []
        self.global_variables = []  # 全局变量列表
        self.selected_item = None
        self.search_mode = False
        self.is_search_mode = False  # 搜索模式标志（影响导入/导出显示）
        self.right_panel_hidden = False
        self.list_hidden = False  # 列表隐藏状态
        self.search_results = []  # 搜索结果
        self.search_cache = {}  # 搜索缓存，提升性能
        self.search_selected_index = -1  # 搜索选中项
        self.search_popup = None  # 搜索弹出框
        
        # 相似元素捕获功能
        self.similar_capture_mode = False  # 相似元素捕获模式
        self.captured_elements = []  # 已捕获的元素列表
        self.similar_elements = []  # 找到的相似元素列表
        
        # 颜色配置 - 浏览器弹窗风格
        self.colors = {
            'bg': '#ffffff',
            'sidebar_bg': '#f7f8fa',
            'panel_bg': '#ffffff',
            'toolbar_bg': '#ffffff',
            'selected_bg': '#1677ff',
            'hover_bg': '#f2f7ff',
            'border': '#e5e7eb',
            'shadow': '#00000020',
            'text': '#111827',
            'secondary_text': '#6b7280',
            'primary': '#1677ff',
            'primary_hover': '#3b82f6',
            'success': '#22c55e',
            'danger': '#ef4444',
            'warning': '#f59e0b',
            'muted': '#f3f4f6'
        }
        
        # 字体配置
        self.fonts = {
            'base': ('Microsoft YaHei UI', 10),
            'sm': ('Microsoft YaHei UI', 9),
            'md': ('Microsoft YaHei UI', 10),
            'lg': ('Microsoft YaHei UI', 11),
            'search': ('Microsoft YaHei UI', 15),  # 搜索框专用字体，1.5倍大小
            'mono': ('Consolas', 10)
        }

        # UI 设置（可持久化）
        self.ui_settings = self.load_ui_settings()
        # 将基础字体大小同步到 fonts
        try:
            base_sz = int(self.ui_settings.get('font_base_size', 10))
        except Exception:
            base_sz = 10
        self.fonts['base'] = ('Microsoft YaHei UI', base_sz)
        self.fonts['sm'] = ('Microsoft YaHei UI', max(base_sz - 1, 8))
        self.fonts['md'] = ('Microsoft YaHei UI', base_sz)
        self.fonts['lg'] = ('Microsoft YaHei UI', base_sz + 1)
        
        self.apply_global_fonts()
        self.setup_styles()
        self.setup_ui()
        self.load_data()
        # 延迟初始化树形结构和绑定事件
        self.root.after(100, self.complete_initialization)
        # 确保默认不处于高亮模式（扩展安装/服务启动后强制关闭一次，异步以免卡UI）
        try:
            self.root.after(800, lambda: self._async_stop_highlight())
            self.root.after(2000, lambda: self._async_stop_highlight())
        except Exception:
            pass
        
        # 安装限流日志，避免终端卡顿
        try:
            self._install_quiet_logging()
        except Exception:
            pass
        
        # 设置窗口关闭协议
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 启动自动__pycache__清理监控
        try:
            try:
                from scripts.pycache_cleaner import start_auto_clean, stop_auto_clean  # type: ignore
            except Exception:
                from pycache_cleaner import start_auto_clean, stop_auto_clean  # type: ignore
            try:
                start_auto_clean(interval=10)  # 每10秒检查一次
                print("[系统] 已启动__pycache__自动清理监控")
            except Exception as e:
                print(f"[系统] 启动自动清理监控失败: {e}")
            self._stop_auto_clean = locals().get('stop_auto_clean', None)
        except Exception:
            self._stop_auto_clean = None
        
        # 绑定全局ESC键用于退出捕获模式
        self.root.bind('<KeyPress-Escape>', self.global_escape_handler)
    
    def load_ui_settings(self):
        """UI设置已移除，返回默认值"""
        return {
            'font_base_size': 10,
            'button_size': 'md',
            'left_panel_width': 280,
            'toolbar_height': 44,
            'quiet_log': True
        }

    def save_ui_settings(self):
        """UI设置已移除，空实现"""
        pass

    def apply_ui_settings(self):
        """UI设置已移除，空实现"""
        pass

    # 设置对话框已移除

    def apply_global_fonts(self):
        """应用全局字体（控件创建时引用）"""
        try:
            import tkinter.font as tkfont
            default_font = tkfont.nametofont('TkDefaultFont')
            default_font.configure(family=self.fonts['base'][0], size=self.fonts['base'][1], weight='normal')
            text_font = tkfont.nametofont('TkTextFont')
            text_font.configure(family=self.fonts['base'][0], size=self.fonts['base'][1], weight='normal')
            fixed_font = tkfont.nametofont('TkFixedFont')
            fixed_font.configure(family=self.fonts['mono'][0], size=self.fonts['mono'][1], weight='normal')
        except Exception:
            pass

    def _install_quiet_logging(self):
        """安装限流打印/文件日志，降低终端负担，保留可追溯性。"""
        try:
            import builtins, time, logging, logging.handlers
        except Exception:
            return
        quiet = bool(self.ui_settings.get('quiet_log', True))
        # 基础日志配置
        try:
            logging.basicConfig(level=(logging.ERROR if quiet else logging.INFO))
            # 追加轮转文件日志
            file_handler = logging.handlers.RotatingFileHandler(
                'app.log', maxBytes=1_000_000, backupCount=3, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
            root_logger = logging.getLogger()
            # 避免重复添加
            if not any(isinstance(h, logging.handlers.RotatingFileHandler) for h in root_logger.handlers):
                root_logger.addHandler(file_handler)
        except Exception:
            pass
        if getattr(self, '_orig_print_installed', False):
            return
        self._orig_print_installed = True
        self._orig_print = getattr(builtins, 'print', None)
        self._last_print_ts = 0.0
        self._min_print_interval = 0.2
        self._last_line_prefix = None
        self._last_line_time = 0.0
        self._repeat_count = 0
        def rate_limited_print(*args, **kwargs):
            try:
                line = ' '.join(str(a) for a in args)
                # 安静模式：主要写入文件，限制控制台
                if quiet:
                    logging.debug(line)
                    now = time.time()
                    if (now - self._last_print_ts) < self._min_print_interval:
                        return
                    self._last_print_ts = now
                    prefix = line[:40]
                    if self._last_line_prefix == prefix and (now - self._last_line_time) < 1.0:
                        self._repeat_count += 1
                        return
                    else:
                        self._repeat_count = 0
                        self._last_line_prefix = prefix
                        self._last_line_time = now
                    # 控制台静音：不再输出
                    return
                # 非安静模式，保持原有打印
                if self._orig_print:
                    return self._orig_print(*args, **kwargs)
            except Exception:
                try:
                    if self._orig_print:
                        self._orig_print(*args, **kwargs)
                except Exception:
                    pass
        builtins.print = rate_limited_print

    def create_button(self, parent, text, command, variant='ghost', size='md'):
        """统一按钮工厂：variant=primary/success/danger/warning/ghost；size=sm/md/lg
        所有按钮统一尺寸与内边距，视觉一致。
        """
        colors = self.colors
        # 尺寸映射
        if size == 'sm':
            font = self.fonts['sm']
            pad_x, pad_y = 10, 4
        elif size == 'lg':
            font = self.fonts['lg']
            pad_x, pad_y = 18, 8
        else:
            font = self.fonts['md']
            pad_x, pad_y = 14, 6
        bg = colors['bg']
        fg = colors['text']
        relief = 'solid'
        bd = 1
        if variant == 'primary':
            bg = colors['primary']
            fg = 'white'
            relief = 'flat'
            bd = 0
        elif variant == 'success':
            bg = colors['success']
            fg = 'white'
            relief = 'flat'
            bd = 0
        elif variant == 'danger':
            bg = colors['danger']
            fg = 'white'
            relief = 'flat'
            bd = 0
        elif variant == 'warning':
            bg = colors['warning']
            fg = 'white'
            relief = 'flat'
            bd = 0
        elif variant == 'ghost':
            bg = colors['bg']
            fg = colors['text']  # 使用主文本颜色，确保与其他按钮一致
            relief = 'flat'
            bd = 0
        btn = tk.Button(parent, text=text, command=command,
                        bg=bg, fg=fg, relief=relief, bd=bd,
                        font=font, cursor='hand2', activebackground=bg, activeforeground=fg,
                        padx=pad_x, pady=pad_y)
        # 悬停效果
        def on_enter(e):
            if variant == 'primary':
                btn.configure(bg=colors['primary_hover'])
        def on_leave(e):
            btn.configure(bg=bg)
        btn.bind('<Enter>', on_enter)
        btn.bind('<Leave>', on_leave)
        return btn

    def get_variable_type_description(self, var_type):
        """获取变量类型的描述信息"""
        descriptions = {
            'id': '单个元素ID (如: btn-login)',
            'class': '单个元素类名 (如: nav-menu)',
            'TagName': '单个标签名 (如: form)',
            'id列表': '多个元素ID (如: ["btn-1", "btn-2", "btn-3"])',
            'class列表': '多个类名 (如: ["nav-item", "menu-item"])',
            'TagName列表': '多个标签名 (如: ["input", "button", "select"])',
            '字符串': '文本字符串',
            '整数': '整数数值',
            '浮点数': '小数数值',
            '布尔值': '真/假值',
            '列表': '列表数组',
            '字典': '键值对对象',
            '任意类型': '可以是任何类型的数据'
        }
        return descriptions.get(var_type, f'从Chrome扩展捕获的{var_type}元素')
    
    def global_escape_handler(self, event):
        """全局ESC键处理器"""
        print("[系统] 全局ESC键按下")
        if hasattr(self, 'capture_mode') and self.capture_mode:
            print("[系统] 检测到捕获模式，强制退出")
            self.exit_capture_mode()
            return 'break'
        return None
    
    def on_closing(self):
        """处理窗口关闭事件"""
        try:
            # 停止__pycache__自动清理监控
            try:
                if getattr(self, '_stop_auto_clean', None):
                    self._stop_auto_clean()
                    print("[系统] 已停止__pycache__自动清理监控")
            except Exception:
                pass
            
            # 停止HTTP服务器
            if hasattr(self, 'http_server_thread') and self.http_server_thread:
                # 这里可以添加停止服务器的逻辑
                pass
            
            # 退出捕获模式（如果正在捕获）
            if hasattr(self, 'instruction_window'):
                try:
                    self.instruction_window.destroy()
                except:
                    pass
            
            # 关闭所有弹出窗口
            if hasattr(self, 'search_popup') and self.search_popup:
                try:
                    self.search_popup.destroy()
                except:
                    pass
            
            # 销毁主窗口
            self.root.destroy()
            
        except Exception as e:
            # 如果出现任何错误，强制退出
            import sys
            sys.exit(0)
        
    def setup_styles(self):
        """设置样式"""
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            pass
        # Treeview
        style.configure("Custom.Treeview", 
                       background=self.colors['panel_bg'],
                       foreground=self.colors['text'],
                       fieldbackground=self.colors['panel_bg'],
                       borderwidth=0,
                       font=self.fonts['sm'])
        
        style.map("Custom.Treeview",
                 background=[('selected', self.colors['selected_bg'])],
                 foreground=[('selected', self.colors['text'])])

        # Scrollbar（尽量贴近浏览器样式）
        style.configure('Vertical.TScrollbar', gripcount=0, background=self.colors['muted'],
                        darkcolor=self.colors['muted'], lightcolor=self.colors['muted'],
                        troughcolor=self.colors['panel_bg'], bordercolor=self.colors['panel_bg'],
                        arrowcolor=self.colors['secondary_text'])
        
        # LabelFrame样式 - 确保字体不加粗
        style.configure('TLabelframe', font=('Microsoft YaHei UI', 10))
        style.configure('TLabelframe.Label', font=('Microsoft YaHei UI', 10))
        
    def setup_ui(self):
        """设置用户界面"""
        self.root.configure(bg=self.colors['bg'])
        
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部搜索栏
        self.create_search_bar(main_frame)
        
        # 创建主内容区域 - 与搜索框对齐
        self.main_content_frame = tk.Frame(main_frame, bg=self.colors['bg'])
        self.main_content_frame.pack(fill=tk.BOTH, expand=True, padx=self.tokens['gap_x'], pady=1)
        
        # 创建分割面板
        self.create_split_panel(self.main_content_frame)
        
        # 创建右下角控制按钮组（始终显示）
        self.create_control_buttons(main_frame)
        
    def create_control_buttons(self, parent):
        """创建右下角控制按钮组（始终显示）"""
        # 右下角控制面板
        self.control_panel = tk.Frame(parent, bg=self.colors['bg'])
        self.control_panel.pack(side=tk.BOTTOM, anchor=tk.SE, padx=self.tokens['gap_x']//2, pady=self.tokens['gap_y']//2)
        
        # 按钮容器（水平排列）
        button_container = tk.Frame(self.control_panel, bg=self.colors['bg'])
        button_container.pack()
        
        def make_btn(parent, text, variant, command):
            colors = self.colors
            bg = colors['bg']
            fg = colors['text']
            bd = 1
            relief = 'solid'
            if variant == 'primary':
                bg = colors['primary']
                fg = 'white'
                relief = 'flat'
                bd = 0
            elif variant == 'danger':
                bg = colors['danger']
                fg = 'white'
                relief = 'flat'
                bd = 0
            elif variant == 'success':
                bg = colors['success']
                fg = 'white'
                relief = 'flat'
                bd = 0
            elif variant == 'ghost':
                bg = colors['bg']
                fg = colors['secondary_text']
                relief = 'flat'
                bd = 0
            btn = tk.Button(parent, text=text, command=command,
                            bg=bg, fg=fg, relief=relief, bd=bd,
                            font=('Microsoft YaHei UI', 9), cursor='hand2')
            if variant in ('primary','danger','success'):
                def on_enter(e):
                    btn.configure(bg=colors['primary_hover'] if variant=='primary' else bg)
                def on_leave(e):
                    btn.configure(bg=bg)
                btn.bind('<Enter>', on_enter)
                btn.bind('<Leave>', on_leave)
            return btn

        # 置顶按钮
        self.top_btn = self.create_button(button_container, "置顶", self.toggle_window_topmost, 'ghost', self.ui_settings.get('button_size', 'md'))
        self.top_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))
        
        # 导入按钮（改为灰色文本样式）
        self.import_btn = self.create_button(button_container, "导入", self.import_instructions, 'ghost', self.ui_settings.get('button_size', 'md'))
        self.import_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))
        
        # 导出按钮（改为灰色文本样式）
        self.export_btn = self.create_button(button_container, "导出", self.export_instructions, 'ghost', self.ui_settings.get('button_size', 'md'))
        self.export_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))

        # 搜索模式按钮（仅控制布局，不改变搜索逻辑）
        self.search_mode_btn = self.create_button(button_container, "搜索模式", lambda: self.apply_mode('search'), 'ghost', self.ui_settings.get('button_size', 'md'))
        self.search_mode_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))
        
        # 完整模式按钮（显示列表+指令）
        self.hide_content_btn = self.create_button(button_container, "完整模式", lambda: self.apply_mode('full'), 'ghost', self.ui_settings.get('button_size', 'md'))
        self.hide_content_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))
        
        # 列表模式按钮（只显示列表）
        self.hide_list_btn = self.create_button(button_container, "列表模式", lambda: self.apply_mode('list'), 'ghost', self.ui_settings.get('button_size', 'md'))
        self.hide_list_btn.pack(side=tk.LEFT, padx=(0, self.tokens['toolbar_gap']))
        
        # 缩小按钮已移除

        # 统一底部五个按钮的字体与样式为"导入/导出"一致
        unified_font = self.fonts[self.ui_settings.get('button_size', 'md')]
        for btn in (self.top_btn, self.import_btn, self.export_btn, self.search_mode_btn, self.hide_content_btn, self.hide_list_btn):
            btn.configure(
                bg=self.colors['bg'],
                fg=self.colors['text'],
                relief='flat',
                bd=0,
                font=unified_font,
                activebackground=self.colors['bg'],
                activeforeground=self.colors['text']
            )
        # 初始化一次导入导出可见性（以防启动即处于搜索模式）
        try:
            self.update_import_export_visibility()
        except Exception:
            pass

    def create_search_bar(self, parent):
        """创建搜索栏"""
        self.search_frame = tk.Frame(parent, bg=self.colors['toolbar_bg'], height=self.tokens['search_height'])
        self.search_frame.pack(fill=tk.X, padx=self.tokens['gap_x'], pady=(self.tokens['gap_y']+2, self.tokens['gap_y']//2))
        self.search_frame.pack_propagate(False)
        
        # 搜索输入框 - 统一风格
        search_container = tk.Frame(self.search_frame, bg=self.colors['bg'], relief='solid', bd=1)
        search_container.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        search_icon = tk.Label(search_container, text="🔍", bg=self.colors['bg'], 
                              fg=self.colors['text'], font=self.fonts['md'])
        search_icon.pack(side=tk.LEFT, padx=(8, 4))
        
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(search_container, textvariable=self.search_var,
                                   bg=self.colors['bg'], relief='flat', bd=0,
                                   font=self.fonts['search'], fg=self.colors['text'])
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8), pady=max(4, (self.tokens['search_height']-24)//2))
        self.search_entry.insert(0, "搜索指令...")
        self.search_entry.bind('<FocusIn>', self.on_search_focus_in)
        self.search_entry.bind('<FocusOut>', self.on_search_focus_out)
        self.search_entry.bind('<KeyPress>', self.on_search_keypress)
        self.search_entry.bind('<Up>', self.on_search_up)
        self.search_entry.bind('<Down>', self.on_search_down)
        self.search_entry.bind('<Return>', self.on_search_enter)
        
        # 在搜索框创建后绑定搜索事件
        self._search_trace_id = self.search_var.trace('w', self.on_search_change)
        # 添加数字键选择功能
        for i in range(1, 6):  # 1-5数字键
            self.search_entry.bind(f'<Key-{i}>', lambda e, idx=i-1: self.on_number_key(e, idx))
        
        # 搜索模式按钮已移除，搜索框会自动拉长填充空间
        
    def create_split_panel(self, parent):
        """创建分割面板 - 与搜索框对齐"""
        self.paned = tk.PanedWindow(parent, orient=tk.HORIZONTAL, bg=self.colors['bg'],
                              sashwidth=4, sashrelief='flat', showhandle=False)
        self.paned.pack(fill=tk.BOTH, expand=True)
        
        # 左侧树形面板
        self.create_tree_panel(self.paned)
        
        # 右侧内容面板
        self.create_content_panel(self.paned)
        
        # 设置初始分割比例 - 给右侧面板更多空间
        self.root.after(100, lambda: self.paned.sash_place(0, 250, 0))
        
    def create_tree_panel(self, parent):
        """创建左侧树形面板"""
        self.tree_frame = tk.Frame(parent, bg=self.colors['sidebar_bg'], width=int(self.ui_settings.get('left_panel_width', 280)))
        self.tree_frame.pack_propagate(False)
        
        # 创建树形视图容器
        tree_container = tk.Frame(self.tree_frame, bg=self.colors['sidebar_bg'])
        tree_container.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # 创建树形视图
        self.tree = ttk.Treeview(tree_container, style="Custom.Treeview", show='tree')
        
        # 为左侧树添加滚动条
        tree_scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        tree_scrollbar.pack(side="right", fill="y")
        
        # 绑定事件
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_select)
        self.tree.bind('<Double-1>', self.on_tree_double_click)
        self.tree.bind('<Button-3>', self.on_tree_right_click)  # 右键菜单
        
        # 为左侧树绑定独立的鼠标滚轮事件
        self.tree.bind('<MouseWheel>', self.on_tree_mousewheel)
        
        parent.add(self.tree_frame)
        
    def create_content_panel(self, parent):
        """创建右侧内容面板"""
        self.content_frame = tk.Frame(parent, bg=self.colors['bg'])
        
        # 顶部工具栏 - 与左侧面板上对齐
        toolbar_frame = tk.Frame(self.content_frame, bg=self.colors['toolbar_bg'], height=int(self.ui_settings.get('toolbar_height', 44)))
        toolbar_frame.pack(fill=tk.X, padx=0, pady=0)
        toolbar_frame.pack_propagate(False)
        
        # 按钮
        def make_toolbar_btn(text, variant, command):
            # 使用设置中的按钮大小
            btn_size = self.ui_settings.get('button_size', 'md')
            return self.create_button(toolbar_frame, text, command, variant, btn_size)

        add_btn = make_toolbar_btn("+ 添加", 'primary', self.add_instruction)
        add_btn.pack(side=tk.LEFT, padx=(10, 5), pady=5)
        
        edit_btn = make_toolbar_btn("编辑", 'ghost', self.edit_instruction)
        edit_btn.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        delete_btn = make_toolbar_btn("删除", 'ghost', self.delete_instruction)
        delete_btn.pack(side=tk.LEFT, padx=(0, 5), pady=5)

        # 隐藏/显示左侧面板（按需求移除该按钮）

        # 设置按钮已移除
        
        # 指令列表区域
        list_frame = tk.Frame(self.content_frame, bg=self.colors['bg'])
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
        
        # 创建滚动区域
        self.canvas = tk.Canvas(list_frame, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=self.colors['bg'])
        
        # 设置画布滚动区域和绑定事件
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        # 创建画布窗口，并使其宽度跟随容器
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 只为右侧canvas绑定鼠标滚轮事件
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)
        # 让右侧指令卡片区域自适应宽度
        def _resize_scrollable(event=None):
            try:
                cw = self.canvas.winfo_width()
                self.canvas.itemconfigure(self.canvas_window, width=cw)
            except Exception:
                pass
        self.canvas.bind('<Configure>', lambda e: _resize_scrollable())
        
        # 全局变量管理区域
        self.create_global_variables_panel(self.content_frame)
        
        parent.add(self.content_frame)
        
    def create_global_variables_panel(self, parent):
        """创建全局变量管理面板"""
        # 全局变量区域（在右下角）
        global_var_frame = tk.LabelFrame(parent, text="全局变量", 
                                         font=('Microsoft YaHei UI', 10),
                                         bg=self.colors['bg'], height=260)
        global_var_frame.pack(fill=tk.X, padx=self.tokens['gap_x'], pady=(self.tokens['gap_y']//2, self.tokens['gap_y']))
        global_var_frame.pack_propagate(False)
        
        # 工具栏
        toolbar = tk.Frame(global_var_frame, bg=self.colors['bg'])
        toolbar.pack(fill=tk.X, padx=self.tokens['gap_x'], pady=(self.tokens['gap_y']//2, self.tokens['gap_y']//2))
        
        btn_size = self.ui_settings.get('button_size', 'md')
        self.create_button(toolbar, "+ 添加变量", self.add_global_variable, 'primary', btn_size).pack(side=tk.LEFT, padx=(0, 3))
        self.create_button(toolbar, "删除选中", self.delete_global_variable, 'danger', btn_size).pack(side=tk.LEFT, padx=(0, 3))
        self.create_button(toolbar, "清空全部", self.clear_all_global_variables, 'warning', btn_size).pack(side=tk.LEFT, padx=(0, 3))
        self.create_button(toolbar, "获取元素", self.get_element, 'success', btn_size).pack(side=tk.LEFT)
        
        # 变量表格
        table_frame = tk.Frame(global_var_frame, bg=self.colors['bg'])
        table_frame.pack(fill=tk.BOTH, expand=True, padx=self.tokens['gap_x'], pady=(0, self.tokens['gap_y']//2))
        
        # 创建全局变量表格
        columns = ('变量名称', '参数方向', '类型', '默认值', '描述')
        self.global_vars_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=6)
        
        # 设置列标题和宽度
        self.global_vars_tree.heading('变量名称', text='变量名称')
        self.global_vars_tree.heading('参数方向', text='参数方向')
        self.global_vars_tree.heading('类型', text='类型')
        self.global_vars_tree.heading('默认值', text='默认值')
        self.global_vars_tree.heading('描述', text='描述')
        
        self.global_vars_tree.column('变量名称', width=100)
        self.global_vars_tree.column('参数方向', width=80)
        self.global_vars_tree.column('类型', width=80)
        self.global_vars_tree.column('默认值', width=100)
        self.global_vars_tree.column('描述', width=120)
        
        # 表格滚动条
        global_var_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.global_vars_tree.yview)
        self.global_vars_tree.configure(yscrollcommand=global_var_scrollbar.set)
        
        self.global_vars_tree.pack(side="left", fill="both", expand=True)
        global_var_scrollbar.pack(side="right", fill="y")
        
        # 绑定编辑事件
        self.global_vars_tree.bind('<Button-1>', self.on_global_var_click)
        self.global_vars_tree.bind('<Double-1>', self.on_global_var_double_click)
        
        # 编辑控件（初始隐藏）
        self.global_var_edit_entry = None
        self.global_var_edit_combo = None
        self.current_global_edit_item = None
        self.current_global_edit_col = None
        
        # 初始化全局变量数据
        self.refresh_global_variables_table()
        
    def populate_tree(self):
        """填充树形结构"""
        # 清空现有项目
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # 按类别分组
        categories = {}
        for instruction in self.instructions:
            category = instruction.get('category', 'default')
            if category not in categories:
                categories[category] = []
            categories[category].append(instruction)
        
        # 使用实例属性的分类名称映射
        if not hasattr(self, 'category_names'):
            self.category_names = {
                'ai': 'AI', 'web': '网页自动化', 'automation': '自动化',
                'analysis': '分析处理', 'media': '媒体处理', 'default': '其他'
            }
        
        first_category = None
        # 显示所有分类，包括空分类
        for category, instructions in categories.items():
            category_name = self.category_names.get(category, category)
            cat_node = self.tree.insert('', 'end', f'cat_{category}', 
                                      text=f'{category_name} ({len(instructions)})', open=True)
            if first_category is None:
                first_category = f'cat_{category}'
            
            # 添加指令到分类下
            for instruction in instructions:
                item_id = f"item_{instruction['id']}"
                self.tree.insert(cat_node, 'end', item_id, text=instruction['title'])
        
        # 显示所有在category_names中但可能没有指令的分类
        for category_key, category_name in self.category_names.items():
            if category_key not in categories:
                cat_node = self.tree.insert('', 'end', f'cat_{category_key}', 
                                          text=f'{category_name} (0)', open=True)
                if first_category is None:
                    first_category = f'cat_{category_key}'
        
        # 默认选中第一个分类
        if first_category:
            self.tree.selection_set(first_category)
            self.refresh_instruction_list(first_category)
        
    def on_tree_select(self, event):
        """树形视图选择事件"""
        selection = self.tree.selection()
        if selection:
            item_id = selection[0]
            self.refresh_instruction_list(item_id)
            
    def on_tree_double_click(self, event):
        """树形视图双击事件"""
        item = self.tree.identify('item', event.x, event.y)
        if item and item.startswith('item_'):
            # 双击指令项，打开代码浏览对话框
            instruction_id = int(item.replace('item_', ''))
            instruction = next((inst for inst in self.instructions if inst['id'] == instruction_id), None)
            if instruction:
                self.open_code_browser(instruction)
        elif item and item.startswith('cat_'):
            # 双击分类节点进行重命名
            self.edit_category_name(item)
                
    def create_instruction_item(self, parent, instruction, index):
        """创建指令项"""
        # 卡片容器：统一风格与间距
        item_frame = tk.Frame(parent, bg=self.colors['bg'], relief='solid', bd=1, height=65)
        item_frame.pack(pady=4, padx=self.tokens['gap_x'], anchor='nw', fill='x')
        item_frame.pack_propagate(False)  # 禁止容器根据内容调整大小
        
        # 使用字典存储指令ID映射
        if not hasattr(self, 'instruction_widgets'):
            self.instruction_widgets = {}
        self.instruction_widgets[instruction['id']] = item_frame
        print(f"[调试] 创建指令项 {instruction['id']}，添加到instruction_widgets")
        
        # 内容容器
        content_frame = tk.Frame(item_frame, bg=self.colors['bg'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=self.tokens['card_padding'][0], pady=self.tokens['card_padding'][1])
        
        # 左侧图标
        icon_frame = tk.Frame(content_frame, bg=self.colors['bg'])
        icon_frame.pack(side=tk.LEFT, padx=(0, self.tokens['gap_x']//2))
        
        icon_text = self.get_instruction_icon(instruction.get('category', 'default'))
        icon_label = tk.Label(icon_frame, text=icon_text, bg=self.colors['bg'], 
                             font=('Microsoft YaHei UI', 13), fg='#0078D4')  # 10*1.3=13
        icon_label.pack()
        
        # 右侧文本内容
        text_frame = tk.Frame(content_frame, bg=self.colors['bg'])
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(text_frame, text=instruction['title'], 
                              bg=self.colors['bg'], fg=self.colors['text'],
                              font=('Microsoft YaHei UI', 10), anchor='w')  # 8*1.3=10
        title_label.pack(fill=tk.X)
        
        # 内容预览 - 只显示一行
        content_text = instruction['content']
        if content_text:
            # 只取第一行，移除换行符
            lines = content_text.split('\n')
            first_line = lines[0].strip()
            # 限制长度，确保只显示一行
            content_preview = first_line[:35] + "..." if len(first_line) > 35 else first_line
        else:
            content_preview = "无内容描述"
        
        content_label = tk.Label(text_frame, text=content_preview, 
                                bg=self.colors['bg'], fg=self.colors['secondary_text'],
                                font=('Microsoft YaHei UI', 9), anchor='w')  # 移除wraplength，确保不换行
        content_label.pack(fill=tk.X, pady=(1, 0))
        
        # 绑定点击事件
        self.bind_item_events(item_frame, instruction)
        self.bind_item_events(content_frame, instruction)
        self.bind_item_events(text_frame, instruction)
        self.bind_item_events(title_label, instruction)
        self.bind_item_events(content_label, instruction)
        
        return item_frame
        
    def get_instruction_icon(self, category):
        """根据类别获取图标"""
        icons = {
            'default': '📝', 'ai': '🤖', 'web': '🌐', 'automation': '⚙️',
            'analysis': '📊', 'media': '🎨', 'custom': '✨'
        }
        return icons.get(category, '📝')
    
    def get_category_list(self):
        """获取所有分类列表，用于下拉菜单"""
        if not hasattr(self, 'category_names'):
            self.category_names = {
                'ai': 'AI', 'web': '网页自动化', 'automation': '自动化',
                'analysis': '分析处理', 'media': '媒体处理', 'default': '其他'
            }
        
        # 返回分类键名列表（用于内部逻辑）
        return list(self.category_names.keys())
    
    def get_category_display_list(self):
        """获取分类显示名称列表，用于下拉菜单显示"""
        if not hasattr(self, 'category_names'):
            self.category_names = {
                'ai': 'AI', 'web': '网页自动化', 'automation': '自动化',
                'analysis': '分析处理', 'media': '媒体处理', 'default': '其他'
            }
        
        # 返回分类显示名称列表
        return list(self.category_names.values())
    
    def update_category_combos(self):
        """更新所有类别下拉菜单的选项"""
        category_list = self.get_category_list()
        
        # 更新指令编辑对话框中的类别下拉菜单
        if hasattr(self, 'category_combo_refs'):
            for combo in self.category_combo_refs:
                if combo.winfo_exists():
                    combo['values'] = category_list
        
    def bind_item_events(self, widget, instruction):
        """绑定项目事件"""
        # 使用变量跟踪点击状态，避免双击被单击干扰
        widget._click_timer = None
        
        def handle_click(event):
            # 如果有双击定时器在运行，说明这是双击的一部分，忽略单击
            if widget._click_timer:
                widget.after_cancel(widget._click_timer)
                widget._click_timer = None
                return
            
            # 延迟执行单击，给双击一个机会
            widget._click_timer = widget.after(300, lambda: self._execute_single_click(instruction, widget))
        
        def handle_double_click(event):
            # 取消单击定时器
            if widget._click_timer:
                widget.after_cancel(widget._click_timer)
                widget._click_timer = None
            
            # 立即执行双击
            self.on_instruction_double_click(instruction)
        
        widget.bind('<Button-1>', handle_click)
        widget.bind('<Double-1>', handle_double_click)
        widget.bind('<Button-3>', lambda e: self.show_instruction_context_menu(e, instruction))  # 右键菜单
        widget.bind('<Enter>', lambda e: self.on_item_hover(widget, True))
        widget.bind('<Leave>', lambda e: self.on_item_hover(widget, False))
    
    def _execute_single_click(self, instruction, widget):
        """执行单击事件"""
        widget._click_timer = None
        self.on_instruction_click(instruction)
        
    def on_instruction_click(self, instruction):
        """处理指令点击事件 - 高亮选中的指令"""
        # 选中当前指令
        self.selected_item = instruction['id']
        print(f"[调试] 点击指令，设置selected_item = {self.selected_item}")
        
        # 高亮显示选中的指令
        self.highlight_instruction_item(instruction)
        
        # 不调用show_single_instruction，保持显示所有指令
        # self.show_single_instruction(instruction)
    
    def on_instruction_double_click(self, instruction):
        """处理指令双击事件 - 打开代码浏览对话框"""
        self.open_code_browser(instruction)
            
    def show_single_instruction(self, instruction):
        """在右侧指令框中只显示当前选中的指令"""
        # 清空现有内容
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        # 重置指令映射
        if hasattr(self, 'instruction_widgets'):
            self.instruction_widgets = {}
            
        # 只显示当前选中的指令
        self.create_instruction_item(self.scrollable_frame, instruction, 0)
        
        # 更新画布滚动区域
        self.root.after_idle(lambda: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # 重新应用选中状态
        self.highlight_instruction_item(instruction)
            
    def show_instruction_preview(self, instruction):
        """在界面上显示指令预览（如果有预览区域）"""
        # 这里可以在未来添加指令预览功能
        # 目前只是占位方法
        pass
            
    def copy_instruction_content(self, instruction):
        """直接复制指令内容到剪贴板（用于右键菜单）"""
        try:
            # 立即复制，但在单独线程中处理
            import threading
            threading.Thread(target=self._thread_copy_content, args=(instruction,), daemon=True).start()
        except Exception as e:
            print(f"复制操作启动失败: {e}")
            self.show_status_message(f"✗ 复制启动失败: {e}")
            
    def _thread_copy_content(self, instruction):
        """在线程中执行复制操作，避免阻塞主线程"""
        try:
            # 在线程中执行真正的复制操作
            print(f"[调试] 开始复制操作: {instruction['title']}")
            pyperclip.copy(instruction['content'])
            print(f"[调试] 复制操作完成: {instruction['title']}")
            # 线程安全地更新GUI
            self.root.after(0, lambda: self._copy_success_callback(instruction))
        except Exception as e:
            print(f"复制失败: {e}")
            self.root.after(0, lambda: self.show_status_message(f"✗ 复制失败: {str(e)}"))
            
    def _copy_success_callback(self, instruction):
        """复制成功的回调，在主线程中执行"""
        try:
            self.selected_item = instruction['id']
            # 只打印消息，不显示状态消息
            print(f"已复制: {instruction['title']}")
        except Exception as e:
            print(f"复制回调失败: {e}")
            
    def _async_copy_content(self, instruction):
        """异步执行复制操作（保留用于兼容性）"""
        self._thread_copy_content(instruction)
            
    def show_status_message(self, message):
        """在窗口标题栏显示状态消息，不阻塞界面"""
        try:
            original_title = "指令"
            # 临时改变窗口标题显示状态
            self.root.title(f"{original_title} - {message}")
            # 2秒后恢复原标题
            self.root.after(2000, lambda: self.root.title(original_title))
        except Exception as e:
            print(f"显示状态消息失败: {e}")
                
    def show_copy_success_message_async(self):
        """异步显示复制成功消息，避免阻塞界面"""
        # 创建一个轻量级的成功提示，不使用 grab_set
        try:
            success_window = tk.Toplevel(self.root)
            success_window.title("成功")
            success_window.geometry("200x60")
            success_window.transient(self.root)
            success_window.overrideredirect(True)  # 无边框，更轻量
            
            # 居中显示
            success_window.geometry("+%d+%d" % (
                self.root.winfo_rootx() + 250,
                self.root.winfo_rooty() + 150
            ))
            
            # 设置背景色和圆角效果
            success_window.configure(bg='#4CAF50')
            
            label = tk.Label(success_window, text="✓ 已复制", 
                            font=('Microsoft YaHei UI', 10), 
                            fg='white', bg='#4CAF50')
            label.pack(expand=True)
            
            # 500ms后自动关闭，减少等待时间
            success_window.after(500, success_window.destroy)
        except Exception as e:
            print(f"显示复制提示失败: {e}")
            
    def show_copy_success_message(self):
        """显示复制成功消息（保留用于兼容性）"""
        # 重定向到异步版本
        self.show_copy_success_message_async()
            
    def complete_initialization(self):
        """完成初始化"""
        # 填充树形结构
        self.populate_tree()
        # 刷新全局变量表格
        self.refresh_global_variables_table()
        # 如果未选择任何分类，默认显示全部指令
        try:
            selection = self.tree.selection()
            if not selection:
                self.load_all_instructions()
            else:
                self.refresh_instruction_list(selection[0])
        except Exception:
            self.load_all_instructions()
        
        # 绑定快捷键
        self.root.bind('<F12>', lambda e: self.force_restore_window())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        self.root.bind('<Control-s>', lambda e: self.save_data())
        self.root.bind('<Control-n>', lambda e: self.add_instruction())
        self.root.bind('<F5>', lambda e: self.refresh_instruction_list())
        self.root.bind('<Control-f>', lambda e: self.search_entry.focus_set())
        self.root.bind('<Escape>', lambda e: self.clear_search())
    
    def force_restore_window(self):
        """强制恢复窗口状态"""
        try:
            print("[系统] 强制恢复窗口状态...")
            self.root.deiconify()
            self.root.state('normal')
            self.root.lift()
            self.root.focus_force()
            self.root.attributes('-topmost', True)
            self.root.after(100, lambda: self.root.attributes('-topmost', False))
            print("[系统] 窗口状态已恢复")
        except Exception as e:
            print(f"[系统] 恢复窗口状态失败: {e}")
        
    def load_all_instructions(self):
        """加载所有指令到列表中"""
        # 清空现有内容
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        # 重置映射
        if hasattr(self, 'instruction_widgets'):
            self.instruction_widgets = {}
        
        # 清空搜索缓存，因为指令内容可能已更新
        self.search_cache.clear()
            
        # 显示所有指令
        for i, instruction in enumerate(self.instructions):
            self.create_instruction_item(self.scrollable_frame, instruction, i)
            
        # 更新画布滚动区域
        self.root.after_idle(lambda: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # 重新应用选中状态
        if self.selected_item:
            selected_instruction = next((inst for inst in self.instructions if inst['id'] == self.selected_item), None)
            if selected_instruction:
                self.highlight_instruction_item(selected_instruction)
            
    def show_instruction_context_menu(self, event, instruction):
        """显示指令右键菜单"""
        # 选中当前指令
        self.selected_item = instruction['id']
        
        # 高亮显示当前指令项
        self.highlight_instruction_item(instruction)
        
        # 创建右键菜单
        context_menu = tk.Menu(self.root, tearoff=0)
        context_menu.add_command(label="编辑", command=lambda: self.edit_instruction())
        context_menu.add_command(label="删除", command=lambda: self.delete_instruction())
        context_menu.add_separator()
        context_menu.add_command(label="复制", command=lambda: self.copy_instruction_content(instruction))
        
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
            
    def highlight_instruction_item(self, instruction):
        """高亮显示指令项"""
        print(f"[调试] 尝试高亮指令 {instruction['id']}")
        # 清除之前的高亮
        self.clear_all_highlights()
        
        # 找到对应的指令项并高亮
        if hasattr(self, 'instruction_widgets') and instruction['id'] in self.instruction_widgets:
            widget = self.instruction_widgets[instruction['id']]
            if widget.winfo_exists():  # 检查widget是否还存在
                print(f"[调试] 找到widget，应用高亮")
                self.change_item_bg_recursive(widget, self.colors['selected_bg'])
            else:
                print(f"[调试] widget不存在")
        else:
            print(f"[调试] instruction_widgets不存在或指令ID不在映射中")
            if hasattr(self, 'instruction_widgets'):
                print(f"[调试] 当前instruction_widgets: {list(self.instruction_widgets.keys())}")
            else:
                print(f"[调试] instruction_widgets属性不存在")
                
    def clear_all_highlights(self):
        """清除所有高亮"""
        if hasattr(self, 'instruction_widgets'):
            for widget in self.instruction_widgets.values():
                if widget.winfo_exists():  # 检查widget是否还存在
                    self.change_item_bg_recursive(widget, self.colors['bg'])
                    
    def refresh_instruction_list(self, tree_item_id):
        """刷新右侧指令列表"""
        # 清空现有内容
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        # 重置指令映射
        if hasattr(self, 'instruction_widgets'):
            self.instruction_widgets = {}
            
        # 根据选中的树节点过滤指令
        filtered_instructions = []
        
        if tree_item_id.startswith('cat_'):
            # 选中分类节点 - 显示该分类下的所有指令
            category = tree_item_id.replace('cat_', '')
            filtered_instructions = [inst for inst in self.instructions if inst.get('category', 'default') == category]
        elif tree_item_id.startswith('item_'):
            # 选中指令节点 - 只显示该指令
            instruction_id = int(tree_item_id.replace('item_', ''))
            instruction = next((inst for inst in self.instructions if inst['id'] == instruction_id), None)
            if instruction:
                filtered_instructions = [instruction]
        else:
            # 默认显示所有指令
            filtered_instructions = self.instructions
                
        # 创建指令项
        for i, instruction in enumerate(filtered_instructions):
            self.create_instruction_item(self.scrollable_frame, instruction, i)
            
        # 更新画布滚动区域
        self.root.after_idle(lambda: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # 重新应用选中状态
        if self.selected_item:
            print(f"[调试] refresh_instruction_list: 尝试重新应用选中状态 {self.selected_item}")
            selected_instruction = next((inst for inst in filtered_instructions if inst['id'] == self.selected_item), None)
            if selected_instruction:
                print(f"[调试] 找到选中的指令，重新应用高亮")
                self.highlight_instruction_item(selected_instruction)
            else:
                print(f"[调试] 选中的指令不在当前过滤列表中")
        else:
            print(f"[调试] refresh_instruction_list: 没有选中的指令")
    
    def on_search_change(self, *args):
        """搜索内容变化 - 优化版本"""
        # 取消之前的延迟搜索
        if hasattr(self, '_search_delay_id'):
            self.root.after_cancel(self._search_delay_id)
        
        # 延迟搜索，避免频繁触发
        self._search_delay_id = self.root.after(150, self._perform_search)
    
    def _perform_search(self):
        """执行实际搜索 - 防抖优化 + 缓存机制"""
        search_text = self.search_var.get().lower()
        print(f"[调试] 搜索文本: '{search_text}'")
        print(f"[调试] 当前搜索结果数量: {len(self.search_results)}")
        print(f"[调试] 当前搜索弹出框存在: {self.search_popup is not None}")
        
        if search_text == "搜索指令...":
            print("[调试] 搜索文本是占位符，跳过搜索")
            return
            
        if not search_text.strip():
            # 空搜索时隐藏弹出框
            print("[调试] 搜索文本为空，隐藏弹出框")
            self.hide_search_popup()
            return
        
        print(f"[调试] 指令总数: {len(self.instructions)}")
        
        # 检查缓存
        if search_text in self.search_cache:
            self.search_results = self.search_cache[search_text]
            print(f"[调试] 使用缓存结果，找到 {len(self.search_results)} 个匹配项")
        else:
            # 搜索匹配的指令（显示所有匹配结果）
            self.search_results = []
            for instruction in self.instructions:
                if (search_text in instruction['title'].lower() or 
                    search_text in instruction['content'].lower()):
                    self.search_results.append(instruction)
            
            print(f"[调试] 搜索完成，找到 {len(self.search_results)} 个匹配项")
            
            # 缓存结果（限制缓存大小）
            if len(self.search_cache) > 50:
                # 清除最旧的缓存项
                oldest_key = next(iter(self.search_cache))
                del self.search_cache[oldest_key]
            self.search_cache[search_text] = self.search_results.copy()
        
        if self.search_results:
            print("[调试] 显示搜索弹出框")
            # 直接显示弹出框，不添加延迟
            self.show_search_popup()
        else:
            print("[调试] 没有搜索结果，隐藏弹出框")
            self.hide_search_popup()
        
    def on_item_hover(self, widget, is_enter):
        """处理项目悬停"""
        if is_enter:
            # 鼠标进入时，如果不是选中状态，显示悬停效果
            if not self.is_instruction_selected(widget):
                self.change_item_bg_recursive(widget, self.colors['hover_bg'])
        else:
            # 鼠标离开时，如果不是选中状态，恢复普通背景
            if not self.is_instruction_selected(widget):
                self.change_item_bg_recursive(widget, self.colors['bg'])
    
    def is_instruction_selected(self, widget):
        """检查指令是否被选中"""
        if not hasattr(self, 'instruction_widgets') or not self.selected_item:
            return False
        
        # 检查当前widget是否对应选中的指令
        for instruction_id, mapped_widget in self.instruction_widgets.items():
            if mapped_widget == widget and instruction_id == self.selected_item:
                return True
        return False
            
    def change_item_bg_recursive(self, widget, color):
        """递归改变背景色"""
        try:
            widget.configure(bg=color)
            # 如果是选中状态（蓝色背景），设置文字为白色
            if color == self.colors['selected_bg']:
                widget.configure(fg='white')
            else:
                widget.configure(fg=self.colors['text'])
        except:
            pass
        for child in widget.winfo_children():
            self.change_item_bg_recursive(child, color)
            
    def on_search_focus_in(self, event):
        """搜索框获得焦点"""
        current_text = self.search_entry.get()
        if current_text == "搜索指令...":
            self.search_entry.delete(0, tk.END)
            self.search_entry.configure(fg=self.colors['text'])
        elif not current_text:
            # 如果输入框为空，确保颜色正确
            self.search_entry.configure(fg=self.colors['text'])
            
    def on_search_focus_out(self, event):
        """搜索框失去焦点"""
        if not self.search_entry.get():
            self.search_entry.insert(0, "搜索指令...")
            self.search_entry.configure(fg='#999999')  # 使用占位符颜色
    
    def toggle_search_mode(self):
        """切换搜索模式"""
        self.search_mode = not self.search_mode
        if self.search_mode:
            # 进入搜索模式，只显示搜索框
            self.search_entry.focus_set()
        else:
            # 退出搜索模式，恢复正常显示
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, "搜索指令...")
            selection = self.tree.selection()
            if selection:
                self.refresh_instruction_list(selection[0])
    
    def toggle_right_panel(self):
        """切换右侧面板显示/隐藏（功能已移除）"""
        pass

    def toggle_left_panel(self):
        """隐藏/显示左侧面板"""
        try:
            if hasattr(self, 'tree_frame') and self.tree_frame:
                if self.tree_frame.winfo_ismapped():
                    self.tree_frame.pack_forget()
                else:
                    if hasattr(self, 'paned'):
                        self.paned.add(self.tree_frame, before=self.content_frame)
        except Exception:
            pass
    
    def move_to_top(self):
        """将选中指令移动到顶部"""
        if self.selected_item is None:
            messagebox.showwarning("警告", "请先选择要置顶的指令")
            return
            
        # 找到指令并移动到顶部
        instruction_index = -1
        for i, inst in enumerate(self.instructions):
            if inst['id'] == self.selected_item:
                instruction_index = i
                break
                
        if instruction_index >= 0:
            instruction = self.instructions.pop(instruction_index)
            self.instructions.insert(0, instruction)
            self.save_data()
            self.populate_tree()
    
    def add_category(self):
        """添加新分类"""
        # 定义可修改的分类名称映射
        if not hasattr(self, 'category_names'):
            self.category_names = {
                'ai': 'AI', 'web': '网页自动化', 'automation': '自动化',
                'analysis': '分析处理', 'media': '媒体处理', 'default': '其他'
            }
        
        # 创建新分类对话框
        dialog = CategoryDialog(self.root, "添加新分类")
        if dialog.result:
            category_key, category_name = dialog.result
            
            # 检查键名是否已存在
            if category_key in self.category_names:
                messagebox.showerror("错误", f"分类 '{category_name}' 已存在")
                return
            
            # 添加到分类名称映射
            self.category_names[category_key] = category_name
            # 重新填充树形结构
            self.populate_tree()
            # 更新所有类别下拉菜单
            self.update_category_combos()
            messagebox.showinfo("成功", f"分类 '{category_name}' 已添加")
    
    def delete_category(self, category_item):
        """删除分类"""
        category = category_item.replace('cat_', '')
        
        # 检查该分类下是否有指令
        category_instructions = [inst for inst in self.instructions if inst.get('category', 'default') == category]
        if category_instructions:
            if messagebox.askyesno("确认删除", f"分类 '{category}' 下还有 {len(category_instructions)} 个指令，确定要删除吗？\n删除后这些指令将移动到'其他'分类。"):
                # 将指令移动到'其他'分类
                for inst in category_instructions:
                    inst['category'] = 'default'
                self.save_data()
                self.populate_tree()
                messagebox.showinfo("成功", f"分类 '{category}' 已删除，其下的指令已移动到'其他'分类")
        else:
            if messagebox.askyesno("确认删除", f"确定要删除分类 '{category}' 吗？"):
                # 这里可以添加删除分类的逻辑，但通常分类是预定义的
                messagebox.showinfo("提示", f"分类 '{category}' 是系统预定义分类，无法删除")
    
    def edit_category_name(self, category_item):
        """编辑分类名称"""
        category = category_item.replace('cat_', '')
        # 定义可修改的分类名称映射
        if not hasattr(self, 'category_names'):
            self.category_names = {
                'ai': 'AI', 'web': '网页自动化', 'automation': '自动化',
                'analysis': '分析处理', 'media': '媒体处理', 'default': '其他'
            }
        
        current_name = self.category_names.get(category, category)
        new_name = simpledialog.askstring("编辑分类名称", "请输入新的分类名称:", initialvalue=current_name)
        
        if new_name and new_name.strip() and new_name != current_name:
            # 更新分类名称映射
            self.category_names[category] = new_name.strip()
            # 重新填充树形结构
            self.populate_tree()
            # 更新所有类别下拉菜单
            self.update_category_combos()
    
    def open_code_browser(self, instruction):
        """打开代码浏览对话框"""
        try:
            # 传递主应用实例而不是 root 窗口
            dialog = CodeBrowserDialog(self, instruction)
            return dialog.result
        except Exception as e:
            print(f"打开对话框错误: {e}")
            import traceback
            traceback.print_exc()
    
    def add_global_variable(self):
        """添加全局变量"""
        new_var = {
            'name': f'全局变量{len(self.global_variables) + 1}',
            'direction': '输入',  # 默认参数方向为"输入"
            'type': '字符串',
            'default': '',
            'description': ''
        }
        self.global_variables.append(new_var)
        self.refresh_global_variables_table()
        self.save_global_variables()
        
        # 自动选中新增的行并编辑名称
        items = self.global_vars_tree.get_children()
        if items:
            self.global_vars_tree.selection_set(items[-1])
            self.start_edit_global_var_cell(items[-1], '变量名称')
    
    def delete_global_variable(self):
        """删除选中的全局变量"""
        selection = self.global_vars_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请选中要删除的变量")
            return
        
        # 获取选中项的值
        variables_to_delete = []
        for selected_item in selection:
            try:
                item_values = self.global_vars_tree.item(selected_item, 'values')
                if item_values and len(item_values) > 0:
                    var_name = item_values[0]  # 第一列是变量名称
                    variables_to_delete.append(var_name)
            except tk.TclError:
                continue
        
        if not variables_to_delete:
            messagebox.showwarning("警告", "未找到有效的选中变量")
            return
        
        # 显示确认对话框
        var_names = ", ".join(variables_to_delete)
        if messagebox.askyesno("确认删除", f"确定要删除以下全局变量吗？\n{var_names}"):
            # 结束编辑状态
            self.end_global_var_edit()
            
            # 从变量列表中删除
            original_count = len(self.global_variables)
            self.global_variables = [var for var in self.global_variables if var.get('name', '') not in variables_to_delete]
            deleted_count = original_count - len(self.global_variables)
            
            # 刷新表格显示
            self.refresh_global_variables_table()
            self.save_global_variables()
    
    def clear_all_global_variables(self):
        """清空所有全局变量"""
        if not self.global_variables:
            messagebox.showinfo("提示", "当前没有全局变量")
            return
        
        # 显示确认对话框
        count = len(self.global_variables)
        if messagebox.askyesno("确认清空", f"确定要清空所有 {count} 个全局变量吗？\n此操作不可撤销！"):
            # 结束编辑状态
            self.end_global_var_edit()
            
            # 清空变量列表
            self.global_variables.clear()
            
            # 刷新表格显示
            self.refresh_global_variables_table()
            self.save_global_variables()
            
            messagebox.showinfo("完成", f"已清空所有 {count} 个全局变量")
    
    def get_element(self):
        """获取元素功能"""
        # 启动元素捕获模式
        self.start_element_capture()
    
    def start_element_capture(self):
        """启动元素捕获模式"""
        # 立即设置捕获状态，给用户即时反馈
        self.capture_mode = True
        self.captured_element = None
        self.overlay_position = 'top_left'
        
        # 立即最小化窗口，不等待高亮启动
        try:
            self.was_minimized_by_capture = True
            self.root.iconify()
        except Exception:
            pass
        
        # 后台异步启动高亮，不阻塞UI
        def start_async():
            try:
                # 跳过服务检查，直接尝试启动高亮
                self.start_chrome_extension_highlight()
            except Exception:
                pass
        
        try:
            import threading
            threading.Thread(target=start_async, daemon=True).start()
        except Exception:
            start_async()

    def _post_highlight_ui_adjust(self):
        """高亮成功后再进行窗口调整，减少卡顿与焦点抖动"""
        try:
            self.was_minimized_by_capture = True
            self.root.update_idletasks()
            self.root.iconify()
        except Exception as e:
            print(f"[系统] 最小化主窗口失败: {e}")

    def ensure_highlight_backend_ready(self):
        """跳过服务检查，直接尝试启动 - 极速版"""
        # 为了最大速度，跳过所有检查，直接返回
        pass
    
    def start_chrome_extension_highlight(self):
        """通过HTTP API启动Chrome扩展的高亮模式"""
        try:
            import requests
            
            # 发送启动高亮的请求到HTTP服务器（极短超时）
            response = requests.post(
                "http://localhost:8080/start_highlight",
                headers={'Content-Type': 'application/json'},
                timeout=0.5
            )
            
            # 减少调试输出，避免终端卡顿
            if response.status_code != 200:
                print(f"[系统] HTTP请求失败: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    success = result.get('success', False)
                    message = result.get('message', '无消息')
                    return success
                except ValueError:
                    return False
            return False
                
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            return False
        except Exception:
            return False
    
    def stop_chrome_extension_highlight(self):
        """通过HTTP API停止Chrome扩展的高亮模式"""
        try:
            import requests
            
            # 发送停止高亮的请求到HTTP服务器（极短超时）
            response = requests.post(
                "http://localhost:8080/stop_highlight",
                timeout=0.3
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('success', False)
            return False
                
        except Exception:
            return False

    def _async_stop_highlight(self):
        """在后台线程中停止高亮，避免阻塞UI启动。"""
        try:
            import threading
            threading.Thread(target=self.stop_chrome_extension_highlight, daemon=True).start()
        except Exception:
            try:
                self.stop_chrome_extension_highlight()
            except Exception:
                pass
    
    def open_local_test_page(self):
        """打开本地测试页面"""
        import webbrowser
        import os
        
        # 获取当前目录下的test_page.html文件
        test_file = os.path.join(os.getcwd(), "test_page.html")
        
        if os.path.exists(test_file):
            # 使用file://协议打开本地文件
            file_url = f"file:///{test_file.replace(os.sep, '/')}"
            webbrowser.open(file_url)
            print(f"[系统] 已打开本地测试页面: {file_url}")
        else:
            print(f"[系统] 警告：找不到test_page.html文件")
    
    def create_capture_instructions(self):
        """已弃用：根据需求，捕获时不再显示桌面弹窗"""
        return
    
    def on_instruction_mouse_move(self, event):
        """处理操作提示窗口的鼠标移动事件 - 窗口躲避"""
        if self.overlay_position == 'top_left':
            # 从左上角移动到右下角
            self.move_instruction_to_bottom_right()
        elif self.overlay_position == 'bottom_right':
            # 从右下角移动到左上角
            self.move_instruction_to_top_left()
    
    def move_instruction_to_bottom_right(self):
        """移动操作提示窗口到右下角"""
        screen_width = self.instruction_window.winfo_screenwidth()
        screen_height = self.instruction_window.winfo_screenheight()
        window_width = 400
        window_height = 300
        
        x = screen_width - window_width
        y = screen_height - window_height
        self.instruction_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.overlay_position = 'bottom_right'
    
    def move_instruction_to_top_left(self):
        """移动操作提示窗口到左上角"""
        window_width = 400
        window_height = 300
        self.instruction_window.geometry(f"{window_width}x{window_height}+0+0")
        self.overlay_position = 'top_left'
    
    def on_capture_keypress(self, event):
        """处理捕获模式下的按键事件"""
        print(f"[系统] 捕获模式按键: {event.keysym}")
        
        if event.keysym == 'Escape':
            # 强制退出捕获模式
            print("[系统] ESC键按下，强制退出捕获模式")
            self.exit_capture_mode()
            return 'break'  # 阻止事件继续传播
        elif event.keysym == 'c' and event.state & 0x20000:  # Alt + C
            # 隐藏提示窗口
            self.toggle_instruction_window()
        elif event.keysym == 'Control_L' or event.keysym == 'Control_R':
            # Ctrl键按下，准备捕获
            self.prepare_capture()
        elif event.keysym in ['q', 'Q']:  # 添加Q键退出
            print("[系统] Q键按下，退出捕获模式")
            self.exit_capture_mode()
            return 'break'
    
    def on_capture_mouse_click(self, event):
        """处理捕获模式下的鼠标点击事件"""
        if event.state & 0x4:  # Ctrl键被按下
            # 捕获元素
            x, y = event.x_root, event.y_root
            self.capture_chrome_element(x, y)
    
    def start_mouse_tracking(self):
        """启动鼠标跟踪"""
        self.mouse_tracking = True
        self.last_mouse_pos = None
        
    def stop_mouse_tracking(self):
        """停止鼠标跟踪"""
        self.mouse_tracking = False
        if self.chrome_devtools:
            self.chrome_devtools.stop_highlight_mode()
    
    def on_global_mouse_move(self, event):
        """处理全局鼠标移动事件"""
        if hasattr(self, 'capture_mode') and self.capture_mode and self.mouse_tracking:
            x, y = event.x_root, event.y_root
            # 插件会自动处理元素高亮，这里只需要记录位置
            self.last_mouse_pos = (x, y)
    
    def on_global_mouse_click(self, event):
        """处理全局鼠标点击事件"""
        if hasattr(self, 'capture_mode') and self.capture_mode:
            if event.state & 0x4:  # Ctrl键被按下
                # 捕获元素
                x, y = event.x_root, event.y_root
                self.capture_chrome_element(x, y)
    
    def toggle_instruction_window(self):
        """切换提示窗口显示/隐藏"""
        if hasattr(self, 'instruction_window'):
            if self.instruction_window.winfo_viewable():
                self.instruction_window.withdraw()
            else:
                self.instruction_window.deiconify()
    
    def force_exit_capture_mode(self):
        """强制退出捕获模式（用于按钮点击）"""
        print("[系统] 强制退出捕获模式被调用")
        try:
            # 立即关闭指令窗口
            if hasattr(self, 'instruction_window') and self.instruction_window:
                try:
                    self.instruction_window.grab_release()
                    self.instruction_window.destroy()
                    print("[系统] 指令窗口强制关闭")
                except:
                    pass
                self.instruction_window = None
            
            # 重置所有状态
            self.capture_mode = False
            
            # 停止Chrome扩展高亮
            try:
                self.stop_chrome_extension_highlight()
            except:
                pass
                
            print("[系统] 强制退出完成")
        except Exception as e:
            print(f"[系统] 强制退出异常: {e}")
    
    def exit_capture_mode(self):
        """退出捕获模式"""
        try:
            print("[系统] 开始退出捕获模式...")
            
            # 关闭指令窗口
            if hasattr(self, 'instruction_window') and self.instruction_window:
                try:
                    if self.instruction_window.winfo_exists():
                        # 释放事件抓取
                        try:
                            self.instruction_window.grab_release()
                        except:
                            pass
                        # 销毁窗口
                        self.instruction_window.destroy()
                        print("[系统] 指令窗口已关闭")
                except Exception as e:
                    print(f"[系统] 关闭指令窗口异常: {e}")
                finally:
                    self.instruction_window = None
            
            # 停止鼠标跟踪
            self.stop_mouse_tracking()
            
            # 解绑全局事件
            try:
                self.root.unbind('<Button-1>')
                self.root.unbind('<Motion>')
                self.root.unbind('<KeyPress>')
                print("[系统] 全局事件已解绑")
            except:
                pass
            
            # 重置状态
            self.capture_mode = False
            
            # 通知Chrome扩展停止高亮
            try:
                self.stop_chrome_extension_highlight()
            except:
                pass
            
            print("[系统] 捕获模式已退出")
            # 如果是我们最小化的，在退出时恢复主窗口（轻量置前）
            try:
                if getattr(self, 'was_minimized_by_capture', False):
                    self.root.deiconify()
                    self._focus_main_window_light()
                    self.was_minimized_by_capture = False
            except Exception as e:
                print(f"[系统] 恢复主窗口失败: {e}")
            
        except Exception as e:
            print(f"[系统] 退出捕获模式异常: {e}")
            # 强制重置状态
            self.capture_mode = False
            if hasattr(self, 'instruction_window'):
                self.instruction_window = None
    
    def start_http_server(self):
        """启动HTTP服务器"""
        try:
            import threading
            import sys
            import os
            
            # 添加chrome_extension目录到Python路径
            chrome_ext_path = os.path.join(os.path.dirname(__file__), 'chrome_extension')
            if chrome_ext_path not in sys.path:
                sys.path.insert(0, chrome_ext_path)
            
            try:
                # 确保路径正确添加后再导入
                import importlib.util
                http_server_path = os.path.join(chrome_ext_path, 'http_server.py')
                if os.path.exists(http_server_path):
                    spec = importlib.util.spec_from_file_location("http_server", http_server_path)
                    http_server_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(http_server_module)
                    start_server = http_server_module.start_server
                else:
                    raise ImportError("http_server.py not found")
            except ImportError as e:
                print(f"[系统] 警告：无法导入http_server模块: {e}")
                def start_server():
                    pass
            
            # 创建关闭指令窗口的回调函数
            def close_instruction_callback():
                """关闭指令窗口的回调函数"""
                try:
                    if hasattr(self, 'instruction_window') and self.instruction_window:
                        self.root.after(0, self._close_instruction_window)
                    # 立即退出捕获模式，解绑事件，停止高亮
                    self.root.after(0, self.exit_capture_mode)
                except Exception as e:
                    print(f"关闭指令窗口失败: {e}")
            
            # 创建保存全局变量的回调函数
            def save_global_variable_callback(variable_data):
                """保存全局变量的回调函数"""
                try:
                    self.root.after(0, self._save_global_variable, variable_data)
                except Exception as e:
                    print(f"保存全局变量失败: {e}")
            
            # 创建聚焦主窗口的回调
            def focus_main_callback():
                try:
                    self.root.after(0, self._focus_main_window)
                except Exception as e:
                    print(f"聚焦主窗口失败: {e}")
            
            # 在新线程中启动HTTP服务器
            def run_server():
                start_server(
                    port=8080,
                    close_callback=close_instruction_callback,
                    save_variable_callback=save_global_variable_callback,
                    focus_main_callback=focus_main_callback
                )
            
            self.http_server_thread = threading.Thread(target=run_server, daemon=True)
            self.http_server_thread.start()
            print("HTTP服务器已在后台启动 (端口: 8080)")
            # 服务启动后稍作等待，主动发送停止高亮，确保默认关闭（异步，避免卡UI）
            try:
                self.root.after(600, lambda: self._async_stop_highlight())
                self.root.after(1500, lambda: self._async_stop_highlight())
            except Exception:
                pass
            
        except Exception as e:
            print(f"启动HTTP服务器失败: {e}")
    
    def _close_instruction_window(self):
        """在主线程中关闭指令窗口"""
        try:
            if hasattr(self, 'instruction_window') and self.instruction_window:
                if self.instruction_window.winfo_exists():
                    self.instruction_window.destroy()
                    print("指令窗口已关闭")
            # 关闭后恢复并将主窗口置前
            try:
                self.root.deiconify()
                self.root.state('normal')
                self._focus_main_window()
            except Exception:
                pass
        except Exception as e:
            print(f"关闭指令窗口异常: {e}")

    def _focus_main_window(self):
        """将主窗口置前并获取焦点"""
        try:
            print("[系统] 开始置前主窗口...")
            
            # 先恢复窗口
            try:
                self.root.deiconify()
                self.root.state('normal')
                print("[系统] 窗口已恢复显示")
            except Exception:
                pass
            
            # 强制置顶并获取焦点 - 使用更强力的方式
            self.root.attributes('-topmost', True)
            self.root.lift()
            self.root.focus_force()
            
            # Windows特定的强制置前操作
            try:
                import tkinter as tk
                # 获取窗口句柄并强制置前
                hwnd = self.root.winfo_id()
                if hwnd:
                    try:
                        import ctypes
                        from ctypes import wintypes
                        
                        # Windows API调用强制置前
                        user32 = ctypes.windll.user32
                        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002)  # HWND_TOPMOST
                        user32.SetForegroundWindow(hwnd)
                        user32.BringWindowToTop(hwnd)
                        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                        print("[系统] Windows API置前操作完成")
                    except Exception as win_e:
                        print(f"[系统] Windows API操作失败: {win_e}")
            except Exception as e:
                print(f"[系统] Windows特定操作失败: {e}")
            
            # 多次尝试确保置前成功
            self.root.after(50, lambda: self.root.focus_force())
            self.root.after(100, lambda: self.root.lift())
            
            # 延迟取消置顶，但保持足够时间确保用户看到
            self.root.after(1000, lambda: self.root.attributes('-topmost', False))
            self.root.after(1100, lambda: self.root.focus_force())
            
            print("[系统] 主窗口置前操作完成")
        except Exception as e:
            print(f"[系统] 主窗口置前失败: {e}")
            import traceback
            traceback.print_exc()

    def _focus_main_window_light(self):
        """轻量置前：减少顶置与API调用，避免卡顿。"""
        try:
            try:
                self.root.deiconify()
                self.root.state('normal')
            except Exception:
                pass
            try:
                self.root.lift()
                self.root.focus_force()
            except Exception:
                pass
        except Exception:
            pass
    
    def _save_global_variable(self, variable_data):
        """在主线程中保存全局变量"""
        try:
            print(f"[Python] _save_global_variable 被调用，数据: {variable_data}")
            name = variable_data.get('name', '')
            var_type = variable_data.get('type', '字符串')  # 默认为字符串类型
            value = variable_data.get('value', '')
            print(f"[Python] 解析后 - 名称: {name}, 类型: {var_type}, 值: {value}")
            
            # 智能类型检测：如果value是XPath列表，自动设置为TagName列表
            if isinstance(value, list) and len(value) > 0:
                # 检查是否为XPath列表（以//开头或包含XPath特征）
                is_xpath_list = all(
                    isinstance(item, str) and (
                        item.startswith('//') or 
                        item.startswith('/') or 
                        '@' in item or 
                        '[' in item and ']' in item
                    ) for item in value
                )
                
                if is_xpath_list:
                    var_type = 'TagName列表'
                    print(f"[Python] 检测到XPath列表，自动设置类型为TagName列表")
            
            # 确保类型映射正确（与variable_types保持一致）
            type_mapping = {
                'id': 'id',
                'class': 'class', 
                'TagName': 'TagName',
                'id列表': 'id列表',
                'class列表': 'class列表',
                'TagName列表': 'TagName列表',
                '字符串': '字符串',
                '整数': '整数',
                '浮点数': '浮点数',
                '布尔值': '布尔值',
                '列表': '列表',
                '字典': '字典',
                '任意类型': '任意类型'
            }
            var_type = type_mapping.get(var_type, var_type)
            
            # 验证类型是否在支持的类型列表中
            if var_type not in self.variable_types:
                var_type = '字符串'
            
            if not name:
                return
            
            # 检查变量是否已存在
            existing_var = None
            for var in self.global_variables:
                if var['name'] == name:
                    existing_var = var
                    break
            
            if existing_var:
                # 更新现有变量
                existing_var['type'] = var_type
                existing_var['default'] = value
                print(f"[Python] 更新全局变量: {name} = {value} (类型: {var_type})")
            else:
                # 添加新变量
                new_variable = {
                    'name': name,
                    'direction': '输入',  # 默认参数方向为"输入"
                    'type': var_type,
                    'default': value,
                    'description': self.get_variable_type_description(var_type)
                }
                self.global_variables.append(new_variable)
                # 添加成功
            
            # 变量总数: {len(self.global_variables)}
            
            # 异步保存到文件，不阻塞UI
            def save_async():
                try:
                    self.save_data()
                except Exception:
                    pass
            
            try:
                import threading
                threading.Thread(target=save_async, daemon=True).start()
            except Exception:
                save_async()
            
            # 异步刷新界面，不阻塞主流程
            self.root.after_idle(self.refresh_global_variables_display)
            
            # 异步确保表格更新
            if hasattr(self, 'global_vars_tree'):
                self.root.after_idle(self.refresh_global_variables_table)
            
            # 显示轻量提示（非模态，避免卡顿）
            self.show_toast("✓ 已保存全局变量", 600)
            
            # 保存后立即退出捕获模式，避免延迟
            if hasattr(self, 'capture_mode') and self.capture_mode:
                self.exit_capture_mode()
            # 轻量置前主窗口
            self.root.after(10, self._focus_main_window_light)
            
        except Exception as e:
            # 保存失败，显示错误提示
            self.show_toast(f"✗ 保存失败: {str(e)[:20]}", 1000)

    def show_toast(self, message: str, duration_ms: int = 800):
        """非模态轻量提示，不使用 grab_set，自动消失，避免阻塞事件循环。"""
        try:
            toast = tk.Toplevel(self.root)
            toast.wm_overrideredirect(True)
            toast.attributes('-topmost', True)
            # 位置：主窗口右下角偏移
            try:
                x = self.root.winfo_rootx() + self.root.winfo_width() - 220
                y = self.root.winfo_rooty() + self.root.winfo_height() - 90
            except Exception:
                x, y = 100, 100
            toast.geometry(f"200x50+{x}+{y}")
            frame = tk.Frame(toast, bg='#ffffff', bd=1, relief='solid')
            frame.pack(fill=tk.BOTH, expand=True)
            lbl = tk.Label(frame, text=message, bg='#ffffff', fg='#111827', font=('Microsoft YaHei UI', 9))
            lbl.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            toast.after(duration_ms, toast.destroy)
        except Exception:
            pass
    
    def refresh_global_variables_display(self):
        """刷新全局变量显示界面"""
        try:
            # 刷新全局变量表格
            if hasattr(self, 'global_vars_tree'):
                print(f"[Python] 刷新全局变量表格，当前变量数: {len(self.global_variables)}")
                self.refresh_global_variables_table()
            else:
                print(f"[Python] 全局变量表格未初始化")
        except Exception as e:
            print(f"[Python] 刷新全局变量显示异常: {e}")
            import traceback
            traceback.print_exc()
    
    def prepare_capture(self):
        """准备捕获元素"""
        # 这里可以添加准备捕获的逻辑，比如显示提示
        pass
    
    def capture_chrome_element(self, x, y):
        """捕获Chrome浏览器中的元素"""
        try:
            # 使用Chrome DevTools获取元素信息
            element_info = self.chrome_devtools.capture_element(x, y)
            if element_info:
                self.show_captured_element(element_info)
                self.exit_capture_mode()  # 捕获完成后退出捕获模式
            else:
                messagebox.showwarning("捕获失败", "未能捕获到有效的元素信息")
        except Exception as e:
            messagebox.showerror("错误", f"捕获元素时发生错误: {str(e)}")
    
    
    def show_captured_element(self, element_info):
        """显示捕获的元素信息"""
        # 捕获完成后隐藏指令窗口
        if hasattr(self, 'instruction_window'):
            self.instruction_window.withdraw()
        
        # 创建元素信息显示对话框
        info_window = tk.Toplevel(self.root)
        info_window.title("捕获的元素信息")
        info_window.geometry("500x400")
        info_window.transient(self.root)
        info_window.grab_set()
        
        # 居中显示
        info_window.geometry("+%d+%d" % (
            self.root.winfo_rootx() + 50,
            self.root.winfo_rooty() + 50
        ))
        
        main_frame = tk.Frame(info_window, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(main_frame, text="捕获的元素信息", 
                              font=('Microsoft YaHei UI', 14, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # 元素信息显示
        info_text = tk.Text(main_frame, height=15, width=50, 
                           font=('Microsoft YaHei UI', 10))
        info_text.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 显示元素信息
        info_content = f"""元素ID: {element_info.get('id', 'N/A')}
标签名: {element_info.get('tag', 'N/A')}
类名: {element_info.get('class', 'N/A')}
文本内容: {element_info.get('text', 'N/A')}
XPath: {element_info.get('xpath', 'N/A')}
CSS选择器: {element_info.get('css_selector', 'N/A')}"""
        
        info_text.insert(tk.END, info_content)
        info_text.config(state=tk.DISABLED)
        
        # 按钮
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        self.create_button(button_frame, "复制ID", lambda: self.copy_to_clipboard(element_info.get('id', '')), 'primary').pack(side=tk.LEFT, padx=(0, 10))
        
        self.create_button(button_frame, "复制XPath", lambda: self.copy_to_clipboard(element_info.get('xpath', '')), 'success').pack(side=tk.LEFT, padx=(0, 10))
        
        self.create_button(button_frame, "关闭", info_window.destroy, 'ghost').pack(side=tk.RIGHT)
    
    def copy_to_clipboard(self, text):
        """复制文本到剪贴板"""
        try:
            import pyperclip
            pyperclip.copy(text)
            messagebox.showinfo("成功", f"已复制到剪贴板: {text}")
        except Exception as e:
            messagebox.showerror("错误", f"复制失败: {str(e)}")
    
    def refresh_global_variables_table(self):
        """刷新全局变量表格"""
        # 清空表格
        for item in self.global_vars_tree.get_children():
            self.global_vars_tree.delete(item)
        
        # 添加变量数据
        for var in self.global_variables:
            self.global_vars_tree.insert('', 'end', values=(
                var.get('name', ''),
                var.get('direction', '输入'),  # 默认值为"输入"
                var.get('type', ''),
                var.get('default', ''),
                var.get('description', '')
            ))
    
    def on_global_var_click(self, event):
        """全局变量表格单击事件"""
        item = self.global_vars_tree.identify('item', event.x, event.y)
        col = self.global_vars_tree.identify('column', event.x, event.y)
        
        if item and col:
            col_name = self.global_vars_tree.heading(col)['text']
            print(f"点击了全局变量列: {col_name}")
            
            # 如果是下拉列，使用独立弹窗选择器
            if col_name in ['参数方向', '类型']:
                try:
                    # 结束上一次编辑
                    self.end_global_var_edit()
                    # 计算弹窗位置
                    bbox = self.global_vars_tree.bbox(item, col)
                    if not bbox:
                        return
                    x, y, width, height = bbox
                    abs_x = self.global_vars_tree.winfo_rootx() + x
                    abs_y = self.global_vars_tree.winfo_rooty() + y + height

                    # 当前值与选项（使用列标识计算索引）
                    values = self.global_vars_tree.item(item)['values']
                    try:
                        col_index = int(str(col).replace('#','')) - 1
                    except Exception:
                        col_index = 0
                    current_value = values[col_index] if 0 <= col_index < len(values) else ''
                    default_types = [
                        'id','class','TagName','id列表','class列表','TagName列表',
                        '字符串','整数','浮点数','布尔值','列表','字典','任意类型'
                    ]
                    options = ['输入', '输出'] if col_name == '参数方向' else list(getattr(self, 'variable_types', default_types))

                    row_index = self.global_vars_tree.index(item)

                    # 使用原生菜单，稳定可靠
                    menu = tk.Menu(self.root, tearoff=0)
                    key = 'direction' if col_name == '参数方向' else 'type'
                    for opt in options:
                        def make_cmd(val=opt):
                            return lambda: self._apply_global_choice(row_index, key, val)
                        # 当前值前加对勾
                        label = f"✔ {opt}" if opt == current_value else opt
                        menu.add_command(label=label, command=make_cmd(opt))

                    try:
                        menu.tk_popup(abs_x, abs_y)
                    finally:
                        try:
                            menu.grab_release()
                        except Exception:
                            pass
                except Exception as e:
                    print(f"显示全局变量选择器失败: {e}")
                return

            # 否则进入普通编辑
            self.end_global_var_edit()
            self.start_edit_global_var_cell(item, col_name)
    
    def on_global_var_double_click(self, event):
        """全局变量表格双击事件"""
        pass  # 单击已经处理了编辑
    
    
    def start_edit_global_var_cell(self, item, col_name):
        """开始编辑全局变量单元格"""
        if not item:
            return
            
        # 结束上一次编辑
        self.end_global_var_edit()
        
        # 获取单元格位置和尺寸
        bbox = self.global_vars_tree.bbox(item, col_name)
        if not bbox:
            return
            
        x, y, width, height = bbox
        
        # 获取当前值
        values = self.global_vars_tree.item(item)['values']
        col_index = list(self.global_vars_tree['columns']).index(col_name)
        current_value = values[col_index] if col_index < len(values) else ''
        
        # 记录编辑信息
        self.current_global_edit_item = item
        self.current_global_edit_col = col_name
        
        # 根据列类型创建编辑控件（类型/方向已改为独立弹窗，不在此处理）
        if col_name not in ['类型', '参数方向']:
            # 文本输入框
            self.global_var_edit_entry = tk.Entry(self.global_vars_tree, font=('Microsoft YaHei UI', 9))
            self.global_var_edit_entry.insert(0, current_value)
            self.global_var_edit_entry.place(x=x, y=y, width=width, height=height)
            self.global_var_edit_entry.focus_set()
            self.global_var_edit_entry.select_range(0, tk.END)
            self.global_var_edit_entry.bind('<Return>', self.finish_global_var_edit)
            self.global_var_edit_entry.bind('<FocusOut>', self.finish_global_var_edit)
            self.global_var_edit_entry.bind('<Tab>', self.finish_global_var_edit)
            
            # 为全局变量表格的输入框添加点击选择功能
            if col_name == '默认值':
                # 为默认值列添加点击选择全局变量的功能
                def on_global_input_click(event):
                    self.show_global_vars_dropdown_for_table(self.global_var_edit_entry, item)
                
                self.global_var_edit_entry.bind('<Button-1>', on_global_input_click)
                self.global_var_edit_entry.bind('<FocusIn>', lambda e: self.on_global_input_focus_in(item))
    
    def finish_global_var_edit(self, event=None):
        """完成全局变量编辑"""
        if not (self.current_global_edit_item and self.current_global_edit_col):
            return
            
        # 获取新值
        if self.global_var_edit_combo:
            new_value = self.global_var_edit_combo.get()
        elif self.global_var_edit_entry:
            new_value = self.global_var_edit_entry.get()
        else:
            return
            
        # 更新数据
        item_index = self.global_vars_tree.index(self.current_global_edit_item)
        if 0 <= item_index < len(self.global_variables):
            col_mapping = {
                '变量名称': 'name',
                '参数方向': 'direction',
                '类型': 'type',
                '默认值': 'default',
                '描述': 'description'
            }
            
            if self.current_global_edit_col in col_mapping:
                self.global_variables[item_index][col_mapping[self.current_global_edit_col]] = new_value
                # 立即保存到文件
                self.save_global_variables()
                # 刷新表格显示
                self.refresh_global_variables_table()
                print(f"全局变量已保存: {self.current_global_edit_col} = {new_value}")
        
        self.end_global_var_edit()
    
    def cancel_global_var_edit(self, event=None):
        """取消全局变量编辑"""
        self.end_global_var_edit()
    
    def end_global_var_edit(self):
        """结束全局变量编辑"""
        if self.global_var_edit_entry:
            self.global_var_edit_entry.destroy()
            self.global_var_edit_entry = None
        if self.global_var_edit_combo:
            self.global_var_edit_combo.destroy() 
            self.global_var_edit_combo = None
        self.current_global_edit_item = None
        self.current_global_edit_col = None

    def _apply_global_choice(self, row_index, key, new_value):
        try:
            if 0 <= row_index < len(self.global_variables):
                self.global_variables[row_index][key] = new_value
                self.save_global_variables()
                self.refresh_global_variables_table()
                print(f"全局变量已保存: {key} = {new_value}")
        except Exception as e:
            print(f"应用全局变量选择失败: {e}")

    def _show_list_popup(self, abs_x, abs_y, width, options, current_value, on_select, parent):
        """通用列表弹窗（Toplevel + Listbox）"""
        try:
            popup = tk.Toplevel(parent)
            popup.wm_overrideredirect(True)
            popup.transient(parent)
            # 尺寸与位置
            item_height = 24
            max_visible = min(8, len(options)) or 1
            height = item_height * max_visible + 4
            popup.geometry(f"{max(width, 120)}x{height}+{abs_x}+{abs_y}")

            frame = tk.Frame(popup, bg='white', bd=1, relief='solid')
            frame.pack(fill=tk.BOTH, expand=True)

            lb = tk.Listbox(frame, activestyle='dotbox', exportselection=False)
            for opt in options:
                lb.insert(tk.END, opt)
            lb.pack(fill=tk.BOTH, expand=True)

            # 预选中
            try:
                idx = options.index(current_value)
                lb.selection_set(idx)
                lb.see(idx)
            except ValueError:
                pass

            def commit_selection():
                sel = lb.curselection()
                if sel:
                    val = options[sel[0]]
                    try:
                        on_select(val)
                    except Exception:
                        pass
                popup.destroy()

            lb.bind('<Return>', lambda e: (commit_selection(), 'break'))
            lb.bind('<Double-Button-1>', lambda e: commit_selection())
            lb.bind('<Escape>', lambda e: popup.destroy())
            lb.focus_set()

            # 点击外部关闭
            def on_focus_out(e):
                try:
                    popup.destroy()
                except Exception:
                    pass
            popup.bind('<FocusOut>', on_focus_out)

            # 简易滚轮支持
            def on_mousewheel(event):
                delta = -1 if event.delta > 0 else 1
                lb.yview_scroll(delta, 'units')
            popup.bind('<MouseWheel>', on_mousewheel)

        except Exception as e:
            print(f"创建下拉弹窗失败: {e}")
    
    def save_global_variables(self):
        """保存全局变量到文件"""
        try:
            with open('global_variables.json', 'w', encoding='utf-8') as f:
                json.dump(self.global_variables, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存全局变量失败: {e}")
    
    def load_global_variables(self):
        """加载全局变量"""
        try:
            if os.path.exists('global_variables.json'):
                with open('global_variables.json', 'r', encoding='utf-8') as f:
                    self.global_variables = json.load(f)
                
                # 兼容性处理：为旧版本数据添加direction字段
                for var in self.global_variables:
                    if 'direction' not in var:
                        var['direction'] = '输入'  # 默认为"输入"
            else:
                # 默认全局变量
                self.global_variables = [
                    {'name': '用户名', 'direction': '输入', 'type': '字符串', 'default': 'admin', 'description': '当前用户名'},
                    {'name': '系统路径', 'direction': '输入', 'type': '字符串', 'default': 'C:\\Windows', 'description': '系统目录路径'},
                    {'name': '超时时间', 'direction': '输入', 'type': '整数', 'default': '30', 'description': '操作超时时间（秒）'}
                ]
                self.save_global_variables()
        except Exception as e:
            print(f"加载全局变量失败: {e}")
            self.global_variables = []
    
    def on_tree_right_click(self, event):
        """树形视图右键菜单"""
        item = self.tree.identify('item', event.x, event.y)
        if item:
            # 创建右键菜单
            menu = tk.Menu(self.root, tearoff=0)
            if item.startswith('cat_'):
                # 分类右键菜单
                menu.add_command(label="增加", command=lambda: self.add_category())
                menu.add_command(label="重命名", command=lambda: self.edit_category_name(item))
                menu.add_command(label="删除", command=lambda: self.delete_category(item))
            elif item.startswith('item_'):
                menu.add_command(label="复制", command=lambda: self.copy_from_tree(item))
                menu.add_command(label="编辑", command=lambda: self.edit_from_tree(item))
            
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()
    
    def copy_from_tree(self, item_id):
        """从树形视图复制指令"""
        instruction_id = int(item_id.replace('item_', ''))
        instruction = next((inst for inst in self.instructions if inst['id'] == instruction_id), None)
        if instruction:
            self.copy_instruction_content(instruction)
    
    def edit_from_tree(self, item_id):
        """从树形视图编辑指令"""
        instruction_id = int(item_id.replace('item_', ''))
        self.selected_item = instruction_id
        self.edit_instruction()
            
    def on_tree_mousewheel(self, event):
        """左侧分类树的鼠标滚轮事件"""
        self.tree.yview_scroll(int(-1*(event.delta/120)), "units")
            
    def on_mousewheel(self, event):
        """鼠标滚轮事件"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
    def add_instruction(self):
        """添加指令"""
        # 获取当前选中的分类
        current_category = 'default'  # 默认分类
        selection = self.tree.selection()
        if selection:
            item_id = selection[0]
            if item_id.startswith('cat_'):
                # 如果选中的是分类节点
                current_category = item_id.replace('cat_', '')
            elif item_id.startswith('item_'):
                # 如果选中的是指令节点，获取其父分类
                instruction_id = int(item_id.replace('item_', ''))
                instruction = next((inst for inst in self.instructions if inst['id'] == instruction_id), None)
                if instruction:
                    current_category = instruction.get('category', 'default')
        
        dialog = InstructionDialog(self.root, "添加指令", None, current_category, self)
        result = dialog.result
        
        if result and result.get('action') == 'save':
            new_instruction = {
                'id': max([inst['id'] for inst in self.instructions], default=0) + 1,
                'title': result['title'],
                'content': result['content'],
                'category': result['category'],
                'variables': result.get('variables', []),  # 保存变量数据
                'created_at': datetime.now().isoformat()
            }
            self.instructions.append(new_instruction)
            self.save_data()
            self.populate_tree()
            # 重新刷新当前选中的列表
            selection = self.tree.selection()
            if selection:
                self.refresh_instruction_list(selection[0])
            
    def edit_instruction(self):
        """编辑指令"""
        if self.selected_item is None:
            messagebox.showwarning("警告", "请先选择要编辑的指令")
            return
            
        instruction = next((inst for inst in self.instructions if inst['id'] == self.selected_item), None)
        if not instruction:
            messagebox.showwarning("警告", "未找到选中的指令")
            return
            
        dialog = InstructionDialog(self.root, "编辑指令", instruction, None, self)
        result = dialog.result
        
        if result:
            if result.get('action') == 'delete':
                # 删除指令
                self.instructions = [inst for inst in self.instructions if inst['id'] != result['id']]
                self.selected_item = None
            elif result.get('action') == 'save':
                # 保存修改
                instruction.update({
                    'title': result['title'],
                    'content': result['content'],
                    'category': result['category'],
                    'variables': result.get('variables', []),  # 保存变量数据
                    'updated_at': datetime.now().isoformat()
                })
            
            self.save_data()
            self.populate_tree()
            # 重新刷新当前选中的列表
            selection = self.tree.selection()
            if selection:
                self.refresh_instruction_list(selection[0])
            
    def delete_instruction(self):
        """删除指令"""
        if not self.selected_item:
            messagebox.showwarning("警告", "请先选择要删除的指令")
            return
            
        # 查找选中的指令
        instruction = None
        for inst in self.instructions:
            if inst['id'] == self.selected_item:
                instruction = inst
                break
                
        if not instruction:
            messagebox.showerror("错误", "未找到选中的指令")
            return
            
        if messagebox.askyesno("确认删除", f'确定要删除指令 "{instruction["title"]}" 吗？\n此操作不可撤销！'):
            # 删除指令
            self.instructions = [inst for inst in self.instructions if inst['id'] != self.selected_item]
            self.selected_item = None
            self.save_data()
            self.populate_tree()
            self.refresh_instruction_list()
            messagebox.showinfo("成功", "指令已删除")
            
    def adjust_minimal_layout(self):
        """调整最小化布局，完全去除空白区域"""
        if self.list_hidden and self.right_panel_hidden:
            # 极简模式：进入最小化模式
            self.enter_minimal_mode()
        else:
            # 正常模式：退出最小化模式
            self.exit_minimal_mode()
    
    def create_minimal_container(self):
        """创建专用的极简容器"""
        if hasattr(self, 'minimal_container'):
            return
            
        # 创建一个新的紧凑容器
        self.minimal_container = tk.Frame(self.root, bg=self.colors['bg'])
        
        # 将搜索框和控制按钮放入紧凑容器
        # 重新创建紧凑版本的搜索框
        minimal_search = tk.Frame(self.minimal_container, bg='white', relief='solid', bd=1, height=25)
        minimal_search.pack(fill=tk.X, padx=2, pady=1)
        minimal_search.pack_propagate(False)
        
        # 紧凑搜索输入框
        search_icon = tk.Label(minimal_search, text="🔍", bg='white', 
                              fg=self.colors['secondary_text'], font=('Microsoft YaHei UI', 7))
        search_icon.pack(side=tk.LEFT, padx=(3, 1))
        
        minimal_entry = tk.Entry(minimal_search, textvariable=self.search_var,
                               bg='white', relief='flat', bd=0,
                               font=('Microsoft YaHei UI', 7), fg=self.colors['text'])
        minimal_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3), pady=2)
        
        # 紧凑控制按钮
        minimal_controls = tk.Frame(self.minimal_container, bg=self.colors['bg'], height=20)
        minimal_controls.pack(fill=tk.X, padx=2, pady=1)
        minimal_controls.pack_propagate(False)
        
        # 按钮容器
        btn_frame = tk.Frame(minimal_controls, bg=self.colors['bg'])
        btn_frame.pack(side=tk.RIGHT)
        
        # 紧凑按钮
        buttons = [
            ("置顶", self.toggle_window_topmost),
            ("显示指令", self.toggle_content_panel),
            ("显示列表", self.toggle_list_panel)
        ]
        
        for text, command in buttons:
            btn = self.create_button(btn_frame, text, command, 'ghost', 'sm')
            btn.pack(side=tk.LEFT, padx=1)
    
    def toggle_window_topmost(self):
        """切换窗口置顶"""
        current_state = self.root.attributes('-topmost')
        self.root.attributes('-topmost', not current_state)
    
    def export_instructions(self):
        """导出指令集到Excel"""
        try:
            # 选择保存文件
            file_path = filedialog.asksaveasfilename(
                title="导出指令集",
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
            )
            
            if not file_path:
                return
            
            # 准备数据
            export_data = []
            for instruction in self.instructions:
                # 获取分类显示名称
                category_display = self.category_names.get(instruction.get('category', 'default'), instruction.get('category', 'default'))
                
                # 处理变量信息
                variables = instruction.get('variables', [])
                var_info = []
                for var in variables:
                    var_info.append(f"{var.get('name', '')}({var.get('direction', '')}-{var.get('type', '')})")
                variables_str = "; ".join(var_info) if var_info else ""
                
                export_data.append({
                    'ID': instruction.get('id', ''),
                    '标题': instruction.get('title', ''),
                    '内容': instruction.get('content', ''),
                    '分类': category_display,
                    '变量': variables_str,
                    '创建时间': instruction.get('created_at', ''),
                    '更新时间': instruction.get('updated_at', '')
                })
            
            # 创建DataFrame并导出
            df = pd.DataFrame(export_data)
            df.to_excel(file_path, index=False, engine='openpyxl')
            
            messagebox.showinfo("成功", f"指令集已导出到: {file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")
    
    def import_instructions(self):
        """从Excel导入指令集"""
        try:
            # 选择文件
            file_path = filedialog.askopenfilename(
                title="导入指令集",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
            )
            
            if not file_path:
                return
            
            # 创建导入选项对话框
            dialog = ImportOptionsDialog(self.root, "导入选项")
            if not dialog.result:
                return
            
            import_mode = dialog.result
            
            # 读取Excel文件
            df = pd.read_excel(file_path, engine='openpyxl')
            
            # 验证必要的列
            required_columns = ['标题', '内容']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                messagebox.showerror("错误", f"Excel文件缺少必要的列: {', '.join(missing_columns)}")
                return
            
            # 转换数据
            new_instructions = []
            created_categories = []  # 记录新创建的分类
            
            for index, row in df.iterrows():
                # 获取分类键名
                category_display = row.get('分类', '其他')
                category_key = None
                
                # 查找现有分类
                for key, value in self.category_names.items():
                    if value == category_display:
                        category_key = key
                        break
                
                # 如果找不到对应分类，自动创建新分类
                if not category_key:
                    # 生成新的分类键名
                    category_key = category_display.lower().replace(' ', '_').replace('-', '_')
                    # 移除特殊字符，只保留字母、数字、下划线
                    category_key = ''.join(c for c in category_key if c.isalnum() or c == '_')
                    
                    # 添加到分类名称映射
                    self.category_names[category_key] = category_display
                    created_categories.append(category_display)
                
                # 解析变量信息
                variables = []
                var_str = row.get('变量', '')
                if var_str and pd.notna(var_str):
                    var_parts = var_str.split(';')
                    for var_part in var_parts:
                        var_part = var_part.strip()
                        if '(' in var_part and ')' in var_part:
                            name = var_part.split('(')[0].strip()
                            direction_type = var_part.split('(')[1].split(')')[0].strip()
                            if '-' in direction_type:
                                direction, var_type = direction_type.split('-', 1)
                                variables.append({
                                    'name': name,
                                    'direction': direction,
                                    'type': var_type,
                                    'default': '',
                                    'description': ''
                                })
                
                instruction = {
                    'id': row.get('ID', len(self.instructions) + index + 1),
                    'title': row.get('标题', ''),
                    'content': row.get('内容', ''),
                    'category': category_key,
                    'variables': variables,
                    'created_at': row.get('创建时间', datetime.now().isoformat()),
                    'updated_at': row.get('更新时间', '')
                }
                new_instructions.append(instruction)
            
            # 根据导入模式处理数据
            if import_mode == "覆盖":
                # 覆盖模式：替换所有指令
                self.instructions = new_instructions
            else:
                # 添加模式：追加到现有指令
                # 获取现有最大ID
                max_id = max([inst.get('id', 0) for inst in self.instructions], default=0)
                
                # 更新新指令的ID，避免冲突
                for instruction in new_instructions:
                    instruction['id'] = max_id + 1
                    max_id += 1
                
                # 追加到现有指令
                self.instructions.extend(new_instructions)
            
            # 保存数据并刷新界面
            self.save_data()
            self.populate_tree()
            self.update_category_combos()
            
            # 显示成功信息
            success_msg = f"已导入 {len(new_instructions)} 个指令"
            if created_categories:
                success_msg += f"\n\n新创建的分类: {', '.join(created_categories)}"
            messagebox.showinfo("成功", success_msg)
            
        except Exception as e:
            messagebox.showerror("错误", f"导入失败: {str(e)}")
    
    def enter_minimal_mode(self):
        """进入极简模式，完全去除空白区域"""
        # 隐藏主内容区域
        self.main_content_frame.pack_forget()
        
        # 调整窗口大小为最小化
        if getattr(self, 'is_search_mode', False):
            # 搜索模式下使用更大的窗口高度以适应更高的搜索框
            self.root.geometry("380x95")
        else:
            self.root.geometry("380x75")
        
        # 调整搜索框为最紧凑布局 - 最小边距
        self.search_frame.pack_configure(pady=(1, 0), padx=2)
        # 在搜索模式下使用更大的高度，其他情况下使用紧凑高度
        if getattr(self, 'is_search_mode', False):
            self.search_frame.configure(height=self.tokens['search_height'])  # 使用配置的高度
        else:
            self.search_frame.configure(height=25)  # 减小高度
        
        # 调整搜索框内部边距
        for child in self.search_frame.winfo_children():
            if isinstance(child, tk.Frame) and child.cget('bg') == 'white':
                for subchild in child.winfo_children():
                    if isinstance(subchild, tk.Entry):
                        subchild.pack_configure(pady=2)  # 减小内边距
        
        # 调整控制按钮为最小边距
        self.control_panel.pack_configure(padx=2, pady=1)
        
        # 设置组件字体更小
        self.set_minimal_fonts()
        
        # 强制窗口大小限制
        self.root.minsize(380, 75)
        # 限制高度：最大宽度使用屏幕宽，最大高度限制为75
        try:
            sw = self.root.winfo_screenwidth()
        except Exception:
            sw = 1920
        self.root.maxsize(sw, 75)  # 限制高度
    
    def set_minimal_fonts(self):
        """设置极简模式的小字体"""
        # 统一小字体
        try:
            # 在搜索模式下保持搜索字体，其他情况下使用小字体
            if getattr(self, 'is_search_mode', False):
                self.search_entry.configure(font=self.fonts['search'])
            else:
                self.search_entry.configure(font=('Microsoft YaHei UI', 8))
        except:
            pass
        
        # 控制按钮统一小字体与内边距
        buttons = [
            getattr(self, 'top_btn', None),
            getattr(self, 'search_mode_btn', None),
            getattr(self, 'hide_content_btn', None),
            getattr(self, 'hide_list_btn', None),
            getattr(self, 'import_btn', None),
            getattr(self, 'export_btn', None),
        ]
        for btn in buttons:
            try:
                if btn:
                    btn.configure(font=('Microsoft YaHei UI', 8), padx=2, pady=1)
                    btn.pack_configure(padx=(0, 1))
            except Exception:
                pass
    
    def restore_normal_fonts(self):
        """恢复正常字体大小"""
        # 搜索框字体回归搜索字体
        try:
            self.search_entry.configure(font=self.fonts['search'])
        except Exception:
            pass
        
        # 控制按钮字体与内边距回归设置值
        size_key = self.ui_settings.get('button_size', 'md')
        if size_key == 'sm':
            pad_x, pad_y = 10, 4
        elif size_key == 'lg':
            pad_x, pad_y = 18, 8
        else:
            pad_x, pad_y = 14, 6
        buttons = [
            getattr(self, 'top_btn', None),
            getattr(self, 'search_mode_btn', None),
            getattr(self, 'hide_content_btn', None),
            getattr(self, 'hide_list_btn', None),
            getattr(self, 'import_btn', None),
            getattr(self, 'export_btn', None),
        ]
        for btn in buttons:
            try:
                if btn:
                    btn.configure(font=self.fonts[size_key], padx=pad_x, pady=pad_y)
                    btn.pack_configure(padx=(0, 8))
            except Exception:
                pass
    
    def exit_minimal_mode(self):
        """退出极简模式，恢复正常布局"""
        # 先取消所有尺寸限制
        # 取消最大尺寸限制：恢复为屏幕可用最大值
        try:
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.maxsize(sw, sh)
        except Exception:
            self.root.maxsize()  # 兼容旧版本
        self.root.minsize(600, 400)  # 恢复最小尺寸限制
        
        # 强制恢复到默认启动尺寸
        self.root.geometry("1000x800")
        
        # 恢复搜索框和控制按钮的正常边距
        self.search_frame.pack_configure(pady=(10, 5), padx=10)
        # 恢复搜索栏高度
        try:
            self.search_frame.configure(height=54)
        except Exception:
            pass
        self.control_panel.pack_configure(padx=5, pady=5)
        
        # 恢复搜索框内部边距
        try:
            for child in self.search_frame.winfo_children():
                if isinstance(child, tk.Frame):
                    for subchild in child.winfo_children():
                        if isinstance(subchild, tk.Entry):
                            subchild.pack_configure(pady=6)  # 恢复正常内边距
        except Exception:
            pass
        
        # 恢复主内容区域
        self.main_content_frame.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        
        # 恢复正常字体
        self.restore_normal_fonts()
    
    def toggle_content_panel(self):
        """隐藏/显示右侧指令内容，但控制按钮始终显示"""
        self.right_panel_hidden = not self.right_panel_hidden
        if self.right_panel_hidden:
            # 隐藏右侧面板
            self.paned.forget(self.content_frame)
            self.hide_content_btn.config(text="显示指令")
            # 如果列表也被隐藏，则完全隐藏整个主内容区域
            if self.list_hidden:
                self.main_content_frame.pack_forget()
            self.adjust_minimal_layout()
        else:
            # 恢复右侧面板
            if self.list_hidden:
                # 如果列表被隐藏，先恢复主内容区域
                self.main_content_frame.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
            self.paned.add(self.content_frame)
            self.hide_content_btn.config(text="隐藏指令")
            # 只有在有两个面板时才设置分割位置
            if not self.list_hidden:
                self.root.after(10, lambda: self.paned.sash_place(0, 250, 0))
            self.adjust_minimal_layout()
    
    def toggle_list_panel(self):
        """隐藏/显示列表，但控制按钮始终显示"""
        self.list_hidden = not self.list_hidden
        if self.list_hidden:
            # 隐藏所有面板，完全隐藏主内容区域来去除空白
            self.paned.forget(self.tree_frame)
            self.paned.forget(self.content_frame)
            self.main_content_frame.pack_forget()  # 完全隐藏整个主内容区域
            self.hide_list_btn.config(text="显示列表")
            self.adjust_minimal_layout()

    # ==== 新增：三种模式切换 ====
    def enter_full_mode(self):
        """完整模式：显示搜索框、列表和指令内容"""
        # 使用新的恢复方法
        self.restore_from_search_mode()

    def enter_list_mode(self):
        """列表模式：只显示搜索框和列表，不显示右侧指令内容"""
        # 使用新的恢复方法，然后隐藏右侧面板
        self.restore_from_search_mode()
        # 隐藏右侧面板
        self.right_panel_hidden = True
        try:
            self.paned.forget(self.content_frame)
        except Exception:
            pass
        self.hide_content_btn.config(text="完整模式")

    def toggle_search_mode_layout(self):
        """搜索模式：仅显示搜索条，隐藏主内容与导入/导出按钮；再次点击恢复完整模式"""
        # 判断是否已在搜索模式（通过主内容是否隐藏）
        in_search_mode = not self.main_content_frame.winfo_ismapped()
        if not in_search_mode:
            # 进入搜索模式
            try:
                self.main_content_frame.pack_forget()
            except Exception:
                pass
            # 隐藏导入导出
            try:
                self.import_btn.pack_forget()
                self.export_btn.pack_forget()
            except Exception:
                pass
            # 紧凑化顶部
            self.enter_minimal_mode()
        else:
            # 退出搜索模式，直接恢复完整模式
            self.restore_from_search_mode()
    
    def restore_from_search_mode(self):
        """从搜索模式恢复到完整模式 - 全新简单方法"""
        # 1. 强制重置窗口尺寸和限制
        try:
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.maxsize(sw, sh)
        except Exception:
            self.root.maxsize()
        self.root.minsize(800, 600)  # 与启动时一致
        self.root.geometry("1000x800")  # 强制设置窗口尺寸
        
        # 2. 恢复搜索框样式
        try:
            self.search_frame.pack_configure(pady=(10, 5), padx=10)
            self.search_frame.configure(height=54)
        except Exception:
            pass
        
        # 3. 恢复控制按钮样式
        try:
            self.control_panel.pack_configure(padx=5, pady=5)
        except Exception:
            pass
        
        # 4. 恢复搜索框内部边距
        try:
            for child in self.search_frame.winfo_children():
                if isinstance(child, tk.Frame):
                    for subchild in child.winfo_children():
                        if isinstance(subchild, tk.Entry):
                            subchild.pack_configure(pady=6)
        except Exception:
            pass
        
        # 5. 恢复主内容区域
        try:
            self.main_content_frame.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        except Exception:
            pass
        
        # 6. 恢复面板
        self.list_hidden = False
        self.right_panel_hidden = False
        try:
            # 检查面板是否已经在paned中，避免重复添加
            paned_children = self.paned.panes()
            if self.tree_frame not in paned_children:
                self.paned.add(self.tree_frame)
            if self.content_frame not in paned_children:
                self.paned.add(self.content_frame)
        except Exception:
            pass
        
        # 7. 恢复分割条位置
        self.root.after(100, lambda: self.paned.sash_place(0, 250, 0))
        
        # 8. 强制刷新界面
        self.root.update_idletasks()
        
        # 9. 显示导入导出按钮
        try:
            if not getattr(self, 'is_search_mode', False):
                self.import_btn.pack(side=tk.LEFT, padx=(0, 8))
                self.export_btn.pack(side=tk.LEFT, padx=(0, 8))
        except Exception:
            pass
        
        # 10. 更新按钮文字
        self.hide_list_btn.config(text="列表模式")
        self.hide_content_btn.config(text="完整模式")
        
        # 11. 恢复字体
        self.restore_normal_fonts()
        # 12. 根据当前模式更新导入/导出可见性
        self.update_import_export_visibility()

    def update_import_export_visibility(self):
        """根据 is_search_mode 显示/隐藏导入导出按钮（双保险）"""
        try:
            import tkinter as tk
        except Exception:
            pass
        for btn in [getattr(self, 'import_btn', None), getattr(self, 'export_btn', None)]:
            if not btn:
                continue
            try:
                if getattr(self, 'is_search_mode', False):
                    # 搜索模式：彻底隐藏并禁用
                    try:
                        if str(btn.winfo_manager()) == 'pack':
                            btn.pack_forget()
                    except Exception:
                        pass
                    try:
                        btn.configure(state='disabled')
                    except Exception:
                        pass
                else:
                    # 正常模式：确保显示
                    try:
                        btn.configure(state='normal')
                    except Exception:
                        pass
                    try:
                        if str(btn.winfo_manager()) != 'pack':
                            btn.pack(side=tk.LEFT, padx=(0, 8))
                    except Exception:
                        pass
            except Exception:
                pass

    def apply_mode(self, mode: str):
        """一键切换模式：full/list/search"""
        if mode == 'search':
            self.is_search_mode = True
            try:
                self.main_content_frame.pack_forget()
            except Exception:
                pass
            try:
                self.import_btn.pack_forget()
                self.export_btn.pack_forget()
            except Exception:
                pass
            self.enter_minimal_mode()
            # 强制同步导入导出可见性
            try:
                self.update_import_export_visibility()
            except Exception:
                pass
            return
        if mode == 'full':
            self.is_search_mode = False
            self.restore_from_search_mode()
            try:
                self.update_import_export_visibility()
            except Exception:
                pass
            return
        if mode == 'list':
            self.is_search_mode = False
            self.restore_from_search_mode()
            # 隐藏右侧面板
            self.right_panel_hidden = True
            try:
                self.paned.forget(self.content_frame)
            except Exception:
                pass
            self.hide_content_btn.config(text="完整模式")
            try:
                self.update_import_export_visibility()
            except Exception:
                pass
            return
    
    def on_number_key(self, event, index):
        """数字键选择搜索结果"""
        if self.search_popup and self.search_results and index < len(self.search_results):
            selected_instruction = self.search_results[index]
            self.copy_search_result(selected_instruction)
            self.clear_search_after_single_click()
            return 'break'
        return None
    
    def on_search_keypress(self, event):
        """搜索框按键事件"""
        # 如果是数字键且有搜索结果，不要处理搜索
        if event.char.isdigit() and self.search_popup and self.search_results:
            return
        # 延迟处理搜索，让字符先输入
        self.root.after(10, self.update_search_popup)
    
    def on_search_up(self, event):
        """搜索框上键"""
        if self.search_popup and self.search_results:
            self.search_selected_index = max(0, self.search_selected_index - 1)
            self.update_search_selection()
        return 'break'
    
    def on_search_down(self, event):
        """搜索框下键"""
        if self.search_popup and self.search_results:
            self.search_selected_index = min(len(self.search_results) - 1, self.search_selected_index + 1)
            self.update_search_selection()
        return 'break'
    
    def on_search_enter(self, event):
        """搜索框回车键"""
        if self.search_popup and self.search_results and self.search_selected_index >= 0:
            selected_instruction = self.search_results[self.search_selected_index]
            self.copy_search_result(selected_instruction)
            # 回车键后清空搜索列表和关键词
            self.clear_search_after_single_click()
        return 'break'
    
    def update_search_popup(self):
        """更新搜索弹出框 - 优化版本，避免重复搜索"""
        # 直接调用防抖搜索，避免重复逻辑
        self._perform_search()
    
    def show_search_popup(self):
        """显示搜索弹出框 - 支持滚动的列表"""
        print(f"[调试] 开始显示搜索弹出框，结果数量: {len(self.search_results)}")
        if self.search_popup:
            print("[调试] 销毁现有弹出框")
            self.search_popup.destroy()
        
        # 确保搜索框完全渲染后再计算位置
        self.root.update_idletasks()
        
        # 计算弹出框位置
        try:
            # 强制更新搜索框位置
            self.search_entry.update_idletasks()
            
            x = self.search_entry.winfo_rootx()
            y = self.search_entry.winfo_rooty() + self.search_entry.winfo_height()
            width = max(self.search_entry.winfo_width(), 400)  # 最小宽度400
            print(f"[调试] 搜索框位置: x={x}, y={y}, width={width}")
            
            # 确保位置有效
            if x <= 0 or y <= 0:
                print("[调试] 搜索框位置无效，使用默认位置")
                x = 100
                y = 100
                
            # 在搜索模式下，确保弹出框在屏幕可见范围内
            if getattr(self, 'is_search_mode', False):
                screen_width = self.root.winfo_screenwidth()
                screen_height = self.root.winfo_screenheight()
                
                # 如果弹出框会超出屏幕右边界，调整x位置
                if x + width > screen_width:
                    x = screen_width - width - 10
                if x < 0:
                    x = 10
                    
                # 如果弹出框会超出屏幕下边界，调整y位置
                popup_height = 5 * 40 + 25 + 15  # 计算弹出框高度
                if y + popup_height > screen_height:
                    y = y - popup_height - 10  # 显示在搜索框上方
                if y < 0:
                    y = 10
                    
                print(f"[调试] 调整后位置: x={x}, y={y}")
        except Exception as e:
            print(f"[调试] 计算搜索框位置失败: {e}")
            # 使用默认位置
            x = 100
            y = 100
            width = 400
        
        # 创建弹出框
        print("[调试] 创建搜索弹出框...")
        try:
            self.search_popup = tk.Toplevel(self.root)
            self.search_popup.wm_overrideredirect(True)
            self.search_popup.transient(self.root)
            
            # 设置弹出框尺寸 - 恢复为1行显示
            item_height = 40  # 恢复每项高度
            max_visible = 5   # 恢复可见项数
            tip_height = 25
            height = max_visible * item_height + tip_height + 15
            geometry_str = f"{width}x{height}+{x}+{y}"
            print(f"[调试] 设置弹出框几何: {geometry_str}")
            self.search_popup.geometry(geometry_str)
            self.search_popup.configure(bg='#f8f9fa', relief='solid', bd=1)
            
            # 设置弹出框显示属性
            self.search_popup.lift()
            self.search_popup.attributes('-topmost', True)
            print("[调试] 搜索弹出框创建完成")
            
        except Exception as e:
            print(f"[调试] 创建搜索弹出框失败: {e}")
            import traceback
            traceback.print_exc()
            return
        
        # 创建主框架
        main_frame = tk.Frame(self.search_popup, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # 添加提示信息
        tip_frame = tk.Frame(main_frame, bg='#e8f4fd', height=25)
        tip_frame.pack(fill=tk.X, pady=(0, 2))
        tip_frame.pack_propagate(False)
        
        tip_label = tk.Label(tip_frame, 
                           text="💡 单击复制 | 双击查看 | 滚轮浏览", 
                           bg='#e8f4fd', fg='#2980b9',
                           font=('Microsoft YaHei UI', 8))
        tip_label.pack(expand=True)
        
        # 创建可滚动的Listbox - 美化样式，字体放大1.2倍
        self.search_listbox = tk.Listbox(main_frame, 
                                       bg='white', 
                                       fg='#2c3e50',
                                       font=('Microsoft YaHei UI', 12),  # 10 * 1.2 = 12
                                       selectbackground='#3498db',
                                       selectforeground='white',
                                       relief='flat',
                                       bd=0,
                                       activestyle='none',
                                       highlightthickness=0,
                                       borderwidth=0)
        self.search_listbox.pack(fill=tk.BOTH, expand=True)
        
        # 添加美化滚动条
        scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=self.search_listbox.yview)
        scrollbar.configure(bg='#ecf0f1', troughcolor='#ecf0f1', 
                           activebackground='#bdc3c7', width=12)
        self.search_listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        # 添加结果项到Listbox - 恢复为1行显示
        print(f"[调试] 添加 {len(self.search_results)} 个搜索结果到弹出框")
        for i, instruction in enumerate(self.search_results):
            # 格式化标题文本
            title_text = instruction['title'][:40] + '...' if len(instruction['title']) > 40 else instruction['title']
            
            # 获取分类名称和图标
            if not hasattr(self, 'category_names'):
                self.category_names = {
                    'ai': '🤖 AI', 'web': '🌐 网页自动化', 'automation': '⚙️ 自动化',
                    'analysis': '📊 分析处理', 'media': '🎬 媒体处理', 'default': '📝 其他'
                }
            category_name = self.category_names.get(instruction.get('category', 'default'), '📝 其他')
            
            # 美化显示文本：序号. 标题 [分类图标]
            display_text = f"  {i+1}. {title_text}  {category_name}"
            
            # 插入单行文本
            self.search_listbox.insert(tk.END, display_text)
            print(f"[调试] 添加结果项 {i+1}: {display_text}")
        
        # 绑定事件
        self.search_listbox.bind('<Button-1>', self.on_search_listbox_click)
        self.search_listbox.bind('<Double-Button-1>', self.on_search_listbox_double_click)
        self.search_listbox.bind('<MouseWheel>', self.on_search_listbox_mousewheel)
        self.search_listbox.bind('<Return>', self.on_search_listbox_enter)
        self.search_listbox.bind('<Up>', self.on_search_listbox_up)
        self.search_listbox.bind('<Down>', self.on_search_listbox_down)
        
        # 设置初始选中项 - 恢复为1行显示
        self.search_selected_index = 0
        self._search_click_timer = None  # 初始化定时器变量
        if self.search_results:
            # 选择第一个指令（索引0）
            self.search_listbox.selection_set(0)
            self.search_listbox.see(0)
            print("[调试] 搜索弹出框创建完成，已设置初始选中项")
        else:
            print("[调试] 搜索弹出框创建完成，但没有搜索结果")
        
        # 强制显示弹出框
        try:
            self.search_popup.deiconify()
            self.search_popup.lift()
            self.search_popup.focus_force()
            print("[调试] 强制显示搜索弹出框")
        except Exception as e:
            print(f"[调试] 强制显示搜索弹出框失败: {e}")
    
    def on_search_listbox_click(self, event):
        """搜索列表单击事件 - 延迟处理以区分双击"""
        # 若存在双击定时器，先取消
        if hasattr(self, '_search_click_timer') and self._search_click_timer:
            try:
                self.root.after_cancel(self._search_click_timer)
            except Exception:
                pass
            finally:
                self._search_click_timer = None

        # 延迟执行单击处理，以便双击能够取消单击操作
        self._search_click_timer = self.root.after(200, self._handle_single_click_delayed)

    def on_search_listbox_double_click(self, event):
        """搜索列表双击事件 - 打开代码浏览框"""
        print("双击事件触发")
        
        # 取消单击定时器，防止单击操作执行
        if hasattr(self, '_search_click_timer') and self._search_click_timer:
            try:
                self.root.after_cancel(self._search_click_timer)
                print("已取消单击定时器")
            except Exception:
                pass
            finally:
                self._search_click_timer = None
        
        # 双击直接处理 - 恢复为1行显示
        selection = self.search_listbox.curselection()
        if selection and selection[0] < len(self.search_results):
            # 先保存指令数据，避免清空后丢失
            instruction = self.search_results[selection[0]].copy()  # 创建副本
            print(f"双击选择指令: {instruction.get('title', 'Unknown')}")
            
            # 先清空搜索状态
            self.clear_search_after_double_click()
            
            # 立即打开对话框，不使用延迟
            try:
                self.view_search_result(instruction)
            except Exception as e:
                print(f"双击打开对话框失败: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("双击时没有有效的选择项")
    
    def _handle_single_click_delayed(self):
        """延迟处理单击事件 - 200ms延迟执行复制操作"""
        print("单击事件延迟处理触发（200ms延迟）")
        
        # 重置定时器变量
        self._search_click_timer = None
        
        selection = self.search_listbox.curselection()
        if not selection:
            print("单击时没有选择项")
            return
        
        # 恢复为1行显示，直接使用选择索引
        index = selection[0]
        if index >= len(self.search_results):
            print(f"单击时索引超出范围: {index} >= {len(self.search_results)}")
            return

        self.search_selected_index = index
        instruction = self.search_results[index]
        print(f"单击选择指令: {instruction.get('title', 'Unknown')}")
        
        # 记录复制前的状态
        print(f"[调试] 复制前搜索框内容: '{self.search_entry.get()}'")
        print(f"[调试] 复制前搜索结果数量: {len(self.search_results)}")
        print(f"[调试] 复制前搜索弹出框存在: {self.search_popup is not None}")
        
        # 立即快速清空搜索状态，不等待复制
        self.fast_clear_search_for_click()
        print("[调试] 快速清空搜索状态完成")
        
        # 然后执行复制操作（异步）
        self.copy_search_result(instruction)
        print("[调试] 复制操作已启动")
        
        # 记录复制后的状态
        print(f"[调试] 复制后搜索框内容: '{self.search_entry.get()}'")
        print(f"[调试] 复制后搜索结果数量: {len(self.search_results)}")
        print(f"[调试] 复制后搜索弹出框存在: {self.search_popup is not None}")
    
    def _handle_single_click_immediate(self):
        """立即处理单击事件 - 完全按照双击方法"""
        selection = self.search_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        if index >= len(self.search_results):
            return

        self.search_selected_index = index
        instruction = self.search_results[index]
        
        # 完全按照双击的方法：先清空搜索状态，再执行操作
        self.clear_search_after_double_click()  # 使用与双击完全相同的方法
        # 延迟复制操作，确保清空完成
        self.root.after(10, lambda: self.copy_search_result(instruction))

    def _handle_single_click(self):
        """处理单击事件 - 完全按照双击方法（保留用于兼容性）"""
        # 重置定时器变量
        self._search_click_timer = None
        
        selection = self.search_listbox.curselection()
        if selection and selection[0] < len(self.search_results):
            self.search_selected_index = selection[0]
            instruction = self.search_results[selection[0]]
            
            # 完全按照双击的方法：先清空搜索状态，再执行操作
            self.clear_search_after_double_click()  # 使用与双击完全相同的方法
            # 延迟复制操作，确保清空完成
            self.root.after(10, lambda: self.copy_search_result(instruction))
    
    def clear_search_after_double_click(self):
        """双击后清空搜索状态并保持焦点在输入框"""
        try:
            self.reset_search_state(focus_entry=True, restore_placeholder=False)
        except Exception as e:
            print(f"清空搜索框失败: {e}")
    
    def fast_clear_search_for_click(self):
        """快速清空搜索状态 - 专门用于单击复制后"""
        try:
            print("[调试] 开始快速清空搜索状态")
            
            # 1. 先暂停trace事件，防止触发搜索
            if hasattr(self, '_search_trace_id') and self._search_trace_id:
                self.search_var.trace_vdelete('w', self._search_trace_id)
                print("[调试] 已暂停trace事件")
            
            # 2. 快速隐藏弹出框
            if self.search_popup:
                self.search_popup.destroy()
                self.search_popup = None
                print("[调试] 已销毁弹出框")
            
            # 3. 清空搜索状态
            self.search_results = []
            self.search_selected_index = -1
            print("[调试] 已清空搜索状态")
            
            # 4. 清空输入框（不会触发trace）
            if hasattr(self, 'search_entry'):
                self.search_entry.delete(0, tk.END)
                self.search_entry.configure(fg=self.colors['text'])
                self.search_var.set("")  # 现在不会触发trace
                print("[调试] 已清空输入框")
            
            # 5. 重新绑定trace事件
            self._search_trace_id = self.search_var.trace('w', self.on_search_change)
            print("[调试] 已重新绑定trace事件")
            
            # 6. 强制设置焦点
            self.root.after(1, self._force_search_focus)
            print("[调试] 已安排焦点设置")
            
            print("[调试] 快速清空搜索状态完成")
        except Exception as e:
            print(f"快速清空搜索框失败: {e}")
            # 确保trace事件被重新绑定
            try:
                self._search_trace_id = self.search_var.trace('w', self.on_search_change)
            except Exception:
                pass
    
    def _force_search_focus(self):
        """强制设置搜索框焦点"""
        try:
            print("[调试] 开始强制设置搜索框焦点")
            if hasattr(self, 'search_entry') and self.search_entry.winfo_exists():
                # 先确保搜索框可见
                self.search_entry.update_idletasks()
                # 强制获取焦点
                self.search_entry.focus_force()
                self.search_entry.icursor(tk.END)
                print("[调试] 搜索框焦点设置完成")
            else:
                print("[调试] 搜索框不存在或已销毁")
        except Exception as e:
            print(f"[调试] 设置搜索框焦点失败: {e}")
    
    def clear_search_after_single_click(self):
        """单击后重置搜索状态并保持焦点在输入框 - 按照双击方法"""
        try:
            # 按照双击的方法，使用同样的清空逻辑
            self.reset_search_state(focus_entry=True, restore_placeholder=False)
        except Exception as e:
            print(f"清空搜索框失败: {e}")
            
    def _fast_reset_search_entry(self):
        """快速重置搜索输入框"""
        try:
            # 暂时解除 trace
            if hasattr(self, '_search_trace_id') and self._search_trace_id:
                self.search_var.trace_vdelete('w', self._search_trace_id)
            
            # 清空输入框
            self.search_var.set("")
            if hasattr(self, 'search_entry'):
                self.search_entry.delete(0, tk.END)
                self.search_entry.focus_set()
                self.search_entry.icursor(tk.END)
            
            # 重新绑定 trace
            self._search_trace_id = self.search_var.trace('w', self.on_search_change)
        except Exception as e:
            print(f"快速重置搜索框失败: {e}")
    
    def on_search_listbox_mousewheel(self, event):
        """搜索列表鼠标滚轮事件"""
        delta = -1 if event.delta > 0 else 1
        self.search_listbox.yview_scroll(delta, 'units')
    
    def on_search_listbox_enter(self, event):
        """搜索列表回车事件 - 直接复制"""
        self._handle_single_click_immediate()
        return 'break'
    
    def on_search_listbox_up(self, event):
        """搜索列表上键事件 - 恢复为1行显示"""
        if self.search_selected_index > 0:
            self.search_selected_index -= 1
            self.search_listbox.selection_clear(0, tk.END)
            self.search_listbox.selection_set(self.search_selected_index)
            self.search_listbox.see(self.search_selected_index)
        return 'break'
    
    def on_search_listbox_down(self, event):
        """搜索列表下键事件 - 恢复为1行显示"""
        if self.search_selected_index < len(self.search_results) - 1:
            self.search_selected_index += 1
            self.search_listbox.selection_clear(0, tk.END)
            self.search_listbox.selection_set(self.search_selected_index)
            self.search_listbox.see(self.search_selected_index)
        return 'break'
    
    def highlight_match(self, text, search_term):
        """高亮匹配文本（简化版）"""
        # 这里简化处理，实际可以使用更复杂的高亮逻辑
        return text
    
    def update_search_selection(self):
        """更新搜索选中项"""
        if not self.search_popup or not hasattr(self, 'search_listbox'):
            return
            
        # 清除所有选择
        self.search_listbox.selection_clear(0, tk.END)
        # 设置当前选中项 - 恢复为1行显示
        if 0 <= self.search_selected_index < len(self.search_results):
            self.search_listbox.selection_set(self.search_selected_index)
            self.search_listbox.see(self.search_selected_index)
    
    def _handle_click(self, instruction, widget):
        """处理单击事件"""
        self.copy_search_result(instruction)
    
    def copy_search_result(self, instruction):
        """复制搜索结果"""
        print(f"[调试] 开始复制搜索结果: {instruction.get('title', 'Unknown')}")
        self.copy_instruction_content(instruction)
        print(f"[调试] 复制搜索结果调用完成")
        # 注意：不在这里隐藏弹出框，由clear_search_after_single_click处理
    
    def view_search_result(self, instruction):
        """查看搜索结果"""
        try:
            print(f"双击事件触发: {instruction.get('title', 'Unknown')}")  # 调试信息
            print(f"指令数据: {instruction}")  # 调试信息
            
            # 直接创建对话框，不使用额外的方法
            dialog = CodeBrowserDialog(self, instruction)
            print(f"代码浏览对话框创建完成")
            
        except Exception as e:
            print(f"查看搜索结果失败: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"打开代码浏览失败: {str(e)}")
    
    def open_code_browser(self, instruction):
        """打开代码浏览对话框"""
        try:
            print(f"正在创建代码浏览对话框...")
            print(f"指令内容: {instruction.get('content', 'No content')[:100]}...")
            dialog = CodeBrowserDialog(self, instruction)
            print(f"代码浏览对话框创建成功")
        except Exception as e:
            print(f"创建代码浏览对话框失败: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"打开代码浏览失败: {str(e)}")
    
    def hide_search_popup(self):
        """隐藏搜索弹出框 - 轻量化版本"""
        # 清理所有定时器
        try:
            if hasattr(self, '_search_click_timer') and self._search_click_timer:
                self.root.after_cancel(self._search_click_timer)
                self._search_click_timer = None
            
            if hasattr(self, '_search_delay_id') and self._search_delay_id:
                self.root.after_cancel(self._search_delay_id)
                self._search_delay_id = None
        except Exception:
            pass
        
        # 快速销毁搜索弹出框
        if self.search_popup:
            try:
                # 直接销毁，不进行复杂的清理流程
                self.search_popup.destroy()
            except Exception:
                pass
            finally:
                self.search_popup = None
        
        # 清除搜索状态
        self.search_results = []
        self.search_selected_index = -1
            
    def _release_search_popup_topmost(self):
        """释放搜索弹窗的置顶状态，避免影响主窗口操作"""
        try:
            if self.search_popup and self.search_popup.winfo_exists():
                self.search_popup.attributes('-topmost', False)
        except Exception as e:
            print(f"[调试] 释放搜索弹出框 topmost 失败: {e}")

    def reset_search_state(self, focus_entry=True, restore_placeholder=True):
        """重置搜索框状态：清空内容、隐藏列表并可选聚焦输入框"""
        try:
            if hasattr(self, '_search_delay_id') and self._search_delay_id:
                self.root.after_cancel(self._search_delay_id)
                self._search_delay_id = None
        except Exception:
            pass

        # 隐藏弹出框与结果
        self.hide_search_popup()

        # 暂时解除 trace，防止 set 时再次触发搜索
        try:
            if hasattr(self, '_search_trace_id') and self._search_trace_id:
                self.search_var.trace_vdelete('w', self._search_trace_id)
        except Exception:
            pass

        # 清空变量与输入框
        try:
            self.search_var.set("")
            if hasattr(self, 'search_entry'):
                self.search_entry.delete(0, tk.END)
                # 无论是否恢复占位符，都要确保输入框处于正确状态
                if restore_placeholder:
                    self.search_entry.insert(0, "搜索指令...")
                    self.search_entry.configure(fg='#999999')
                else:
                    # 不恢复占位符时，确保输入框为空但可以正常输入
                    self.search_entry.configure(fg=self.colors['text'])
        except Exception:
            pass

        # 重新绑定 trace
        try:
            self._search_trace_id = self.search_var.trace('w', self.on_search_change)
        except Exception:
            pass

        # 重置搜索相关状态变量
        self.search_results = []
        self.search_selected_index = -1

        if focus_entry:
            # 使用统一的焦点设置方法
            self.root.after(1, self._force_search_focus)

    def load_data(self):
        """加载数据"""
        try:
            if os.path.exists('instructions.json'):
                with open('instructions.json', 'r', encoding='utf-8') as f:
                    self.instructions = json.load(f)
            else:
                self.load_default_data()
        except Exception as e:
            print(f"加载数据失败: {e}")
            self.load_default_data()
            
        # 加载全局变量
        self.load_global_variables()
            
    def load_default_data(self):
        """加载默认数据"""
        self.instructions = [
            {'id': 1, 'title': '我希望您充当自定义GPT', 'content': '我希望您充当自定义GPT，我将为您提供一个指令或任务，您需要根据我的要求进行回应。', 'category': 'ai', 'created_at': datetime.now().isoformat()},
            {'id': 2, 'title': '魔法指令', 'content': '提供页面网站：请详细分析该网站的功能、界面和可复制的web端代码', 'category': 'web', 'created_at': datetime.now().isoformat()},
            {'id': 3, 'title': 'AI', 'content': '你是一个专业的AI助手，请根据用户的需求提供准确、有用的回答。', 'category': 'ai', 'created_at': datetime.now().isoformat()},
            {'id': 4, 'title': '等候', 'content': '请等候，正在处理您的请求...', 'category': 'default', 'created_at': datetime.now().isoformat()},
            {'id': 5, 'title': '等行元素(web)', 'content': '请提供网页中等行元素的详细信息和使用方法', 'category': 'web', 'created_at': datetime.now().isoformat()},
            {'id': 6, 'title': '等行元素(win)', 'content': '请提供Windows应用程序中等行元素的详细信息和使用方法', 'category': 'automation', 'created_at': datetime.now().isoformat()},
            {'id': 7, 'title': '等待图像', 'content': '正在等待图像加载，请稍候...', 'category': 'media', 'created_at': datetime.now().isoformat()},
            {'id': 8, 'title': '等待文件', 'content': '正在等待文件上传/下载完成...', 'category': 'default', 'created_at': datetime.now().isoformat()},
            {'id': 9, 'title': '等待文件(OCR)', 'content': '正在等待OCR识别文件，请保持文件清晰可读...', 'category': 'analysis', 'created_at': datetime.now().isoformat()},
            {'id': 10, 'title': '等待窗口', 'content': '正在等待目标窗口打开...', 'category': 'automation', 'created_at': datetime.now().isoformat()},
            {'id': 11, 'title': '开启模拟真人操作', 'content': '启用模拟真人操作模式，包括随机延迟和自然的鼠标移动', 'category': 'automation', 'created_at': datetime.now().isoformat()},
            {'id': 12, 'title': '结束模拟真人操作', 'content': '关闭模拟真人操作模式', 'category': 'automation', 'created_at': datetime.now().isoformat()}
        ]
        
    def save_data(self):
        """保存数据"""
        try:
            with open('instructions.json', 'w', encoding='utf-8') as f:
                json.dump(self.instructions, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("错误", f"保存数据失败: {str(e)}")


class InstructionDialog:
    """指令编辑对话框 - 上下分隔布局"""
    def __init__(self, parent, title, instruction=None, default_category='default', parent_app=None):
        self.result = None
        self.instruction = instruction
        self.default_category = default_category
        self.parent_app = parent_app
        self.variables = []  # 存储变量列表
        
        # 定义变量类型选项
        self.variable_types = [
            "id",
            "class", 
            "TagName",
            "id列表",
            "class列表",
            "TagName列表",
            "字符串",
            "整数",
            "浮点数",
            "布尔值",
            "列表",
            "字典",
            "任意类型"
        ]
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        # 缩小为原始尺寸的 0.75 倍
        self.dialog.geometry("675x563")
        self.dialog.minsize(675, 488)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 50,
            parent.winfo_rooty() + 50
        ))
        
        self.setup_dialog(instruction)
        
        # 等待对话框关闭
        self.dialog.wait_window()
        
    def create_button(self, parent, text, command, variant='ghost', size='md'):
        """使用父应用的按钮工厂，保持风格一致"""
        if self.parent_app and hasattr(self.parent_app, 'create_button'):
            return self.parent_app.create_button(parent, text, command, variant, size)
        else:
            # 备用方案：创建简单按钮
            return tk.Button(parent, text=text, command=command)
        
    def setup_dialog(self, instruction=None):
        """设置对话框 - 上下分隔布局"""
        # 统一使用父应用 tokens 的间距
        gap_x = getattr(self.parent_app, 'tokens', {}).get('gap_x', 10)
        gap_y = getattr(self.parent_app, 'tokens', {}).get('gap_y', 8)
        section_gap_y = getattr(self.parent_app, 'tokens', {}).get('section_gap_y', 15)
        main_frame = tk.Frame(self.dialog, padx=gap_x+5, pady=gap_y+6)
        main_frame.pack(fill=tk.BOTH, expand=True)
        # 使用grid将内容与底部按钮分区，确保按钮常显
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        content_area = tk.Frame(main_frame)
        content_area.grid(row=0, column=0, sticky='nsew')
        
        # 基本信息区域 - 缩减留白
        basic_frame = tk.Frame(content_area)
        basic_frame.pack(fill=tk.X, pady=(0, section_gap_y//2))
        
        # 标题和类别在同一行
        info_row = tk.Frame(basic_frame)
        info_row.pack(fill=tk.X)
        
        # 标题（左侧）
        title_frame = tk.Frame(info_row)
        title_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, gap_x))
        tk.Label(title_frame, text="指令标题:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.title_entry = tk.Entry(title_frame, font=('Microsoft YaHei UI', 10))
        self.title_entry.pack(fill=tk.X, pady=(3, 0))
        
        # 类别（右侧）
        category_frame = tk.Frame(info_row)
        category_frame.pack(side=tk.LEFT)
        tk.Label(category_frame, text="类别:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        
        # 设置初始值
        initial_category = self.default_category if not instruction else instruction.get('category', 'default')
        if self.parent_app and hasattr(self.parent_app, 'category_names'):
            initial_display = self.parent_app.category_names.get(initial_category, initial_category)
        else:
            display_mapping = {'default': '其他', 'ai': 'AI', 'web': '网页自动化', 
                             'automation': '自动化', 'analysis': '分析处理', 'media': '媒体处理'}
            initial_display = display_mapping.get(initial_category, initial_category)
        
        self.category_var = tk.StringVar(value=initial_display)
        
        # 获取动态分类列表
        if self.parent_app and hasattr(self.parent_app, 'get_category_display_list'):
            category_list = self.parent_app.get_category_display_list()
        else:
            category_list = ['其他', 'AI', '网页自动化', '自动化', '分析处理', '媒体处理']
        
        category_combo = ttk.Combobox(category_frame, textvariable=self.category_var, 
                                     values=category_list,
                                     state='readonly', width=15, font=('Microsoft YaHei UI', 10))
        category_combo.pack(pady=(3, 0))
        
        # 保存分类映射关系，用于后续转换
        self.category_mapping = {}
        if self.parent_app and hasattr(self.parent_app, 'category_names'):
            self.category_mapping = {v: k for k, v in self.parent_app.category_names.items()}
        else:
            self.category_mapping = {
                '其他': 'default', 'AI': 'ai', '网页自动化': 'web', 
                '自动化': 'automation', '分析处理': 'analysis', '媒体处理': 'media'
            }
        
        # 保存引用以便后续更新
        if self.parent_app and not hasattr(self.parent_app, 'category_combo_refs'):
            self.parent_app.category_combo_refs = []
        if self.parent_app:
            self.parent_app.category_combo_refs.append(category_combo)
        
        # ================ 上半部分：代码编辑区域 - 缩减高度 ================
        code_frame = tk.LabelFrame(content_area, text="代码区域", font=('Microsoft YaHei UI', 11))
        code_frame.pack(fill=tk.BOTH, expand=True, pady=(0, section_gap_y//3))
        
        # 代码编辑器
        code_container = tk.Frame(code_frame)
        code_container.pack(fill=tk.BOTH, expand=True, padx=gap_x, pady=gap_y)
        
        self.content_text = tk.Text(code_container, font=('Microsoft YaHei UI', 10), height=8,
                                   bg='#f8f8f8', fg='#333333', insertbackground='#333333')
        
        # 强制设置字体为非加粗
        self.content_text.configure(font=('Microsoft YaHei UI', 10, 'normal'))
        
        # 添加滚动条
        code_scrollbar = ttk.Scrollbar(code_container, orient="vertical", command=self.content_text.yview)
        self.content_text.configure(yscrollcommand=code_scrollbar.set)
        
        self.content_text.pack(side="left", fill="both", expand=True)
        code_scrollbar.pack(side="right", fill="y")
        
        # ================ 下半部分：变量表格 - 扩大空间 ================
        # 局部变量区域：去掉标题文字，整体拉高（占更多空间）
        variables_frame = tk.LabelFrame(content_area, text="", font=('Microsoft YaHei UI', 11))
        variables_frame.pack(fill=tk.BOTH, expand=True, pady=(0, section_gap_y//2))
        
        # 变量操作工具栏 - 缩减留白
        var_toolbar = tk.Frame(variables_frame)
        var_toolbar.pack(fill=tk.X, padx=gap_x, pady=(gap_y//2, 0))
        
        # 缩小按钮尺寸，节省空间
        self.create_button(var_toolbar, "+ 添加变量", self.add_variable, 'primary', 'sm').pack(side=tk.LEFT, padx=(0, 4))
        self.create_button(var_toolbar, "删除选中", self.delete_variable, 'danger', 'sm').pack(side=tk.LEFT, padx=(0, 4))
        self.create_button(var_toolbar, "复制", self.copy_selected_variable, 'success', 'sm').pack(side=tk.LEFT, padx=(0, 4))
        
        # 变量表格 - 扩大空间
        table_frame = tk.Frame(variables_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=gap_x, pady=(gap_y//2, gap_y//2))
        
        # 创建可编辑表格
        columns = ('变量名称', '参数方向', '参数类型', '默认值', '描述', '复制')
        self.variables_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=12)
        
        # 设置选择模式 - 允许单行选择
        self.variables_tree.configure(selectmode='browse')
        
        # 设置列标题和宽度
        self.variables_tree.heading('变量名称', text='变量名称')
        self.variables_tree.heading('参数方向', text='参数方向')
        self.variables_tree.heading('参数类型', text='参数类型')
        self.variables_tree.heading('默认值', text='默认值')
        self.variables_tree.heading('描述', text='描述')
        self.variables_tree.heading('复制', text='复制')
        
        self.variables_tree.column('变量名称', width=120)
        self.variables_tree.column('参数方向', width=80)
        self.variables_tree.column('参数类型', width=80)
        self.variables_tree.column('默认值', width=120)
        self.variables_tree.column('描述', width=120)  # 缩短描述列宽度
        self.variables_tree.column('复制', width=60)   # 添加复制列
        
        # 表格滚动条
        var_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.variables_tree.yview)
        self.variables_tree.configure(yscrollcommand=var_scrollbar.set)
        
        self.variables_tree.pack(side="left", fill="both", expand=True)
        var_scrollbar.pack(side="right", fill="y")
        
        # 绑定编辑事件
        self.variables_tree.bind('<Button-1>', self.on_tree_click)
        self.variables_tree.bind('<Double-1>', self.on_tree_double_click)
        self.variables_tree.bind('<<TreeviewSelect>>', self.on_variable_select)  # 添加选择事件监听
        
        # 编辑控件（初始隐藏）
        self.edit_entry = None
        self.edit_combo = None
        self.current_edit_item = None
        self.current_edit_col = None
        
        # 底部按钮（固定高度，确保始终可见）- 进一步减小高度与内边距
        toolbar_bg = self.parent_app.colors.get('toolbar_bg', '#f5f5f5') if self.parent_app else '#f5f5f5'
        button_frame = tk.Frame(main_frame, height=36, bg=toolbar_bg)
        button_frame.grid(row=1, column=0, sticky='ew', pady=(3, 0))
        button_frame.pack_propagate(False)
        
        # 右侧按钮组
        right_buttons = tk.Frame(button_frame, bg=button_frame.cget('bg'))
        right_buttons.pack(side=tk.RIGHT, pady=3)
        
        # 右下角 确认/取消 按钮
        self.create_button(right_buttons, "取消", self.cancel, 'ghost').pack(side=tk.RIGHT, padx=(10, 0))
        self.create_button(right_buttons, "确认", self.ok, 'primary').pack(side=tk.RIGHT)
        
        # 左侧删除按钮（仅编辑时显示）
        if instruction:
            self.create_button(button_frame, "删除", self.delete, 'danger').pack(side=tk.LEFT)
        
        # 填充数据
        if instruction:
            self.title_entry.insert(0, instruction['title'])
            self.category_var.set(instruction.get('category', 'default'))
            self.content_text.insert(1.0, instruction['content'])
            
            # 加载变量数据（如果存在）
            if 'variables' in instruction:
                self.variables = instruction['variables'].copy()
                self.refresh_variables_table()
            
        self.title_entry.focus_set()
        # 回车确认 / Esc 取消
        self.dialog.bind('<Return>', lambda e: self.ok())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
    def add_variable(self):
        """添加变量 - 直接在表格中插入新行"""
        # 添加空变量
        new_var = {
            'name': f'变量{len(self.variables) + 1}',
            'direction': '输入',
            'type': '字符串',
            'default': '',
            'description': ''
        }
        self.variables.append(new_var)
        self.refresh_variables_table()
        
        # 自动选中新增的行并编辑名称
        items = self.variables_tree.get_children()
        if items:
            self.variables_tree.selection_set(items[-1])
            self.start_edit_cell(items[-1], '变量名称')
    
    def on_tree_click(self, event):
        """表格单击事件"""
        item = self.variables_tree.identify('item', event.x, event.y)
        col = self.variables_tree.identify('column', event.x, event.y)
        
        if item and col:
            col_name = self.variables_tree.heading(col)['text']
            
            # 如果是复制列，直接复制该行的默认值
            if col_name == '复制':
                self.variables_tree.selection_set(item)  # 选中该行
                self.copy_selected_variable()
                return
            
            # 如果是下拉列，使用独立弹窗选择器
            if col_name in ['参数方向', '参数类型']:
                try:
                    self.end_edit()
                    bbox = self.variables_tree.bbox(item, col)
                    if not bbox:
                        return
                    x, y, width, height = bbox
                    abs_x = self.variables_tree.winfo_rootx() + x
                    abs_y = self.variables_tree.winfo_rooty() + y + height

                    values = self.variables_tree.item(item)['values']
                    try:
                        col_index = int(str(col).replace('#','')) - 1
                    except Exception:
                        col_index = 0
                    current_value = values[col_index] if 0 <= col_index < len(values) else ''
                    default_types = [
                        'id','class','TagName','id列表','class列表','TagName列表',
                        '字符串','整数','浮点数','布尔值','列表','字典','任意类型'
                    ]
                    options = ['输入', '输出'] if col_name == '参数方向' else list(getattr(self, 'variable_types', default_types))

                    row_index = self.variables_tree.index(item)

                    # 使用带滚动的列表弹窗
                    key = 'direction' if col_name == '参数方向' else 'type'
                    def on_select(val):
                        self._apply_local_choice(row_index, key, val)
                    
                    self._show_list_popup(abs_x, abs_y, width, options, current_value, on_select, self.dialog)
                except Exception as e:
                    print(f"显示变量选择器失败: {e}")
                return

            # 否则进入普通编辑
            self.end_edit()
            self.start_edit_cell(item, col_name)
    
    def on_tree_double_click(self, event):
        """表格双击事件"""
        # 双击时不做额外处理，单击已经处理了编辑
        pass
    
    
    def on_variable_select(self, event):
        """变量选择事件"""
        # 记录选中状态，可用于调试
        selection = self.variables_tree.selection()
        if selection:
            print(f"选中的变量项: {len(selection)} 个")
        
    def start_edit_cell(self, item, col_name):
        """开始编辑单元格"""
        if not item:
            return
            
        # 结束上一次编辑
        self.end_edit()
        
        # 获取单元格位置和尺寸
        bbox = self.variables_tree.bbox(item, col_name)
        if not bbox:
            return
            
        x, y, width, height = bbox
        
        # 获取当前值
        values = self.variables_tree.item(item)['values']
        col_index = list(self.variables_tree['columns']).index(col_name)
        current_value = values[col_index] if col_index < len(values) else ''
        
        # 记录编辑信息
        self.current_edit_item = item
        self.current_edit_col = col_name
        
        # 根据列类型创建编辑控件（类型/方向使用弹窗，这里只处理文本）
        if col_name not in ['参数方向', '参数类型']:
            # 文本框
            self.edit_entry = tk.Entry(self.variables_tree, font=('Microsoft YaHei UI', 9))
            self.edit_entry.insert(0, current_value)
            self.edit_entry.place(x=x, y=y, width=width, height=height)
            self.edit_entry.focus_set()
            self.edit_entry.select_range(0, tk.END)
            self.edit_entry.bind('<Return>', self.finish_edit)
            self.edit_entry.bind('<FocusOut>', self.finish_edit)
            self.edit_entry.bind('<Tab>', self.finish_edit)
    
    def finish_edit(self, event=None):
        """完成编辑"""
        if not (self.current_edit_item and self.current_edit_col):
            return
            
        # 获取新值
        if self.edit_combo:
            new_value = self.edit_combo.get()
        elif self.edit_entry:
            new_value = self.edit_entry.get()
        else:
            return
            
        # 更新数据
        item_index = self.variables_tree.index(self.current_edit_item)
        if 0 <= item_index < len(self.variables):
            col_mapping = {
                '变量名称': 'name',
                '参数方向': 'direction', 
                '参数类型': 'type',
                '默认值': 'default',
                '描述': 'description'
            }
            
            if self.current_edit_col in col_mapping:
                self.variables[item_index][col_mapping[self.current_edit_col]] = new_value
                self.refresh_variables_table()
        
        self.end_edit()
        
    def cancel_edit(self, event=None):
        """取消编辑"""
        self.end_edit()
        
    def end_edit(self):
        """结束编辑"""
        if self.edit_entry:
            self.edit_entry.destroy()
            self.edit_entry = None
        if self.edit_combo:
            self.edit_combo.destroy() 
            self.edit_combo = None
        self.current_edit_item = None
        self.current_edit_col = None

    def _apply_local_choice(self, row_index, key, new_value):
        try:
            if 0 <= row_index < len(self.variables):
                self.variables[row_index][key] = new_value
                self.refresh_variables_table()
                print(f"变量已保存: {key} = {new_value}")
        except Exception as e:
            print(f"应用局部变量选择失败: {e}")
    
    def _show_list_popup(self, abs_x, abs_y, width, options, current_value, on_select, parent=None):
        """在对话框内显示通用列表弹窗（Toplevel + Listbox）"""
        try:
            parent_win = parent or self.dialog
            popup = tk.Toplevel(parent_win)
            popup.wm_overrideredirect(True)
            popup.transient(parent_win)
            # 尺寸与位置
            item_height = 24
            max_visible = min(8, len(options)) or 1
            height = item_height * max_visible + 4
            popup.geometry(f"{max(width, 120)}x{height}+{abs_x}+{abs_y}")

            frame = tk.Frame(popup, bg='white', bd=1, relief='solid')
            frame.pack(fill=tk.BOTH, expand=True)

            lb = tk.Listbox(frame, activestyle='dotbox', exportselection=False)
            for opt in options:
                lb.insert(tk.END, opt)
            lb.pack(fill=tk.BOTH, expand=True)

            # 预选中
            try:
                idx = options.index(current_value)
                lb.selection_set(idx)
                lb.see(idx)
            except ValueError:
                pass

            def commit_selection():
                sel = lb.curselection()
                if sel:
                    val = options[sel[0]]
                    try:
                        on_select(val)
                    except Exception:
                        pass
                popup.destroy()

            lb.bind('<Return>', lambda e: (commit_selection(), 'break'))
            lb.bind('<Double-Button-1>', lambda e: commit_selection())
            lb.bind('<Escape>', lambda e: popup.destroy())
            lb.focus_set()

            def on_focus_out(e):
                try:
                    popup.destroy()
                except Exception:
                    pass
            popup.bind('<FocusOut>', on_focus_out)

            def on_mousewheel(event):
                delta = -1 if event.delta > 0 else 1
                lb.yview_scroll(delta, 'units')
            popup.bind('<MouseWheel>', on_mousewheel)

        except Exception as e:
            print(f"创建下拉弹窗失败(对话框): {e}")
    
    def delete_variable(self):
        """删除选中变量 - 最终版本"""
        selection = self.variables_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请选中要删除的变量")
            return
        
        # 先获取选中项的值，避免在确认对话框后选中状态丢失
        variables_to_delete = []
        for selected_item in selection:
            try:
                item_values = self.variables_tree.item(selected_item, 'values')
                if item_values and len(item_values) > 0:
                    var_name = item_values[0]  # 第一列是变量名称
                    variables_to_delete.append(var_name)
            except tk.TclError:
                # 如果项目不存在，直接跳过
                continue
        
        if not variables_to_delete:
            messagebox.showwarning("警告", "未找到有效的选中变量")
            return
        
        # 显示确认对话框
        var_names = ", ".join(variables_to_delete)
        if messagebox.askyesno("确认删除", f"确定要删除以下变量吗？\n{var_names}"):
            # 结束编辑状态
            self.end_edit()
            
            # 从变量列表中删除（通过名称匹配）
            original_count = len(self.variables)
            self.variables = [var for var in self.variables if var.get('name', '') not in variables_to_delete]
            deleted_count = original_count - len(self.variables)
            
            # 刷新表格显示
            self.refresh_variables_table()
            
            # 显示结果
            if deleted_count > 0:
                print(f"成功删除了 {deleted_count} 个变量")
            else:
                messagebox.showwarning("警告", "未找到匹配的变量")
    
    def copy_selected_variable(self):
        """复制选中变量：有默认值复制{默认值}，没默认值复制{变量名}"""
        selection = self.variables_tree.selection()
        if not selection:
            return  # 静默返回，不显示警告
        
        # 获取选中项的值
        selected_item = selection[0]
        try:
            item_values = self.variables_tree.item(selected_item, 'values')
            print(f"调试：item_values = {item_values}")  # 调试信息
            if item_values and len(item_values) >= 4:
                var_name = item_values[0]  # 变量名称
                default_value = item_values[3]  # 默认值（第4列）
                print(f"调试：var_name = '{var_name}', default_value = '{default_value}'")  # 调试信息
                
                # 判断是否有默认值
                if default_value and default_value.strip():  # 有默认值且不为空
                    copy_text = f"{{{default_value}}}"
                    print(f"调试：有默认值，复制 = '{copy_text}'")
                else:  # 没有默认值，复制变量名
                    copy_text = f"{{{var_name}}}"
                    print(f"调试：无默认值，复制变量名 = '{copy_text}'")
                
                # 复制到剪贴板
                import pyperclip
                pyperclip.copy(copy_text)
                
                # 不显示弹窗，静默复制
            else:
                print(f"调试：item_values长度不足，len={len(item_values) if item_values else 0}")  # 调试信息
        except Exception as e:
            print(f"调试：复制异常 = {e}")  # 调试信息
    
    def refresh_variables_table(self):
        """刷新变量表格"""
        # 清空表格
        for item in self.variables_tree.get_children():
            self.variables_tree.delete(item)
        
        # 添加变量数据
        for i, var in enumerate(self.variables):
            item_id = self.variables_tree.insert('', 'end', values=(
                var.get('name', ''),
                var.get('direction', ''),
                var.get('type', ''),
                var.get('default', ''),
                var.get('description', ''),
                '复制'  # 复制列显示"复制"文字
            ))
        
    def delete(self):
        """删除按钮"""
        if self.instruction and messagebox.askyesno("确认删除", f'确定要删除指令 "{self.instruction["title"]}" 吗？'):
            # 返回删除标志
            self.result = {'action': 'delete', 'id': self.instruction['id']}
            self.dialog.destroy()
    
    def ok(self):
        """确定按钮"""
        title = self.title_entry.get().strip()
        content = self.content_text.get(1.0, tk.END).strip()
        
        if not title:
            messagebox.showwarning("警告", "请输入指令标题")
            return
            
        if not content:
            messagebox.showwarning("警告", "请输入指令内容")
            return
            
        self.result = {
            'action': 'save',
            'title': title,
            'content': content,
            'category': self.category_mapping.get(self.category_var.get(), self.category_var.get()),
            'variables': self.variables.copy()  # 保存变量数据
        }
        if self.instruction:
            self.result['id'] = self.instruction['id']
        self.dialog.destroy()
        
    def cancel(self):
        """取消按钮（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class VariableDialog:
    """变量编辑对话框"""
    def __init__(self, parent, title, variable=None, parent_app=None):
        self.result = None
        self.variable = variable
        self.parent_app = parent_app
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("450x300")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 100,
            parent.winfo_rooty() + 100
        ))
        
        self.setup_dialog()
        
        # 等待对话框关闭
        self.dialog.wait_window()
        
    def setup_dialog(self):
        """设置对话框"""
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 变量名称
        tk.Label(main_frame, text="变量名称:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.name_entry = tk.Entry(main_frame, font=('Microsoft YaHei UI', 10))
        self.name_entry.pack(fill=tk.X, pady=(3, 10))
        
        # 参数方向
        tk.Label(main_frame, text="参数方向:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.direction_var = tk.StringVar(value="输入")
        direction_frame = tk.Frame(main_frame)
        direction_frame.pack(fill=tk.X, pady=(3, 10))
        
        tk.Radiobutton(direction_frame, text="输入", variable=self.direction_var, 
                      value="输入", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT, padx=(0, 20))
        tk.Radiobutton(direction_frame, text="输出", variable=self.direction_var, 
                      value="输出", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
        
        # 参数类型
        tk.Label(main_frame, text="参数类型:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.type_var = tk.StringVar(value="字符串")
        type_combo = ttk.Combobox(main_frame, textvariable=self.type_var,
                                 values=self.parent_app.variable_types if self.parent_app else ["字符串", "整数", "浮点数", "布尔值", "列表", "字典"],
                                 state='readonly', font=('Microsoft YaHei UI', 10))
        type_combo.pack(fill=tk.X, pady=(3, 10))
        
        # 默认值
        tk.Label(main_frame, text="默认值:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.default_entry = tk.Entry(main_frame, font=('Microsoft YaHei UI', 10))
        self.default_entry.pack(fill=tk.X, pady=(3, 10))
        
        # 描述
        tk.Label(main_frame, text="描述:", font=('Microsoft YaHei UI', 10)).pack(anchor=tk.W)
        self.description_text = tk.Text(main_frame, font=('Microsoft YaHei UI', 10), height=4)
        self.description_text.pack(fill=tk.BOTH, expand=True, pady=(3, 15))
        
        # 按钮
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        # 右下角 确认/取消 按钮
        self.create_button(button_frame, "取消", self.cancel, 'ghost').pack(side=tk.RIGHT, padx=(10, 0))
        self.create_button(button_frame, "确认", self.ok, 'primary').pack(side=tk.RIGHT)
        # 回车确认 / Esc 取消
        self.dialog.bind('<Return>', lambda e: self.ok())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
        # 填充数据
        if self.variable:
            self.name_entry.insert(0, self.variable.get('name', ''))
            self.direction_var.set(self.variable.get('direction', '输入'))
            self.type_var.set(self.variable.get('type', '字符串'))
            self.default_entry.insert(0, self.variable.get('default', ''))
            self.description_text.insert(1.0, self.variable.get('description', ''))
            
        self.name_entry.focus_set()
        
    def ok(self):
        """确定按钮"""
        name = self.name_entry.get().strip()
        
        if not name:
            messagebox.showwarning("警告", "请输入变量名称")
            return
            
        self.result = {
            'name': name,
            'direction': self.direction_var.get(),
            'type': self.type_var.get(),
            'default': self.default_entry.get().strip(),
            'description': self.description_text.get(1.0, tk.END).strip()
        }
        self.dialog.destroy()
        
    def cancel(self):
        """取消按钮（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class InstructionExecuteDialog:
    """指令执行确认对话框"""
    def __init__(self, parent, instruction):
        self.instruction = instruction
        self.variables = instruction.get('variables', [])
        self.variable_values = {}  # 存储用户输入的变量值
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"IF {instruction['title']}")
        self.dialog.geometry("600x500")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 100,
            parent.winfo_rooty() + 50
        ))
        
        self.setup_dialog()
        
        # 等待对话框关闭
        self.dialog.wait_window()
        
    def setup_dialog(self):
        """设置对话框"""
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题区域
        title_frame = tk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 左侧标题
        title_info = tk.Frame(title_frame)
        title_info.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        tk.Label(title_info, text=f"IF {self.instruction['title']}", 
                font=('Microsoft YaHei UI', 12)).pack(anchor=tk.W)
        tk.Label(title_info, text="检测指定窗口是否存在", 
                font=('Microsoft YaHei UI', 10), fg='#666666').pack(anchor=tk.W)
        
        # 右侧使用说明按钮
        help_btn = self.create_button(title_frame, "使用说明", getattr(self, 'show_help', lambda: None), 'ghost', 'sm')
        help_btn.pack(side=tk.RIGHT)
        
        # 分隔线
        separator = tk.Frame(main_frame, height=1, bg='#E0E0E0')
        separator.pack(fill=tk.X, pady=(0, 20))
        
        # 创建可滚动区域
        canvas_frame = tk.Frame(main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg='white')
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg='white')
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 添加变量输入区域
        self.create_variable_inputs()
        
        # 底部按钮
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # 右侧按钮组
        right_buttons = tk.Frame(button_frame)
        right_buttons.pack(side=tk.RIGHT)
        
        # 右下角 确认/取消 按钮
        self.create_button(right_buttons, "取消", self.cancel, 'ghost').pack(side=tk.RIGHT, padx=(10, 0))
        self.create_button(right_buttons, "确认", self.confirm, 'primary').pack(side=tk.RIGHT)
        # 回车确认 / Esc 取消
        self.dialog.bind('<Return>', lambda e: self.confirm())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
        # 左侧运行合并按钮
        self.create_button(button_frame, "运行合并", self.run_merge if hasattr(self, 'run_merge') else self.confirm, 'primary').pack(side=tk.LEFT)
        
    def create_variable_inputs(self):
        """创建变量输入区域"""
        # 输入变量区域
        input_vars = [v for v in self.variables if v.get('direction') == '输入']
        if input_vars:
            input_frame = tk.LabelFrame(self.scrollable_frame, text="指令输入", 
                                      font=('Microsoft YaHei UI', 11), 
                                      bg='white', padx=10, pady=10)
            input_frame.pack(fill=tk.X, padx=10, pady=(0, 15))
            
            for var in input_vars:
                self.create_variable_input(input_frame, var)
        
        # 输出变量区域
        output_vars = [v for v in self.variables if v.get('direction') == '输出']
        if output_vars:
            output_frame = tk.LabelFrame(self.scrollable_frame, text="指令输出", 
                                       font=('Microsoft YaHei UI', 11), 
                                       bg='white', padx=10, pady=10)
            output_frame.pack(fill=tk.X, padx=10, pady=(0, 15))
            
            # 输出变量显示但不可编辑
            output_label = tk.Label(output_frame, text="当前节点无任何可输出", 
                                   font=('Microsoft YaHei UI', 10), fg='#999999', bg='white')
            output_label.pack(pady=20)
        
        # 如果没有变量，显示提示
        if not self.variables:
            no_vars_label = tk.Label(self.scrollable_frame, 
                                   text="此指令没有定义变量，将直接复制原始代码", 
                                   font=('Microsoft YaHei UI', 10), fg='#666666', bg='white')
            no_vars_label.pack(pady=50)
    
    def create_variable_input(self, parent, variable):
        """创建单个变量输入控件"""
        var_frame = tk.Frame(parent, bg='white')
        var_frame.pack(fill=tk.X, pady=5)
        
        # 变量名称和类型
        name_frame = tk.Frame(var_frame, bg='white')
        name_frame.pack(fill=tk.X, pady=(0, 5))
        
        tk.Label(name_frame, text=variable['name'], 
                font=('Microsoft YaHei UI', 10), bg='white').pack(side=tk.LEFT)
        
        type_label = tk.Label(name_frame, text=variable['type'], 
                            font=('Microsoft YaHei UI', 9), fg='#666666', bg='white')
        type_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # 输入控件
        if variable['type'] == '布尔值':
            # 布尔值使用下拉框
            var_input = ttk.Combobox(var_frame, values=['True', 'False'], 
                                   state='readonly', font=('Microsoft YaHei UI', 10))
            var_input.set(variable.get('default', 'True'))
        elif variable['type'] in ['列表', '字典']:
            # 复杂类型使用文本框
            var_input = tk.Text(var_frame, height=3, font=('Microsoft YaHei UI', 10))
            var_input.insert(1.0, variable.get('default', ''))
        else:
            # 其他类型使用单行输入框
            var_input = tk.Entry(var_frame, font=('Microsoft YaHei UI', 10))
            var_input.insert(0, variable.get('default', ''))
        
        var_input.pack(fill=tk.X, pady=(0, 5))
        
        # 存储输入控件引用
        self.variable_values[variable['name']] = var_input
        
        # 描述
        if variable.get('description'):
            desc_label = tk.Label(var_frame, text=variable['description'], 
                                font=('Microsoft YaHei UI', 9), fg='#666666', 
                                bg='white', wraplength=500, justify='left')
            desc_label.pack(fill=tk.X)
    
    def get_variable_value(self, var_name, input_widget):
        """获取变量值并验证类型"""
        if isinstance(input_widget, tk.Text):
            value = input_widget.get(1.0, tk.END).strip()
        else:
            value = input_widget.get().strip()
        
        # 获取变量类型信息进行验证
        var_type = None
        for var in self.instruction.get('input_variables', []):
            if var.get('name') == var_name:
                var_type = var.get('type', '字符串')
                break
        
        # 如果找到了变量类型，进行类型验证
        if var_type and value:
            self.validate_variable_type(var_name, value, var_type)
        
        return value
    
    def validate_variable_type(self, var_name, value, expected_type):
        """验证变量类型，类型不匹配时弹窗提示一次"""
        try:
            # 检查是否已经提示过这个变量的类型错误
            if not hasattr(self, '_type_warning_shown'):
                self._type_warning_shown = set()
            
            warning_key = f"{var_name}_{expected_type}_{value}"
            if warning_key in self._type_warning_shown:
                return True  # 已经提示过，不再提示
            
            is_valid = True
            
            if expected_type == '整数':
                try:
                    int(value)
                except ValueError:
                    is_valid = False
            elif expected_type == '浮点数':
                try:
                    float(value)
                except ValueError:
                    is_valid = False
            elif expected_type == '布尔值':
                if value.lower() not in ['true', 'false', '1', '0', 'yes', 'no']:
                    is_valid = False
            elif expected_type == '列表':
                # 简单的列表格式检查
                if not (value.startswith('[') and value.endswith(']')):
                    is_valid = False
            elif expected_type == '字典':
                # 简单的字典格式检查
                if not (value.startswith('{') and value.endswith('}')):
                    is_valid = False
            
            if not is_valid:
                self._type_warning_shown.add(warning_key)
                messagebox.showwarning(
                    "类型不匹配", 
                    f"变量 '{var_name}' 期望类型为 {expected_type}，但输入值为 '{value}'。\n请检查输入格式是否正确。"
                )
                return False
            
            return True
            
        except Exception as e:
            print(f"类型验证失败: {e}")
            return True  # 验证失败时不阻止用户操作
    
    def replace_variables_in_code(self, code):
        """在代码中替换变量"""
        result_code = code
        
        for var_name, input_widget in self.variable_values.items():
            var_value = self.get_variable_value(var_name, input_widget)
            
            # 在代码中查找并替换变量名
            # 支持多种格式：{var_name}, ${var_name}, {{var_name}}
            import re
            patterns = [
                rf'\{{{var_name}\}}',  # {var_name}
                rf'\$\{{{var_name}\}}',  # ${var_name}
                rf'\{{\{{{var_name}\}}\}}',  # {{var_name}}
                rf'\b{re.escape(var_name)}\b'  # 直接变量名
            ]
            
            for pattern in patterns:
                result_code = re.sub(pattern, var_value, result_code)
        
        return result_code
    
    def confirm(self):
        """确认按钮 - 复制替换后的代码"""
        try:
            # 获取原始代码
            original_code = self.instruction['content']
            
            # 替换变量
            final_code = self.replace_variables_in_code(original_code)
            
            # 复制到剪贴板
            pyperclip.copy(final_code)
            
            # 显示成功消息（简短提示）
            self.show_success_message()
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("错误", f"复制失败: {str(e)}")
    
    def show_success_message(self):
        """显示成功消息"""
        # 创建一个简单的成功提示
        success_window = tk.Toplevel(self.dialog)
        success_window.title("成功")
        success_window.geometry("300x100")
        success_window.transient(self.dialog)
        success_window.grab_set()
        
        # 居中显示
        success_window.geometry("+%d+%d" % (
            self.dialog.winfo_rootx() + 150,
            self.dialog.winfo_rooty() + 200
        ))
        
        tk.Label(success_window, text="✓ 代码已复制到剪贴板", 
                font=('Microsoft YaHei UI', 12), fg='#4CAF50').pack(pady=30)
        
        # 1.5秒后自动关闭
        success_window.after(1500, success_window.destroy)
    
    def cancel(self):
        """取消按钮（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class CodeBrowserDialog:
    """代码浏览对话框 - 双击指令时显示"""
    def __init__(self, parent_app, instruction):
        self.result = None
        self.instruction = instruction
        self.variables = instruction.get('variables', [])
        self.variable_values = {}  # 存储用户输入的变量值
        self.parent_app = parent_app  # 保存父应用引用，用于获取全局变量
        
        # 使用父应用的root窗口创建对话框
        self.dialog = tk.Toplevel(parent_app.root)
        self.dialog.title(f"代码浏览 - {instruction['title']}")
        # 缩小为编辑框的 0.75 倍
        self.dialog.geometry("675x563")
        self.dialog.minsize(675, 488)
        self.dialog.transient(parent_app.root)
        try:
            self.dialog.grab_set()
        except tk.TclError as e:
            print(f"设置对话框grab失败: {e}")
            # 继续执行，不阻塞
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (
            parent_app.root.winfo_rootx() + 50,
            parent_app.root.winfo_rooty() + 50
        ))
        
        self.setup_dialog()
        
        # 等待对话框关闭
        self.dialog.wait_window()
        
    def create_button(self, parent, text, command, variant='ghost', size='md'):
        """使用父应用的按钮工厂，保持风格一致"""
        return self.parent_app.create_button(parent, text, command, variant, size)
        
    def setup_dialog(self):
        """设置对话框界面 - 重构确保底部按钮始终可见"""
        # 获取UI设计令牌
        tokens = getattr(self.parent_app, 'tokens', {})
        gap_x = tokens.get('gap_x', 10)
        gap_y = tokens.get('gap_y', 8)
        section_gap_y = tokens.get('section_gap_y', 15)
        button_bar_height = tokens.get('button_bar_height', 44)
        
        # 主容器 - 使用grid布局确保底部按钮固定
        main_frame = tk.Frame(self.dialog, padx=gap_x+10, pady=gap_y+12)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 配置grid权重
        main_frame.grid_rowconfigure(0, weight=1)  # 内容区域可扩展
        main_frame.grid_columnconfigure(0, weight=1)
        
        # 内容区域 - 使用Frame包装，放在grid的row=0
        content_wrapper = tk.Frame(main_frame)
        content_wrapper.grid(row=0, column=0, sticky='nsew')
        
        # 标题区域
        title_frame = tk.Frame(content_wrapper)
        title_frame.pack(fill=tk.X, pady=(0, section_gap_y-3))
        
        title_label = tk.Label(title_frame, text=self.instruction['title'], 
                              font=('Microsoft YaHei UI', 14))
        title_label.pack(side=tk.LEFT)
        
        category_label = tk.Label(title_frame, text=f"[{self.instruction.get('category', 'default')}]", 
                                 font=('Microsoft YaHei UI', 10), fg='#666666')
        category_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # 主内容区域 - 左右分割
        content_paned = tk.PanedWindow(content_wrapper, orient=tk.HORIZONTAL, sashwidth=4)
        content_paned.pack(fill=tk.BOTH, expand=True, pady=(0, section_gap_y-3))
        
        # 左侧：变量输入区域
        self.create_variable_panel(content_paned)
        
        # 右侧：代码浏览区域
        self.create_code_panel(content_paned)
        
        # 设置初始分割比例
        self.dialog.after(100, lambda: content_paned.sash_place(0, 300, 0))
        
        # 底部按钮区域 - 固定在grid的row=1，固定高度
        toolbar_bg = self.parent_app.colors.get('toolbar_bg', '#f0f0f0') if self.parent_app else '#f0f0f0'
        button_frame = tk.Frame(main_frame, height=button_bar_height, bg=toolbar_bg)
        button_frame.grid(row=1, column=0, sticky='ew', pady=(gap_y, 0))
        button_frame.grid_propagate(False)  # 禁止自动调整大小
        
        # 右侧按钮组
        right_buttons = tk.Frame(button_frame, bg=button_frame.cget('bg'))
        right_buttons.pack(side=tk.RIGHT, pady=6)
        
        # 复制代码 / 取消 按钮
        self.create_button(right_buttons, "取消", self.cancel, 'ghost', 
                          self.parent_app.ui_settings.get('button_size','md')).pack(side=tk.RIGHT, padx=(8, 0))
        self.create_button(right_buttons, "复制代码", self.copy_code, 'primary', 
                          self.parent_app.ui_settings.get('button_size','md')).pack(side=tk.RIGHT)
        
        # 绑定快捷键
        self.dialog.bind('<Return>', lambda e: self.copy_code())
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
    def create_variable_panel(self, parent):
        """创建左侧变量输入面板"""
        var_frame = tk.Frame(parent, bg='white', width=300)
        var_frame.pack_propagate(False)
        
        # 过滤出输入类型的变量
        input_vars = [v for v in self.variables if v.get('direction') == '输入']
        
        if not input_vars:
            # 无输入变量时显示提示
            no_vars_label = tk.Label(var_frame, text="此指令没有定义输入变量", 
                                   font=('Microsoft YaHei UI', 12), fg='#999999', bg='white')
            no_vars_label.pack(expand=True)
        else:
            # 有输入变量时创建输入区域
            # 标题
            title_label = tk.Label(var_frame, text=f"输入变量 ({len(input_vars)}个)", 
                                 font=('Microsoft YaHei UI', 12), bg='white')
            title_label.pack(pady=(10, 15))
            
            # 创建滚动区域
            canvas = tk.Canvas(var_frame, bg='white', highlightthickness=0)
            scrollbar = ttk.Scrollbar(var_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg='white')
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(0, 10))
            scrollbar.pack(side="right", fill="y", pady=(0, 10))
            
            # 为每个输入变量添加输入控件
            for var in input_vars:
                self.create_variable_input(scrollable_frame, var)
        
        parent.add(var_frame)
        
    def create_variable_input(self, parent, variable):
        """创建单个变量输入控件 - 优化布局：3行并1行"""
        var_frame = tk.Frame(parent, bg='white')
        var_frame.pack(fill=tk.X, pady=4, padx=10)
        
        # 单行布局：变量名 + 输入框 + 下拉按钮
        input_container = tk.Frame(var_frame, bg='white')
        input_container.pack(fill=tk.X)
        
        # 变量名称（左侧）
        name_label = tk.Label(input_container, text=variable['name'] + ":", 
                            font=('Microsoft YaHei UI', 10), bg='white')
        name_label.pack(side=tk.LEFT)
        
        # 输入框（中间，带类型placeholder）
        var_type = variable.get('type', '字符串')
        placeholder_text = f"类型: {var_type}"
        
        if variable.get('type') == '布尔值':
            var_input = ttk.Combobox(input_container, values=['True', 'False'], 
                                   state='readonly', font=('Microsoft YaHei UI', 10), width=25)
            var_input.set(variable.get('default', 'True'))
        elif variable.get('type') in ['列表', '字典']:
            # 复杂类型使用文本框
            var_input = tk.Text(input_container, height=2, font=('Microsoft YaHei UI', 10))
            var_input.insert('1.0', variable.get('default', ''))
            var_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 2))
        else:
            # 普通输入框，带placeholder - 缩短长度
            var_input = tk.Entry(input_container, font=('Microsoft YaHei UI', 10), width=18)
            var_input.insert(0, variable.get('default', ''))
            # 设置placeholder效果
            if not variable.get('default', ''):
                var_input.insert(0, placeholder_text)
                var_input.configure(fg='#999999')
                # 不在这里绑定FocusIn事件，避免重复绑定
                var_input.bind('<FocusOut>', lambda e, widget=var_input, text=placeholder_text: self.on_input_focus_out(widget, text))
        
        # 只有非复杂类型才显示下拉按钮
        if variable.get('type') not in ['列表', '字典']:
            var_input.pack(side=tk.LEFT, padx=(8, 2))
            
            # 改进的下拉按钮样式 - fx风格
            dropdown_btn = tk.Button(input_container, text="fx", 
                                   font=('Microsoft YaHei UI', 9),
                                   bg='#0078D4', fg='white',
                                   relief='flat', bd=0,
                                   width=3, height=1,
                                   cursor='hand2',
                                   command=lambda: self.show_global_vars_dropdown(var_input, variable, dropdown_btn))
            dropdown_btn.pack(side=tk.LEFT, padx=(2, 0))
            
            # 添加悬停效果
            def on_enter(e):
                dropdown_btn.configure(bg='#106EBE')
            def on_leave(e):
                dropdown_btn.configure(bg='#0078D4')
            dropdown_btn.bind('<Enter>', on_enter)
            dropdown_btn.bind('<Leave>', on_leave)
            
            # 为输入框添加点击事件，点击时显示变量选择菜单
            def on_input_click(event):
                # 只有当用户明确点击fx按钮时才显示变量选择菜单
                # 输入框本身不再自动触发变量选择
                pass
            
            # 绑定点击事件
            var_input.bind('<Button-1>', on_input_click)
            var_input.bind('<FocusIn>', lambda e: self.on_input_focus_in_with_dropdown(var_input, placeholder_text, variable, dropdown_btn))
        
        # 存储输入控件引用
        self.variable_values[variable['name']] = var_input
        
        # 绑定变更事件，实时更新代码
        if isinstance(var_input, tk.Entry):
            var_input.bind('<KeyRelease>', self.on_variable_change)
        elif isinstance(var_input, tk.Text):
            var_input.bind('<KeyRelease>', self.on_variable_change)
        elif isinstance(var_input, ttk.Combobox):
            var_input.bind('<<ComboboxSelected>>', self.on_variable_change)
    
    def on_input_focus_in(self, widget, placeholder_text):
        """输入框获得焦点时清除placeholder"""
        if widget.get() == placeholder_text:
            widget.delete(0, tk.END)
            widget.configure(fg='#000000')
    
    def on_input_focus_out(self, widget, placeholder_text):
        """输入框失去焦点时显示placeholder"""
        if not widget.get():
            widget.insert(0, placeholder_text)
            widget.configure(fg='#999999')
    
    def on_input_focus_in_with_dropdown(self, widget, placeholder_text, variable, dropdown_btn):
        """输入框获得焦点时的处理，只处理placeholder，不自动显示全局变量选择"""
        # 只处理placeholder，不自动显示变量选择菜单
        self.on_input_focus_in(widget, placeholder_text)
    
    def show_global_vars_dropdown_for_table(self, input_widget, item):
        """为全局变量表格显示变量选择菜单"""
        try:
            # 获取当前编辑的变量信息
            values = self.global_vars_tree.item(item)['values']
            if len(values) < 2:
                return
            
            var_name = values[0]
            var_type = values[1]
            
            # 获取所有全局变量
            global_vars = self.global_variables
            
            if not global_vars:
                messagebox.showinfo("提示", "暂无全局变量")
                return
            
            # 根据变量类型过滤全局变量
            filtered_vars = []
            for gvar in global_vars:
                gvar_type = gvar.get('type', '字符串')
                # 如果类型匹配或者是通用类型，且不是自己
                if (gvar_type == var_type or var_type == '字符串') and gvar.get('name') != var_name:
                    filtered_vars.append(gvar)
            
            if not filtered_vars:
                messagebox.showinfo("提示", f"暂无{var_type}类型的其他全局变量")
                return
            
            # 创建弹出菜单
            popup_menu = tk.Menu(self.root, tearoff=0)
            
            for gvar in filtered_vars:
                var_name = gvar.get('name', '')
                var_desc = gvar.get('description', '')
                default_value = gvar.get('default', '')
                
                # 菜单项显示：变量名 - 描述
                menu_text = var_name
                if var_desc:
                    menu_text += f" - {var_desc}"
                
                popup_menu.add_command(
                    label=menu_text,
                    command=lambda val=var_name: self.set_global_var_value(input_widget, val)
                )
            
            # 在输入框位置显示菜单
            x = input_widget.winfo_rootx()
            y = input_widget.winfo_rooty() + input_widget.winfo_height()
            popup_menu.post(x, y)
            
        except Exception as e:
            print(f"显示全局变量下拉菜单失败: {e}")
            messagebox.showerror("错误", f"显示全局变量列表失败: {str(e)}")
    
    def on_global_input_focus_in(self, item):
        """全局变量输入框获得焦点时的处理"""
        # 如果输入框为空，显示变量选择菜单
        if not self.global_var_edit_entry.get().strip():
            self.root.after(100, lambda: self.show_global_vars_dropdown_for_table(self.global_var_edit_entry, item))
    
    def set_global_var_value(self, widget, value):
        """设置全局变量表格中的值"""
        widget.delete(0, tk.END)
        widget.insert(0, value)
            
    def show_global_vars_dropdown(self, input_widget, variable, dropdown_btn):
        """显示全局变量下拉菜单"""
        try:
            # 获取全局变量 - 使用更安全的方式
            global_vars = []
            if hasattr(self.parent_app, 'global_variables'):
                global_vars = self.parent_app.global_variables
            
            print(f"获取到全局变量数量: {len(global_vars)}")
            
            if not global_vars:
                # 检查是否已经提示过没有全局变量
                if not hasattr(self, '_no_global_vars_warning_shown'):
                    self._no_global_vars_warning_shown = True
                    messagebox.showinfo("提示", "暂无全局变量")
                return
            
            # 根据变量类型过滤全局变量
            var_type = variable.get('type', '字符串')
            filtered_vars = []
            
            for gvar in global_vars:
                gvar_type = gvar.get('type', '字符串')
                # 如果类型匹配或者是通用类型
                if gvar_type == var_type or var_type == '字符串':
                    filtered_vars.append(gvar)
            
            print(f"过滤后的变量数量: {len(filtered_vars)}")
            
            if not filtered_vars:
                # 检查是否已经提示过没有匹配类型的全局变量
                warning_key = f"no_{var_type}_vars"
                if not hasattr(self, '_no_type_vars_warning_shown'):
                    self._no_type_vars_warning_shown = set()
                
                if warning_key not in self._no_type_vars_warning_shown:
                    self._no_type_vars_warning_shown.add(warning_key)
                    messagebox.showinfo("提示", f"暂无{var_type}类型的全局变量")
                return
            
            # 创建弹出菜单
            popup_menu = tk.Menu(self.dialog, tearoff=0)
            
            for gvar in filtered_vars:
                var_name = gvar.get('name', '')
                var_desc = gvar.get('description', '')
                default_value = gvar.get('default', '')
                
                # 菜单项显示：变量名 - 描述
                menu_text = var_name
                if var_desc:
                    menu_text += f" - {var_desc}"
                
                popup_menu.add_command(
                    label=menu_text,
                    command=lambda val=var_name: self.set_variable_value(input_widget, val)
                )
            
            # 在下拉按钮位置显示菜单
            x = dropdown_btn.winfo_rootx()
            y = dropdown_btn.winfo_rooty() + dropdown_btn.winfo_height()
            popup_menu.post(x, y)
            
            print("已显示全局变量下拉菜单")
            
        except Exception as e:
            print(f"显示全局变量下拉菜单失败: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"显示全局变量列表失败: {str(e)}")
    
    def set_variable_value(self, input_widget, value):
        """设置变量值"""
        try:
            if isinstance(input_widget, tk.Entry):
                input_widget.delete(0, tk.END)
                input_widget.insert(0, str(value))
            elif isinstance(input_widget, tk.Text):
                input_widget.delete(1.0, tk.END)
                input_widget.insert(1.0, str(value))
            elif isinstance(input_widget, ttk.Combobox):
                input_widget.set(str(value))
            
            # 触发代码更新
            self.on_variable_change()
            
        except Exception as e:
            print(f"设置变量值失败: {e}")
        
    def create_code_panel(self, parent):
        """创建右侧代码显示面板"""
        code_frame = tk.Frame(parent, bg='#f8f8f8')
        
        # 标题
        title_label = tk.Label(code_frame, text="完整代码", 
                             font=('Microsoft YaHei UI', 12), bg='#f8f8f8')
        title_label.pack(pady=(10, 10))
        
        # 代码显示区域
        code_container = tk.Frame(code_frame, bg='#f8f8f8')
        code_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        self.code_text = tk.Text(code_container, font=('Microsoft YaHei UI', 11), 
                               bg='#ffffff', fg='#333333', insertbackground='#333333',
                               wrap=tk.WORD, state=tk.DISABLED)
        
        # 强制设置字体为非加粗
        self.code_text.configure(font=('Microsoft YaHei UI', 11, 'normal'))
        
        code_scrollbar = ttk.Scrollbar(code_container, orient="vertical", command=self.code_text.yview)
        self.code_text.configure(yscrollcommand=code_scrollbar.set)
        
        self.code_text.pack(side="left", fill="both", expand=True)
        code_scrollbar.pack(side="right", fill="y")
        
        # 初始化代码显示
        self.update_code_display()
        
        parent.add(code_frame)
        
    def on_variable_change(self, event=None):
        """变量值变更时更新代码显示"""
        self.update_code_display()
        
    def get_variable_value(self, var_name, input_data):
        """获取变量值"""
        # 处理新的存储结构
        if isinstance(input_data, dict):
            input_widget = input_data['input_widget']
        else:
            input_widget = input_data
            
        if isinstance(input_widget, tk.Text):
            return input_widget.get(1.0, tk.END).strip()
        else:
            return input_widget.get().strip()
        
    def replace_variables_in_code(self, code):
        """在代码中替换变量"""
        result_code = code
        print(f"原始代码: {code}")
        
        # 遍历所有定义的变量进行替换
        for variable in self.variables:
            var_name = variable.get('name', '')
            var_direction = variable.get('direction', '输入')
            
            # 获取变量值
            if var_direction == '输入' and var_name in self.variable_values:
                # 输入变量：使用用户输入的值
                input_widget = self.variable_values[var_name]
                var_value = self.get_variable_value(var_name, input_widget)
                print(f"获取输入变量值: {var_name} = '{var_value}'")
            else:
                # 输出变量或未找到输入控件：使用默认值
                var_value = variable.get('default', '')
                print(f"使用默认值: {var_name} ({var_direction}) = '{var_value}'")
            
            print(f"替换变量: {var_name} ({var_direction}) = '{var_value}'")
            
            # 在代码中查找并替换变量名
            # 支持多种格式：{var_name}, ${var_name}, {{var_name}}
            import re
            patterns = [
                rf'\{{{re.escape(var_name)}\}}',  # {var_name}
                rf'\$\{{{re.escape(var_name)}\}}',  # ${var_name}
                rf'\{{\{{{re.escape(var_name)}\}}\}}',  # {{var_name}}
            ]
            
            for pattern in patterns:
                if re.search(pattern, result_code):
                    old_code = result_code
                    result_code = re.sub(pattern, str(var_value), result_code)
                    print(f"匹配模式 {pattern}: '{old_code}' → '{result_code}'")
        
        print(f"最终代码: {result_code}")
        return result_code
        
    def update_code_display(self):
        """更新代码显示"""
        # 获取原始代码
        original_code = self.instruction['content']
        
        # 替换变量
        final_code = self.replace_variables_in_code(original_code)
        
        # 更新显示
        self.code_text.config(state=tk.NORMAL)
        self.code_text.delete(1.0, tk.END)
        self.code_text.insert(1.0, final_code)
        self.code_text.config(state=tk.DISABLED)
        
    def copy_code(self):
        """复制代码到剪贴板"""
        try:
            # 获取当前显示的代码
            code_content = self.code_text.get(1.0, tk.END).strip()
            pyperclip.copy(code_content)
            
            # 显示成功消息
            self.show_copy_success()
            
            # 复制后直接关闭代码浏览对话框，不延时
            self.cancel()
            
        except Exception as e:
            messagebox.showerror("错误", f"复制失败: {str(e)}")
            
    def show_copy_success(self):
        """显示复制成功消息"""
        # 创建一个简单的成功提示
        success_window = tk.Toplevel(self.dialog)
        success_window.title("成功")
        success_window.geometry("280x100")
        success_window.transient(self.dialog)
        # 不使用grab_set()，避免阻塞后续操作
        
        # 居中显示
        success_window.geometry("+%d+%d" % (
            self.dialog.winfo_rootx() + 300,
            self.dialog.winfo_rooty() + 250
        ))
        
        tk.Label(success_window, text="✓ 代码已复制到剪贴板", 
                font=('Microsoft YaHei UI', 12), fg='#4CAF50').pack(pady=30)
        
        # 750毫秒后自动关闭
        success_window.after(750, success_window.destroy)
        
    def cancel(self):
        """取消按钮（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class CategoryDialog:
    """分类添加对话框"""
    def __init__(self, parent, title):
        self.result = None
        
        # 创建对话框窗口
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x200")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # 创建界面
        self.create_widgets()
        
        # 等待对话框关闭
        self.dialog.wait_window()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = tk.Frame(self.dialog, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 标题
        title_label = tk.Label(main_frame, text="添加新分类", font=('Microsoft YaHei UI', 12, 'bold'), bg='white')
        title_label.pack(pady=(0, 20))
        
        # 分类名称输入
        name_frame = tk.Frame(main_frame, bg='white')
        name_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(name_frame, text="分类名称:", bg='white', font=('Microsoft YaHei UI', 9)).pack(anchor='w')
        self.name_entry = tk.Entry(name_frame, font=('Microsoft YaHei UI', 9), width=30)
        self.name_entry.pack(fill=tk.X, pady=(5, 0))
        self.name_entry.focus()
        
        # 按钮框架
        button_frame = tk.Frame(main_frame, bg='white')
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # 确定按钮
        ok_btn = self.create_button(button_frame, "确定", self.ok_clicked, 'primary')
        ok_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 取消按钮
        cancel_btn = self.create_button(button_frame, "取消", self.cancel_clicked, 'ghost')
        cancel_btn.pack(side=tk.RIGHT)
        
        # 绑定回车键
        self.dialog.bind('<Return>', lambda e: self.ok_clicked())
        self.dialog.bind('<Escape>', lambda e: self.cancel_clicked())
    
    def ok_clicked(self):
        """确定按钮点击"""
        name = self.name_entry.get().strip()
        
        if not name:
            messagebox.showerror("错误", "请输入分类名称")
            return
        
        # 生成分类键名（基于名称）
        key = name.lower().replace(' ', '_').replace('-', '_')
        # 移除特殊字符，只保留字母、数字、下划线
        key = ''.join(c for c in key if c.isalnum() or c == '_')
        
        self.result = (key, name)
        self.dialog.destroy()
    
    def cancel_clicked(self):
        """取消按钮点击（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class DeleteCategoryDialog:
    """删除分类选项对话框"""
    def __init__(self, parent, category, category_instructions, category_names, all_instructions):
        self.result = None
        self.target_category = None
        self.category = category
        self.category_instructions = category_instructions
        self.category_names = category_names
        self.all_instructions = all_instructions
        
        # 创建对话框窗口
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("删除分类")
        self.dialog.geometry("450x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # 创建界面
        self.create_widgets()
        
        # 等待对话框关闭
        self.dialog.wait_window()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = tk.Frame(self.dialog, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 标题
        title_label = tk.Label(main_frame, text="删除分类", font=('Microsoft YaHei UI', 12, 'bold'), bg='white')
        title_label.pack(pady=(0, 10))
        
        # 提示信息
        info_text = f"分类 '{self.category_names.get(self.category, self.category)}' 下有 {len(self.category_instructions)} 个指令。\n\n请选择删除方式："
        info_label = tk.Label(main_frame, text=info_text, bg='white', font=('Microsoft YaHei UI', 9), 
                             justify='left', wraplength=400)
        info_label.pack(pady=(0, 20))
        
        # 选项框架
        options_frame = tk.Frame(main_frame, bg='white')
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 选项1：删除分类和所有指令
        self.option1_var = tk.StringVar(value="delete_all")
        option1_frame = tk.Frame(options_frame, bg='white')
        option1_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Radiobutton(option1_frame, text="删除分类及其所有指令", variable=self.option1_var, 
                      value="delete_all", bg='white', font=('Microsoft YaHei UI', 9),
                      command=self.on_option_change).pack(anchor='w')
        
        # 选项2：保留指令到其他分类
        option2_frame = tk.Frame(options_frame, bg='white')
        option2_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Radiobutton(option2_frame, text="保留指令，移动到其他分类：", variable=self.option1_var, 
                      value="move_to_other", bg='white', font=('Microsoft YaHei UI', 9),
                      command=self.on_option_change).pack(anchor='w')
        
        # 目标分类选择
        target_frame = tk.Frame(option2_frame, bg='white')
        target_frame.pack(fill=tk.X, padx=(20, 0), pady=(5, 0))
        
        tk.Label(target_frame, text="目标分类:", bg='white', font=('Microsoft YaHei UI', 9)).pack(side=tk.LEFT)
        
        # 获取其他分类列表 - 只显示实际有指令的分类
        other_categories = []
        for key, name in self.category_names.items():
            if key != self.category:
                # 检查该分类是否实际有指令
                has_instructions = any(inst.get('category', 'default') == key for inst in self.all_instructions)
                if has_instructions:
                    other_categories.append((key, name))
        
        if other_categories:
            self.target_var = tk.StringVar(value=other_categories[0][0])
            self.target_combo = ttk.Combobox(target_frame, textvariable=self.target_var, 
                                           values=[f"{name} ({key})" for key, name in other_categories],
                                           state="readonly", font=('Microsoft YaHei UI', 9), width=25)
            self.target_combo.pack(side=tk.LEFT, padx=(10, 0))
        else:
            tk.Label(target_frame, text="无其他分类可选", bg='white', font=('Microsoft YaHei UI', 9), 
                    fg='gray').pack(side=tk.LEFT, padx=(10, 0))
        
        # 按钮框架
        button_frame = tk.Frame(main_frame, bg='white')
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 确定按钮
        self.ok_btn = self.create_button(button_frame, "确定", self.ok_clicked, 'primary', 'sm')
        self.ok_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 取消按钮
        cancel_btn = self.create_button(button_frame, "取消", self.cancel_clicked, 'ghost', 'sm')
        cancel_btn.pack(side=tk.RIGHT)
        
        # 初始化状态
        self.on_option_change()
    
    def on_option_change(self):
        """选项变化时的处理"""
        if self.option1_var.get() == "move_to_other":
            # 检查是否有其他分类可选
            other_categories = []
            for key, name in self.category_names.items():
                if key != self.category:
                    has_instructions = any(inst.get('category', 'default') == key for inst in self.all_instructions)
                    if has_instructions:
                        other_categories.append((key, name))
            
            if not other_categories:
                messagebox.showerror("错误", "没有其他分类可选，无法移动指令")
                self.option1_var.set("delete_all")
                return
    
    def ok_clicked(self):
        """确定按钮点击"""
        action = self.option1_var.get()
        
        if action == "move_to_other":
            # 检查是否选择了目标分类
            if not hasattr(self, 'target_combo') or not self.target_combo.get():
                messagebox.showerror("错误", "请选择目标分类")
                return
            
            # 获取目标分类键名
            selected_text = self.target_combo.get()
            for key, name in self.category_names.items():
                if key != self.category and f"{name} ({key})" == selected_text:
                    self.target_category = key
                    break
        
        self.result = action
        self.dialog.destroy()
    
    def cancel_clicked(self):
        """取消按钮点击（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()


class ImportOptionsDialog:
    """导入选项对话框"""
    def __init__(self, parent, title):
        self.result = None
        
        # 创建对话框窗口
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # 创建界面
        self.create_widgets()
        
        # 等待对话框关闭
        self.dialog.wait_window()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = tk.Frame(self.dialog, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 标题
        title_label = tk.Label(main_frame, text="选择导入模式", font=('Microsoft YaHei UI', 12, 'bold'), bg='white')
        title_label.pack(pady=(0, 20))
        
        # 说明文本
        info_text = "请选择导入方式：\n• 添加：将新指令添加到现有指令集中\n• 覆盖：替换所有现有指令"
        info_label = tk.Label(main_frame, text=info_text, bg='white', font=('Microsoft YaHei UI', 9), 
                             justify='left', wraplength=350)
        info_label.pack(pady=(0, 20))
        
        # 选项框架
        options_frame = tk.Frame(main_frame, bg='white')
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 选项1：添加模式
        self.option_var = tk.StringVar(value="添加")
        option1_frame = tk.Frame(options_frame, bg='white')
        option1_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.radio1 = tk.Radiobutton(option1_frame, text="添加 - 将新指令添加到现有指令集中", 
                      variable=self.option_var, value="添加", bg='white', 
                      font=('Microsoft YaHei UI', 9), selectcolor='white',
                      activebackground='white', activeforeground='black')
        self.radio1.pack(anchor='w')
        
        # 选项2：覆盖模式
        option2_frame = tk.Frame(options_frame, bg='white')
        option2_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.radio2 = tk.Radiobutton(option2_frame, text="覆盖 - 替换所有现有指令", 
                      variable=self.option_var, value="覆盖", bg='white', 
                      font=('Microsoft YaHei UI', 9), selectcolor='white',
                      activebackground='white', activeforeground='black')
        self.radio2.pack(anchor='w')
        
        # 按钮框架
        button_frame = tk.Frame(main_frame, bg='white')
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # 取消按钮
        cancel_btn = self.create_button(button_frame, "取消", self.cancel_clicked, 'ghost')
        cancel_btn.pack(side=tk.RIGHT)
        
        # 确定按钮
        ok_btn = self.create_button(button_frame, "确定", self.ok_clicked, 'primary')
        ok_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 绑定回车键
        self.dialog.bind('<Return>', lambda e: self.ok_clicked())
        self.dialog.bind('<Escape>', lambda e: self.cancel_clicked())
    
    def ok_clicked(self):
        """确定按钮点击"""
        self.result = self.option_var.get()
        self.dialog.destroy()
    
    def cancel_clicked(self):
        """取消按钮点击（已移除可视入口，保留方法以兼容旧代码）"""
        self.dialog.destroy()

def main():
    """主函数"""
    root = tk.Tk()
    app = InstructionManagerGUI(root)
    
    # 确保窗口正常显示
    try:
        root.deiconify()
        root.state('normal')
        root.lift()
        root.focus_force()
    except Exception as e:
        print(f"窗口初始化异常: {e}")
    
    root.mainloop()

if __name__ == "__main__":
    main()