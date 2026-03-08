(() => {
  let shouldRestartOnClose = true; // 关闭编辑器后是否自动恢复高亮
  const recaptureBtn = document.getElementById('recaptureBtn');
  const similarBtn = document.getElementById('similarBtn');
  const checkBtn = document.getElementById('checkBtn');
  const closeBtn = document.getElementById('closeBtn');
  const nameInput = document.getElementById('nameInput');
  const selectorInput = document.getElementById('selectorInput');
  const thumb = document.getElementById('thumb');
  const saveContinueBtn = document.getElementById('saveContinueBtn');
  const doneBtn = document.getElementById('doneBtn');
  const msg = document.getElementById('msg');

  // 读取 background 暂存的数据
  chrome.storage.local.get(['pendingCapture'], (res) => {
    const data = res.pendingCapture || {};
    const element = data.element || {};
    const screenshot = data.screenshot || '';

    // 名称：不包含图片等的纯文本
    const nameText = (element.textNoImage || element.innerText || element.textContent || '').trim();
    nameInput.value = nameText.slice(0, 50);
    selectorInput.value = buildPayload(element);
    if (screenshot) thumb.src = screenshot;
  });

  recaptureBtn.addEventListener('click', () => {
    // 功能1：重新捕获 = 清空当前高亮与选择，重新进入高亮
    getTargetTab((tabId, windowId) => {
      if (!tabId) return window.close();
      chrome.tabs.sendMessage(tabId, { action: 'resetAndStart' }, () => {
        chrome.storage.local.remove(['pendingCapture'], () => {
          if (windowId) chrome.windows.update(windowId, { focused: true }, () => window.close());
          else window.close();
        });
      });
    });
  });

  closeBtn.addEventListener('click', () => {
    console.log('[Editor] 关闭按钮被点击');
    // 通知Python主程序关闭指令窗口
    notifyCloseInstruction();
    // 主动停止高亮
    try {
      getTargetTab((tabId) => {
        if (tabId) chrome.tabs.sendMessage(tabId, { action: 'stopHighlight' }, () => {});
      });
      fetch('http://localhost:8080/stop_highlight', { method: 'POST' }).catch(() => {});
    } catch (e) {}
    window.close();
  });

  // 功能3：相似元素/兄弟检测 → 单击即触发
  similarBtn.addEventListener('click', () => collectSiblings());

  checkBtn.addEventListener('click', () => {
    // 功能2：校验元素 = 在页面再次高亮该已捕获元素
    chrome.storage.local.get(['pendingCapture'], (res) => {
      const data = res.pendingCapture || {};
      const element = data.element || {};
      getTargetTab((tabId, windowId) => {
        if (!tabId) return;
        // 闪现 2 次，确保编辑器窗口保持在最前面
        chrome.tabs.sendMessage(tabId, { action: 'highlightElementByInfo', elementInfo: element, flashTimes: 2, flashInterval: 220 }, () => {
          // 短暂激活目标窗口让用户看到闪烁效果
          if (windowId) {
            chrome.windows.update(windowId, { focused: true }, () => {
              // 500ms后将编辑器窗口重新置于最前面
              setTimeout(() => {
                chrome.windows.getCurrent((currentWindow) => {
                  if (currentWindow && currentWindow.id) {
                    chrome.windows.update(currentWindow.id, { focused: true });
                  }
                });
              }, 500);
            });
          }
        });
      });
    });
  });

  // 保存并继续：保存当前元素后继续高亮捕获
  saveContinueBtn.addEventListener('click', () => {
    shouldRestartOnClose = true; // 关闭窗口后自动恢复高亮（beforeunload里兜底）
    save(true);
  });
  doneBtn.addEventListener('click', () => { shouldRestartOnClose = false; save(false, true); });

  function save(keepOpen, closeAndNoRestart) {
    chrome.storage.local.get(['pendingCapture'], (res) => {
      const data = res.pendingCapture || {};
      const element = data.element || {};
      const item = {
        name: nameInput.value || '',
        payload: selectorInput.value || '',
        id: element.id || '',
        className: element.className || '',
        xpath: element.xpath || '',
        cssSelector: element.cssSelector || '',
        savedAt: Date.now()
      };
      chrome.runtime.sendMessage({ action: 'saveCapture', item }, () => {
        // 功能4：写入全局变量（名称=id或自定义；类型=单个或列表；默认值=payload）
        // 变量名称优先级：用户输入的名称 > 元素ID > 标签名 > 自动生成
        let variableName = item.name; // 用户输入的名称
        if (!variableName) {
          if (element.id) {
            variableName = element.id;
          } else if (element.tagName) {
            variableName = element.tagName.toLowerCase();
          } else {
            variableName = `element_${Date.now()}`;
          }
        }
        let type = 'TagName';  // 默认类型
        
        // 根据payload内容确定具体类型
        if (item.payload.startsWith('id:')) {
          type = 'id';
        } else if (item.payload.startsWith('class:')) {
          type = 'class';
        } else if (item.payload.startsWith('TagName:')) {
          type = 'TagName';
        }
        
        // 如果存在 siblingsList 附带列表类型
        if (data.siblings && Array.isArray(data.siblings.list)) {
          if (item.payload.startsWith('id:')) {
            type = 'id列表';
          } else if (item.payload.startsWith('class:')) {
            type = 'class列表';
          } else if (item.payload.startsWith('TagName:')) {
            type = 'TagName列表';
          } else {
            type = '列表';
          }
        }
        // 处理默认值：如果是列表则保存列表，否则保存payload（去除前缀）
        let value;
        if (data.siblings && data.siblings.list) {
          value = data.siblings.list; // 列表类型直接保存数组
        } else {
          // 单个元素，去除payload前缀
          value = item.payload;
          if (value.startsWith('id:') || value.startsWith('class:') || value.startsWith('TagName:')) {
            value = value.split(':', 2)[1] || value; // 去除前缀，保留实际值
          }
        }
        const globalVariable = { name: variableName, type, value };
        console.log('[Editor] 准备保存全局变量:', globalVariable);
        chrome.runtime.sendMessage({ action: 'saveGlobalVariable', variable: globalVariable }, () => {
          // 同时向Python主程序发送全局变量数据（失败也不阻塞）
          try {
            saveGlobalVariableToPython(globalVariable);
          } catch (e) { console.log('发送到Python失败(可忽略):', e); }
          
          // 通知Python主程序关闭指令窗口
          notifyCloseInstruction();
          
          if (closeAndNoRestart) {
            // 关闭后不再恢复高亮，且隐藏任何移动弹窗（当前为独立窗口直接关闭）
            try {
              getTargetTab((tabId) => {
                if (tabId) chrome.tabs.sendMessage(tabId, { action: 'stopHighlight' }, () => {});
              });
              fetch('http://localhost:8080/stop_highlight', { method: 'POST' }).catch(() => {});
            } catch (e) {}
            // 通知主程序置前（多次重试确保成功）
            try {
              console.log('[Editor] 开始通知主程序置前...');
              
              // 立即通知
              fetch('http://localhost:8080/focus_main', { method: 'POST' })
                .then(response => {
                  console.log('[Editor] 主程序置前请求响应:', response.status);
                  return response.json();
                })
                .then(data => {
                  console.log('[Editor] 主程序置前结果:', data);
                })
                .catch(err => {
                  console.log('[Editor] 主程序置前失败:', err);
                });
              
              // 多次重试确保成功
              setTimeout(() => {
                fetch('http://localhost:8080/focus_main', { method: 'POST' }).catch(()=>{});
              }, 100);
              
              setTimeout(() => {
                fetch('http://localhost:8080/focus_main', { method: 'POST' }).catch(()=>{});
              }, 300);
              
              setTimeout(() => {
                fetch('http://localhost:8080/focus_main', { method: 'POST' }).catch(()=>{});
              }, 500);
            } catch (e) {
              console.log('[Editor] 通知主程序置前异常:', e);
            }
            
            // 给主程序足够的时间进行置前操作再关闭编辑器
            setTimeout(() => {
              console.log('[Editor] 关闭编辑器窗口');
              window.close();
            }, 800);
          } else {
            // 保存并继续：恢复页面高亮（双通道触发）后关闭弹窗
            try {
              // 1) 直接向当前标签页发送启动高亮
              getTargetTab((tabId) => {
                if (tabId) chrome.tabs.sendMessage(tabId, { action: 'startHighlight' }, () => {});
              });
              // 2) 通过HTTP让后台轮询触发（兜底）
              fetch('http://localhost:8080/start_highlight', { method: 'POST' }).catch(() => {});
            } catch (e) {}
            // 给消息一丝时间到达再关闭
            setTimeout(() => window.close(), 80);
          }
        });
      });
    });
  }

  function buildPayload(element) {
    if (element.id) return `id:${element.id}`;
    if (element.className) return `class:${element.className}`;
    return `TagName:${element.xpath || ''}`;
  }

  // 功能3：相似元素捕获 → 真正实现
  function collectSiblings() {
    console.log('🎯 [DESKTOP] 开始相似元素捕获流程');
    
    chrome.storage.local.get(['pendingCapture'], (res) => {
      const data = res.pendingCapture || {};
      const firstElement = data.element || {};
      
      console.log('📊 第一个元素数据:', firstElement);
      
      // 检查是否已有第一个元素
      if (!firstElement.xpath && !firstElement.cssSelector) {
        setMsg('❌ 请先捕获一个元素作为参考', false);
        return;
      }
      
      // 提示用户捕获第二个相似元素
      setMsg('✨ 请在页面上Ctrl+点击第二个相似元素...', true);
      
      // 关闭编辑器，启动相似元素捕获模式
      getTargetTab((tabId, windowId) => {
        if (!tabId) {
          setMsg('❌ 无法找到目标页面', false);
          return;
        }
        
        console.log('📤 发送startSimilarCapture消息到tabId:', tabId);
        
        // 发送消息到content script启动相似元素捕获模式
        chrome.tabs.sendMessage(tabId, { 
          action: 'startSimilarCapture', 
          firstElement: firstElement 
        }, (response) => {
          if (chrome.runtime.lastError) {
            console.log('❌ Chrome runtime error:', chrome.runtime.lastError);
            setMsg('❌ 启动相似元素捕获失败', false);
            return;
          }
          
          console.log('✅ 收到content script响应:', response);
          
          if (response && response.success) {
            // 聚焦到目标页面
            if (windowId) {
              chrome.windows.update(windowId, { focused: true }, () => {
                // 短暂延迟后关闭编辑器
                setTimeout(() => window.close(), 200);
              });
            } else {
              setTimeout(() => window.close(), 200);
            }
          } else {
            setMsg('❌ 启动失败: ' + (response?.message || '未知错误'), false);
          }
        });
      });
    });
  }

  function setMsg(text, ok) {
    msg.textContent = text;
    msg.className = 'msg ' + (ok ? 'success' : 'error');
  }

  // 添加ESC键关闭功能
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      console.log('[Editor] ESC键按下，关闭捕获窗口');
      // 通知Python主程序关闭指令窗口
      notifyCloseInstruction();
      // 主动停止高亮
      try {
        getTargetTab((tabId) => {
          if (tabId) chrome.tabs.sendMessage(tabId, { action: 'stopHighlight' }, () => {});
        });
        fetch('http://localhost:8080/stop_highlight', { method: 'POST' }).catch(() => {});
      } catch (e) {}
      window.close();
    }
  });

  // 关闭编辑器时，若未保存，自动恢复页面高亮，便于"重新捕获"
  window.addEventListener('beforeunload', () => {
    // 无论是否保存，都通知Python主程序关闭指令窗口
    notifyCloseInstruction();
    
    if (!shouldRestartOnClose) return;
    getTargetTab((tabId) => {
      if (!tabId) return;
      chrome.tabs.sendMessage(tabId, { action: 'startHighlight' }, () => {});
    });
  });

  function getTargetTab(cb) {
    chrome.storage.local.get(['pendingCapture'], (res) => {
      const p = res.pendingCapture || {};
      const tabId = p.tabId || null;
      const windowId = p.windowId || null;
      if (tabId) return cb(tabId, windowId);
      // 兜底：找最近聚焦的普通窗口的活动标签
      chrome.tabs.query({ active: true, lastFocusedWindow: true }, (tabs) => {
        if (tabs && tabs[0]) cb(tabs[0].id, tabs[0].windowId);
        else cb(null, null);
      });
    });
  }

  function notifyCloseInstruction() {
    // 通知Python主程序关闭指令窗口
    try {
      fetch('http://localhost:8080/close_instruction', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ action: 'close' })
      }).catch(err => {
        // 忽略错误，因为可能HTTP服务器未启动
        console.log('通知关闭指令窗口失败:', err);
      });
    } catch (err) {
      console.log('通知关闭指令窗口异常:', err);
    }
  }

  function saveGlobalVariableToPython(variable) {
    // 向Python主程序发送全局变量数据
    try {
      fetch('http://localhost:8080/save_global_variable', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ variable: variable })
      }).then(response => response.json()).then(data => {
        if (data.success) {
          console.log('全局变量已保存到Python主程序:', variable);
        } else {
          console.log('保存全局变量失败:', data.message);
        }
      }).catch(err => {
        // 忽略错误，因为可能HTTP服务器未启动
        console.log('发送全局变量失败:', err);
      });
    } catch (err) {
      console.log('发送全局变量异常:', err);
    }
  }
})();


