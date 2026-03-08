# 代码输入法

一个智能的指令管理和元素捕获工具，集成了桌面GUI应用和Chrome浏览器扩展，提供高效的代码编写和自动化工作流。

## 项目简介

"代码输入法"是一个专为开发者设计的生产力工具，旨在通过指令管理和网页元素捕获来简化重复性工作。项目由两个核心组件构成：
- **指令管理器**：基于Python tkinter的桌面应用，用于管理和快速调用各类指令
- **Chrome元素捕获插件**：浏览器扩展，用于可视化的网页元素捕获

## 功能特性

### 🖥️ 指令管理器

#### 核心功能
- **指令管理**：添加、编辑、删除和分类指令
- **智能搜索**：实时搜索，支持模糊匹配和1-5数字键快速选择
- **一键复制**：点击指令即可复制内容到剪贴板
- **分类树形**：清晰的多层级分类视图，支持自定义分类

#### 界面特性
- **Windows风格**：仿Windows资源管理器的界面设计
- **极简模式**：380×75像素的超紧凑界面
- **窗口置顶**：支持窗口始终置顶显示
- **多视图模式**：可隐藏指令列表、分类树，灵活切换
- **响应式布局**：自适应窗口大小调整

#### 元素捕获集成
- **浏览器集成**：通过Chrome插件捕获网页元素
- **自动置顶**：元素捕获完成后主窗口自动置顶
- **信息编辑**：可视化编辑器编辑捕获的元素信息

### 🌐 Chrome元素捕获插件

#### 核心功能
- **元素高亮**：鼠标悬停时高亮显示网页元素
- **元素捕获**：捕获元素的详细属性（ID、类名、XPath等）
- **HTTP API**：提供RESTful API供外部程序调用
- **可视化编辑**：直观的弹出窗口编辑捕获信息

#### 交互方式
- **键盘快捷键**：Ctrl+点击快速捕获
- **插件界面**：点击插件图标控制
- **HTTP接口**：通过API远程控制

## 项目结构

```
代码输入法/
├── v1.1_similar_elements_capture/    # 指令管理器主程序
│   ├── instruction_manager_gui.py    # 主程序入口（~251KB）
│   ├── instructions.json            # 指令数据存储
│   ├── global_variables.json        # 全局变量配置
│   ├── ui_settings.json             # UI设置
│   ├── requirements.txt             # Python依赖
│   ├── 启动指令管理器.bat           # Windows启动脚本
│   └── README.md                     # 子项目说明
│
├── chrome_extension/                 # Chrome扩展插件
│   ├── manifest.json                # 扩展配置
│   ├── background.js                # 后台服务
│   ├── content.js                   # 内容脚本（~33KB）
│   ├── content.css                  # 样式文件
│   ├── editor.html                  # 元素编辑器界面
│   ├── editor.js                    # 编辑器逻辑（~15KB）
│   ├── http_server.py               # HTTP服务器（~15KB）
│   ├── start_server.bat             # 服务器启动脚本
│   └── README.md                     # 子项目说明
│
├── global_variables.json             # 项目全局变量
├── instructions.json                # 指令模板库
└── app.log                           # 应用日志
```

## 安装部署

### 系统要求

- **操作系统**：Windows 10/11
- **Python版本**：Python 3.6 或更高版本
- **浏览器**：Chrome 90 或更高版本

### 步骤1：安装Python依赖

```bash
# 进入项目根目录
cd d:/UGit/代码输入法

# 安装Python依赖
pip install -r v1.1_similar_elements_capture/requirements.txt
```

依赖列表：
- `pyperclip>=1.8.2` - 剪贴板操作
- `pandas>=1.3.0` - 数据处理
- `openpyxl>=3.0.0` - Excel文件支持
- `websocket-client>=1.0.0` - WebSocket通信
- `requests>=2.25.0` - HTTP请求

### 步骤2：安装Chrome扩展

1. 打开Chrome浏览器，在地址栏输入 `chrome://extensions/`
2. 开启右上角的"开发者模式"开关
3. 点击"加载已解压的扩展程序"
4. 选择项目中的 `chrome_extension` 文件夹
5. 确认扩展图标出现在浏览器工具栏

### 步骤3：启动服务

