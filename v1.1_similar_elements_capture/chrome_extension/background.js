// 后台脚本 - 处理HTTP API请求
let highlightMode = false;
let currentHighlightedElement = null;
let capturedItems = [];

// 启动HTTP服务器
chrome.runtime.onStartup.addListener(() => {
  startHttpServer();
});

chrome.runtime.onInstalled.addListener(() => {
  startHttpServer();
  // 启动文件监控
  startFileMonitoring();
});
// 点击扩展图标：直接在当前标签页启动高亮
// 强制确保 content.js 已注入到目标标签页
async function ensureContentScript(tabId, tabUrl) {
  try {
    // 跳过不可注入页面
    if (!tabUrl || tabUrl.startsWith('chrome://') || tabUrl.startsWith('chrome-extension://')) {
      console.warn('[Background] 此页面无法注入内容脚本:', tabUrl);
      return false;
    }

    // 先尝试 ping 内容脚本
    const ping = await new Promise((resolve) => {
      try {
        chrome.tabs.sendMessage(tabId, { action: 'ping' }, (resp) => {
          resolve(resp && resp.ok === true);
        });
      } catch (e) {
        resolve(false);
      }
    });

    if (ping) return true;

    // 未响应则尝试注入脚本
    await chrome.scripting.executeScript({
      target: { tabId },
      files: ['content.js']
    });

    // 注入后再次 ping
    const ping2 = await new Promise((resolve) => {
      try {
        chrome.tabs.sendMessage(tabId, { action: 'ping' }, (resp) => {
          resolve(resp && resp.ok === true);
        });
      } catch (e) {
        resolve(false);
      }
    });
    return !!ping2;
  } catch (e) {
    console.error('[Background] ensureContentScript 失败:', e);
    return false;
  }
}

chrome.action.onClicked.addListener(async (tab) => {
  console.log('[Background] 扩展图标被点击', tab);
  if (!tab || !tab.id) {
    console.error('[Background] 无效的标签页信息');
    return;
  }
  const ok = await ensureContentScript(tab.id, tab.url);
  if (!ok) {
    console.error('[Background] 无法在此页面注入内容脚本');
    return;
  }
  try { if (tab.windowId) chrome.windows.update(tab.windowId, { focused: true }, () => {}); } catch (e) {}
  chrome.tabs.sendMessage(tab.id, { action: 'startHighlight' }, (response) => {
    if (chrome.runtime.lastError) {
      console.error('[Background] 发送消息失败:', chrome.runtime.lastError);
    } else {
      console.log('[Background] 收到标签页响应:', response);
    }
  });
  // 同步广播存储信号，作为内容脚本兜底触发
  try { chrome.storage.local.set({ requestedStart: Date.now() }); } catch (e) {}
  // 兜底：同步通知HTTP以触发轮询路径
  try { fetch('http://localhost:8080/start_highlight', { method: 'POST' }).catch(()=>{}); } catch (e) {}
});

function startHttpServer() {
  // 由于Chrome扩展无法直接创建HTTP服务器，我们使用消息传递
  console.log('元素捕获助手插件已启动');
}

function startFileMonitoring() {
  // 极高频率轮询，进一步降低启动高亮的延迟
  setInterval(checkHighlightTrigger, 100); // 100ms 检查一次
  console.log('[Background] 文件监控已启动 (100ms)');
}

