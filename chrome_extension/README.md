# Chrome元素捕获插件

这是一个Chrome浏览器插件，用于实现网页元素的高亮显示和捕获功能。

## 功能特性

- 🎯 **元素高亮**: 鼠标悬停时高亮显示网页元素
- 📋 **元素捕获**: 捕获元素的详细信息（ID、类名、XPath等）
- 🔗 **HTTP API**: 提供HTTP接口供外部应用程序调用
- 🎨 **可视化界面**: 直观的弹出窗口控制界面

## 安装步骤

### 1. 安装Chrome插件

1. 打开Chrome浏览器
2. 在地址栏输入 `chrome://extensions/`
3. 开启右上角的"开发者模式"
4. 点击"加载已解压的扩展程序"
5. 选择本插件的文件夹（包含manifest.json的文件夹）
6. 插件安装完成后，点击插件图标确认安装成功

### 2. 启动HTTP服务器

```bash
# 进入插件目录
cd chrome_extension

# 启动HTTP服务器
python http_server.py

# 或者指定端口
python http_server.py 8080
```

### 3. 测试连接

打开浏览器访问：http://localhost:8080/status

应该看到类似以下的响应：
```json
{
  "connected": true,
  "highlightMode": false,
  "hasElement": false,
  "timestamp": 1234567890.123
}
```

## 使用方法

### 通过插件界面

1. 点击浏览器工具栏中的插件图标
2. 点击"启动高亮模式"按钮
3. 在网页上移动鼠标，元素会高亮显示
4. 按住Ctrl键并点击元素进行捕获
5. 或点击"捕获当前元素"按钮

### 通过HTTP API

#### 启动高亮模式
```bash
curl -X POST http://localhost:8080/start_highlight
```

#### 停止高亮模式
```bash
curl -X POST http://localhost:8080/stop_highlight
```

#### 捕获元素
```bash
curl -X POST http://localhost:8080/capture
```

#### 检查状态
```bash
curl http://localhost:8080/status
```

## API接口说明

### GET /status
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

### POST /start_highlight
启动元素高亮模式

**响应示例：**
```json
{
  "success": true,
  "message": "高亮模式已启动"
}
```

### POST /stop_highlight
停止元素高亮模式

**响应示例：**
```json
{
  "success": true,
  "message": "高亮模式已停止"
}
```

### POST /capture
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

## 故障排除

### 插件无法加载
- 确保Chrome浏览器版本支持Manifest V3
- 检查manifest.json文件格式是否正确
- 确保所有必需的文件都存在

### HTTP服务器无法启动
- 检查端口8080是否被占用
- 确保Python环境已安装
- 检查防火墙设置

### 无法连接到HTTP服务器
- 确保HTTP服务器正在运行
- 检查端口号是否正确
- 尝试使用不同的端口

### 元素高亮不工作
- 确保插件已正确安装并启用
- 刷新网页后重试
- 检查浏览器控制台是否有错误信息

## 开发说明

### 文件结构
```
chrome_extension/
├── manifest.json          # 插件配置文件
├── background.js          # 后台脚本
├── content.js            # 内容脚本
├── content.css           # 样式文件
├── popup.html            # 弹出窗口HTML
├── popup.js              # 弹出窗口脚本
├── http_server.py        # HTTP服务器
└── README.md             # 说明文档
```

### 修改插件
1. 修改相关文件
2. 在Chrome扩展管理页面点击"重新加载"按钮
3. 刷新目标网页

### 调试
- 打开Chrome开发者工具查看控制台输出
- 使用Chrome扩展的"检查视图"功能调试弹出窗口
- 检查HTTP服务器的控制台输出

## 许可证

MIT License