#### 启动指令管理器
```bash
# 方法1：双击运行批处理文件
双击 v1.1_similar_elements_capture/启动指令管理器.bat

# 方法2：命令行运行
cd v1.1_similar_elements_capture
python instruction_manager_gui.py
```

#### 启动HTTP服务器（可选）
```bash
# 方法1：双击运行批处理文件
双击 chrome_extension/start_server.bat

# 方法2：命令行运行
cd chrome_extension
python http_server.py

# 方法3：指定端口
python http_server.py 8080
```

## 使用指南

### 指令管理器使用

#### 基本操作

1. **添加指令**
   - 点击右侧"+ 添加"按钮
   - 填写标题、内容和分类
   - 点击"确定"保存

2. **编辑指令**
   - 选中指令后点击"编辑"按钮
   - 修改内容后保存

3. **删除指令**
   - 选中指令后点击"删除"按钮
   - 确认删除

4. **复制指令**
   - 直接点击指令项即可复制内容到剪贴板

#### 搜索技巧

1. 在搜索框输入关键词进行实时搜索
2. 使用数字键 `1-5` 快速选择搜索结果
3. 使用上下方向键在结果中导航
4. 按回车键选择当前高亮的项

#### 界面控制

- **置顶**：使窗口保持在最前面
- **隐藏指令**：隐藏右侧指令列表
- **隐藏列表**：隐藏左侧分类树
- **极简模式**：同时隐藏指令和列表，进入极简界面

#### 分类管理

- 双击分类名称可以重命名分类
- 添加指令时自动归类到当前选中的分类
- 默认分类：AI、网页自动化、自动化、分析处理、媒体处理、其他

### Chrome扩展使用

#### 通过插件界面

1. 点击浏览器工具栏中的"元素捕获助手"图标
2. 点击"启动高亮模式"按钮
3. 在网页上移动鼠标，元素会高亮显示
4. 按住 `Ctrl` 键并点击目标元素进行捕获
5. 在弹出的编辑器中编辑元素信息
6. 点击"完成"按钮，主窗口自动置顶

#### 通过HTTP API

**检查状态**
```bash
curl http://localhost:8080/status
```

**启动高亮模式**
```bash
curl -X POST http://localhost:8080/start_highlight
```

**停止高亮模式**
```bash
curl -X POST http://localhost:8080/stop_highlight
```

**捕获元素**
```bash
curl -X POST http://localhost:8080/capture
```

### 集成工作流示例

1. **启动应用**
   ```bash
   # 终端1：启动指令管理器
   cd v1.1_similar_elements_capture
   python instruction_manager_gui.py

   # 终端2：启动HTTP服务器
   cd chrome_extension
   python http_server.py
   ```

2. **捕获网页元素**
   - 在Chrome中打开目标网页
   - 点击扩展图标启动高亮模式
   - Ctrl+点击要捕获的元素

3. **编辑和使用**
   - 在编辑器中确认元素信息
   - 点击"完成"，主窗口自动置顶
   - 使用捕获的元素信息创建或编辑指令

## API文档

### HTTP接口

#### GET /status
检查服务器状态和当前模式

**响应示例：**
```json
{
  "connected": true,
  "highlightMode": true,
  "hasElement": true,
  "timestamp": 1234567890.123
}
```

#### POST /start_highlight
启动元素高亮模式

**响应示例：**
```json
{
  "success": true,
  "message": "高亮模式已启动"
}
```

#### POST /stop_highlight
停止元素高亮模式

**响应示例：**
```json
{
  "success": true,
  "message": "高亮模式已停止"
}
```

#### POST /capture
捕获当前高亮的元素

**响应示例：**
```json
{
  "id": "submit-button",
  "tagName": "button",
  "className": "btn btn-primary",
  "textContent": "提交",
  "innerText": "提交",
  "xpath": "//button[@id='submit-button']",
  "cssSelector": "#submit-button",
  "position": {
    "x": 100,
    "y": 200,
    "width": 80,
    "height": 32
  },
  "attributes": {
    "id": "submit-button",
    "class": "btn btn-primary",
    "type": "submit"
  }
}
```

## 配置说明

### 指令分类配置

在 `instructions.json` 中预定义的指令类别：

- **ai** - AI相关指令
- **web** - 网页开发指令
- **automation** - 自动化脚本
- **analysis** - 数据分析处理
- **media** - 媒体处理
- **default** - 默认分类