async function checkHighlightTrigger() {
  try {
    // 直接向HTTP服务器请求状态
    const response = await fetch('http://localhost:8080/get_highlight_status');
    if (response.ok) {
      const statusData = await response.json();
      
      if (statusData.has_pending_action) {
        console.log('[Background] 检测到高亮触发:', statusData.action);
        console.log('[Background] 完整状态数据:', statusData);
        
        if (statusData.action === 'start') {
          console.log('[Background] 开始处理启动高亮请求...');
          // 启动高亮模式
          chrome.tabs.query({ active: true, currentWindow: true }, async (tabs) => {
            console.log('[Background] 查询到的标签页:', tabs);
            if (tabs && tabs.length > 0 && tabs[0] && tabs[0].id) {
              const tabId = tabs[0].id;
              const tabUrl = tabs[0].url;
              console.log('[Background] 准备向标签页发送启动高亮消息 - ID:', tabId, 'URL:', tabUrl);
              
              // 检查标签页URL是否有效
              if (tabUrl && !tabUrl.startsWith('chrome://') && !tabUrl.startsWith('chrome-extension://')) {
                try { if (tabs[0].windowId) chrome.windows.update(tabs[0].windowId, { focused: true }, () => {}); } catch (e) {}
                const ok = await ensureContentScript(tabId, tabUrl);
                if (!ok) {
                  console.error('[Background] 注入内容脚本失败，无法启动高亮');
                  return;
                }
                chrome.tabs.sendMessage(tabId, { action: 'startHighlight' }, (response) => {
                  if (chrome.runtime.lastError) {
                    console.error('[Background] 发送启动高亮消息失败:', chrome.runtime.lastError.message);
                  } else {
                    console.log('[Background] 已向当前标签页发送启动高亮消息，响应:', response);
                  }
                });
                // 存储信号兜底
                try { chrome.storage.local.set({ requestedStart: Date.now() }); } catch (e) {}
              } else {
                console.warn('[Background] 标签页URL无效，无法发送消息:', tabUrl);
              }
            } else {
              console.error('[Background] 没有找到有效的标签页');
            }
          });
        } else if (statusData.action === 'stop') {
          // 停止高亮模式
          chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
            if (tabs[0] && tabs[0].id) {
              console.log('[Background] 准备向标签页发送停止高亮消息:', tabs[0].id);
              chrome.tabs.sendMessage(tabs[0].id, { action: 'stopHighlight' }, (response) => {
                if (chrome.runtime.lastError) {
                  console.error('[Background] 发送停止高亮消息失败:', chrome.runtime.lastError);
                } else {
                  console.log('[Background] 已向当前标签页发送停止高亮消息，响应:', response);
                }
              });
              // 存储信号兜底
              try { chrome.storage.local.set({ requestedStop: Date.now() }); } catch (e) {}
            }
          });
        }
        
        // 标记为已处理
        fetch('http://localhost:8080/mark_trigger_processed', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ timestamp: statusData.timestamp })
        }).catch(() => {
          // 忽略错误
        });
      }
    }
  } catch (error) {
    // HTTP服务器不可用，正常情况
    console.log('[Background] HTTP服务器不可用:', error.message);
  }
}