### 全局变量配置

在 `global_variables.json` 中配置项目全局变量：

```json
[
  {
    "name": "用户名",
    "direction": "输入",
    "type": "字符串",
    "default": "admin",
    "description": "当前用户名"
  },
  {
    "name": "系统路径",
    "direction": "输入",
    "type": "字符串",
    "default": "C:\\Windows",
    "description": "系统目录路径"
  }
]
```

### UI设置配置

在 `ui_settings.json` 中配置界面参数：

```json
{
  "theme": "light",
  "fontSize": 12,
  "windowSize": {
    "width": 800,
    "height": 600
  }
}
```

## 故障排除

### 指令管理器问题

**程序无法启动**
- 检查Python版本是否为3.6+
- 确认所有依赖已安装：`pip install -r requirements.txt`
- 检查端口8080是否被占用

**剪贴板功能不工作**
- 确认pyperclip库已正确安装
- 检查是否有其他剪贴板管理器冲突

**窗口置顶失败**
- 在Windows上可能需要管理员权限
- 尝试手动点击窗口获取焦点

### Chrome扩展问题

**扩展无法加载**
- 确认Chrome版本支持Manifest V3
- 检查manifest.json文件格式
- 确认所有必需文件都存在

**元素高亮不工作**
- 确保扩展已启用
- 刷新网页后重试
- 检查浏览器控制台错误信息

**HTTP服务器连接失败**
- 确认服务器正在运行
- 检查防火墙设置
- 尝试使用不同端口

## 版本历史

### v1.1 (当前版本)

#### 新增功能
- Chrome元素捕获插件集成
- HTTP API接口支持
- 元素捕获后主窗口自动置顶
- 可视化元素编辑器

#### 改进优化
- 极简模式界面优化
- 搜索性能提升
- 跨平台兼容性增强

### v1.0

#### 初始功能
- 基础指令管理功能
- 分类树形视图
- 实时搜索功能
- 窗口置顶支持
- 极简模式界面

## 技术栈

### 指令管理器
- **语言**：Python 3.6+
- **UI框架**：tkinter
- **数据处理**：pandas, openpyxl
- **网络通信**：requests, websocket-client
- **剪贴板**：pyperclip

### Chrome扩展
- **Manifest版本**：V3
- **内容脚本**：JavaScript ES6+
- **HTTP服务器**：Python Flask
- **样式**：CSS3

## 开发说明

### 本地开发

1. **克隆项目**
   ```bash
   git clone <repository_url>
   cd 代码输入法
   ```

2. **安装开发依赖**
   ```bash
   pip install -r v1.1_similar_elements_capture/requirements.txt
   ```

3. **启动开发环境**
   ```bash
   # 启动指令管理器
   cd v1.1_similar_elements_capture
   python instruction_manager_gui.py

   # 启动HTTP服务器（新终端）
   cd chrome_extension
   python http_server.py
   ```

### 修改扩展

1. 编辑 `chrome_extension/` 目录下的相关文件
2. 在Chrome扩展管理页面点击"重新加载"按钮
3. 刷新目标网页

### 调试

- 打开Chrome开发者工具查看控制台输出
- 使用Chrome扩展的"检查视图"功能调试弹出窗口
- 查看 `app.log` 日志文件了解程序运行状态

## 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目为定制开发版本，仅供指定用户使用。

## 联系方式

如有问题或建议，请通过以下方式联系：

- 项目维护者：[待填写]
- 电子邮件：[待填写]
- 问题反馈：[项目Issues页面]

## 常见问题

**Q: 支持哪些操作系统？**
A: 目前主要支持 Windows 10/11，计划未来支持 macOS 和 Linux。

**Q: 可以自定义快捷键吗？**
A: 当前版本支持1-5数字键快速选择，自定义快捷键功能在计划中。

**Q: 数据备份在哪里？**
A: 指令数据存储在 `instructions.json` 文件中，建议定期备份此文件。

**Q: 是否支持多语言？**
A: 当前版本仅支持中文，多语言支持在开发计划中。

**Q: 可以导出指令数据吗？**
A: 可以通过复制 `instructions.json` 文件来备份和导出数据，Excel导出功能在开发中。

---

**最后更新**：2026年3月8日
**版本**：v1.1