// 处理来自content script的消息
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log('收到消息:', request);
  
  switch (request.action) {
    case 'startHighlight':
      highlightMode = true;
      sendResponse({ success: true, message: '高亮模式已启动' });
      break;
      
    case 'stopHighlight':
      highlightMode = false;
      currentHighlightedElement = null;
      sendResponse({ success: true, message: '高亮模式已停止' });
      break;
      
    case 'captureElement':
      if (currentHighlightedElement) {
        sendResponse({ 
          success: true, 
          element: currentHighlightedElement 
        });
      } else {
        sendResponse({ 
          success: false, 
          message: '没有选中的元素' 
        });
      }
      break;
      
    case 'getStatus':
      sendResponse({ 
        success: true, 
        highlightMode: highlightMode,
        hasElement: !!currentHighlightedElement
      });
      break;
      
    case 'setHighlightedElement':
      currentHighlightedElement = request.element;
      sendResponse({ success: true });
      break;

    case 'openEditor':
      try {
        const element = request.element || null;
        // 捕获可见区截图
        chrome.tabs.query({ active: true, lastFocusedWindow: true }, (tabs) => {
          const activeTab = tabs && tabs[0];
          const openPopup = (dataUrl) => {
            chrome.storage.local.set({ pendingCapture: { element, screenshot: dataUrl || '', tabId: activeTab ? activeTab.id : null, windowId: activeTab ? activeTab.windowId : null } }, () => {
              const url = chrome.runtime.getURL('editor.html');
              chrome.windows.create({ url, type: 'popup', width: 760, height: 640, focused: true, top: 100, left: 120 }, (win) => {
                if (win && win.id) {
                  chrome.windows.update(win.id, { focused: true }, () => {
                    // 某些环境下再次聚焦可确保置顶
                  });
                }
                sendResponse({ success: true });
              });
            });
          };
          if (activeTab) {
            // 激活浏览器窗口到最前
            chrome.windows.update(activeTab.windowId, { focused: true }, () => {});
            chrome.tabs.captureVisibleTab(activeTab.windowId, { format: 'png' }, (dataUrl) => {
              openPopup(dataUrl);
            });
          } else {
            openPopup('');
          }
        });
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'captureScreenshot':
      // 从当前活动标签页捕获可见区域截图
      try {
        chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
          if (!tabs || !tabs[0]) {
            sendResponse({ success: false, message: '无法获取活动标签页' });
            return;
          }
          chrome.tabs.captureVisibleTab(tabs[0].windowId, { format: 'png' }, (dataUrl) => {
            if (chrome.runtime.lastError) {
              sendResponse({ success: false, message: chrome.runtime.lastError.message });
            } else {
              sendResponse({ success: true, dataUrl });
            }
          });
        });
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'saveCapture':
      try {
        const item = request.item || {};
        capturedItems.push(item);
        chrome.storage.local.get(['capturedItems'], (res) => {
          const list = Array.isArray(res.capturedItems) ? res.capturedItems : [];
          list.push(item);
          chrome.storage.local.set({ capturedItems: list }, () => {
            sendResponse({ success: true, total: list.length });
          });
        });
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'saveGlobalVariable':
      // 将元素写入全局变量区（命名 -> 类型/默认值）
      try {
        const variable = request.variable;
        chrome.storage.local.get(['globalVariables'], (res) => {
          const vars = res.globalVariables || {};
          vars[variable.name] = { type: variable.type, default: variable.value };
          chrome.storage.local.set({ globalVariables: vars }, () => {
            // 透传到本地HTTP服务器
            try {
              fetch('http://localhost:8080/save_global_variable', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ variable })
              }).then(async (r) => {
                let txt = '';
                try { txt = await r.text(); } catch (e) {}
                console.log('[Background] 转发保存变量到HTTP服务器，状态:', r.status, txt);
              }).catch((e) => {
                console.warn('[Background] 转发保存变量失败(HTTP服务器可能未启动):', e.message);
              });
            } catch (e) {
              console.warn('[Background] 发起保存变量请求异常:', e.message);
            }
            sendResponse({ success: true, variables: vars });
          });
        });
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'getCapturedItems':
      chrome.storage.local.get(['capturedItems'], (res) => {
        sendResponse({ success: true, items: res.capturedItems || [] });
      });
      break;
      
    default:
      sendResponse({ success: false, message: '未知操作' });
  }
  
  return true; // 保持消息通道开放
});

// 模拟HTTP API - 通过消息传递实现
chrome.runtime.onConnect.addListener((port) => {
  if (port.name === 'http-api') {
    port.onMessage.addListener((request) => {
      const { method, path, data } = request;
      
      switch (path) {
        case '/status':
          port.postMessage({
            status: 200,
            data: { 
              connected: true, 
              highlightMode: highlightMode,
              hasElement: !!currentHighlightedElement
            }
          });
          break;
          
        case '/start_highlight':
          highlightMode = true;
          // 在当前活动标签页启动高亮模式
          chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
            if (tabs[0] && tabs[0].id) {
              chrome.tabs.sendMessage(tabs[0].id, { action: 'startHighlight' }, () => {
                console.log('已向当前标签页发送启动高亮消息');
              });
            }
          });
          port.postMessage({
            status: 200,
            data: { success: true, message: '高亮模式已启动' }
          });
          break;
          
        case '/stop_highlight':
          highlightMode = false;
          currentHighlightedElement = null;
          // 在当前活动标签页停止高亮模式
          chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
            if (tabs[0] && tabs[0].id) {
              chrome.tabs.sendMessage(tabs[0].id, { action: 'stopHighlight' }, () => {
                console.log('已向当前标签页发送停止高亮消息');
              });
            }
          });
          port.postMessage({
            status: 200,
            data: { success: true, message: '高亮模式已停止' }
          });
          break;
          
        case '/capture':
          if (currentHighlightedElement) {
            port.postMessage({
              status: 200,
              data: currentHighlightedElement
            });
          } else {
            port.postMessage({
              status: 404,
              data: { error: '没有选中的元素' }
            });
          }
          break;
          
        default:
          port.postMessage({
            status: 404,
            data: { error: '路径不存在' }
          });
      }
    });
  }
});
