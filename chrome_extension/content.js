// 内容脚本 - 处理页面元素高亮和捕获
let highlightMode = false;
let highlightedElement = null;
let highlightOverlay = null;
let highlightLabel = null;

// 监听来自background script和popup的消息
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log('[Content] 收到消息:', request);
  console.log('[Content] 消息发送者:', sender);
  console.log('[Content] 当前页面URL:', window.location.href);
  
  switch (request.action) {
    case 'ping':
      // 供后台确认内容脚本是否已注入
      sendResponse({ ok: true });
      break;
    case 'startHighlight':
      console.log('[Content] 开始启动高亮模式');
      try {
        startHighlightMode();
        console.log('[Content] 高亮模式启动完成');
        sendResponse({ success: true, message: '高亮模式已启动' });
      } catch (error) {
        console.error('[Content] 启动高亮模式失败:', error);
        sendResponse({ success: false, error: error.message });
      }
      break;
    
    case 'resetAndStart':
      try { stopHighlightMode(); } catch (e) {}
      startHighlightMode();
      sendResponse({ success: true });
      break;
      
    case 'stopHighlight':
      stopHighlightMode();
      sendResponse({ success: true });
      break;
      
    case 'captureElement':
      const element = captureCurrentElement();
      sendResponse({ success: true, element: element });
      break;

    case 'highlightElementByInfo':
      try {
        const target = getElementByInfo(request.elementInfo);
        if (target) {
          const times = Number(request.flashTimes || 0);
          if (times > 0) {
            flashHighlight(target, times, Number(request.flashInterval || 250));
          } else {
            const rect = target.getBoundingClientRect();
            if (!highlightOverlay) {
              highlightOverlay = createHighlightOverlay(target);
              document.body.appendChild(highlightOverlay);
            } else {
              updateOverlayRect(highlightOverlay, rect);
            }
            if (!highlightLabel) {
              highlightLabel = createCaptureTypeLabel(target, highlightOverlay);
              document.body.appendChild(highlightLabel);
            } else {
              updateCaptureTypeLabel(highlightLabel, target);
            }
          }
          sendResponse({ success: true });
        } else {
          sendResponse({ success: false, message: '未找到元素' });
        }
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'startSimilarCapture':
      console.log('[Content-Desktop] 🚀 收到相似元素捕获请求');
      try {
        window.firstElement = request.firstElement;
        window.similarCaptureMode = true;
        
        console.log('[Content-Desktop] 📊 第一个元素信息:', window.firstElement);
        
        // 启动正常的高亮模式，让用户Ctrl+点击捕获第二个元素
        startHighlightMode();
        
        // 添加页面提示
        showSimilarCaptureHint();
        
        console.log('[Content-Desktop] ✅ 相似元素捕获模式已启动');
        sendResponse({ success: true, message: '相似元素捕获模式已启动' });
      } catch (e) {
        console.log('[Content-Desktop] ❌ 启动相似元素捕获失败:', e);
        sendResponse({ success: false, message: String(e) });
      }
      break;

    case 'collectSiblings':
      try {
        const base = getElementByInfo(request.elementInfo);
        if (!base || !base.parentElement) {
          sendResponse({ success: false, message: '找不到兄弟元素' });
          break;
        }
        const siblings = Array.from(base.parentElement.children).filter(n => n.nodeType === 1);
        if (siblings.length <= 1) {
          sendResponse({ success: false, message: '没有兄弟元素' });
          break;
        }
        const allIds = siblings.every(el => el.id);
        const allClasses = !allIds && siblings.every(el => (el.className && String(el.className).trim().length > 0));
        let type = allIds ? 'id列表' : (allClasses ? 'class列表' : 'TagName列表');
        const list = siblings.map(el => {
          if (allIds) return el.id;
          if (allClasses) return String(el.className);
          // XPath
          return getValidatedXPath(el);
        });
        sendResponse({ success: true, list, type });
      } catch (e) {
        sendResponse({ success: false, message: String(e) });
      }
      break;
  }
  
  return true; // 保持消息通道开放
});

// 兜底：监听 storage 信号，触发/停止高亮
try {
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== 'local') return;
    if (changes.requestedStart) {
      try { startHighlightMode(); } catch (e) {}
    }
    if (changes.requestedStop) {
      try { stopHighlightMode(); } catch (e) {}
    }
  });
} catch (e) {}

function startHighlightMode() {
  console.log('[Content] startHighlightMode 被调用, 当前状态:', highlightMode);
  if (highlightMode) {
    console.log('[Content] 高亮模式已经在运行');
    return;
  }
  
  highlightMode = true;
  document.addEventListener('mouseover', handleMouseOver, true);
  document.addEventListener('mouseout', handleMouseOut, true);
  document.addEventListener('click', handleClick, true);
  document.addEventListener('keydown', handleKeyDown, true);
  try { document.documentElement.setAttribute('data-highlight-ready', '1'); } catch (e) {}
  console.log('[Content] 元素高亮模式已启动，事件监听器已添加');
}

function stopHighlightMode() {
  if (!highlightMode) {
    console.log('高亮模式未运行');
    return;
  }
  
  highlightMode = false;
  document.removeEventListener('mouseover', handleMouseOver, true);
  document.removeEventListener('mouseout', handleMouseOut, true);
  document.removeEventListener('click', handleClick, true);
  document.removeEventListener('keydown', handleKeyDown, true);
  
  if (highlightOverlay) {
    highlightOverlay.remove();
    highlightOverlay = null;
  }
  if (highlightLabel) {
    highlightLabel.remove();
    highlightLabel = null;
  }
  
  highlightedElement = null;
  console.log('元素高亮模式已停止');
}

function handleKeyDown(event) {
  if (!highlightMode) return;
  
  // ESC键退出高亮模式
  if (event.key === 'Escape') {
    console.log('ESC键按下，退出高亮模式');
    stopHighlightMode();
    
    // 通知background script
    chrome.runtime.sendMessage({
      action: 'stopHighlight'
    });
  }
}

function handleMouseOver(event) {
  if (!highlightMode) return;
  
  const element = event.target;
  if (element === document.body || element === document.documentElement) return;
  
  // 存储当前高亮的元素
  highlightedElement = element;
  const rect = element.getBoundingClientRect();
  
  // 覆盖层：不存在则创建，存在则更新位置尺寸（避免闪烁）
  if (!highlightOverlay) {
    highlightOverlay = createHighlightOverlay(element);
    document.body.appendChild(highlightOverlay);
  } else {
    updateOverlayRect(highlightOverlay, rect);
  }
  
  // 标签：不存在则创建，存在则更新内容与位置
  const labelText = getCaptureType(element);
  if (!highlightLabel) {
    highlightLabel = createCaptureTypeLabel(element, highlightOverlay);
    document.body.appendChild(highlightLabel);
  } else {
    updateCaptureTypeLabel(highlightLabel, element);
  }
  
  // 通知background script
  chrome.runtime.sendMessage({
    action: 'setHighlightedElement',
    element: getElementInfo(element)
  });
}

function handleMouseOut(event) {
  // 为了保证“鼠标在哪就一直高亮显示”，这里不移除覆盖层和标签。
  // 当鼠标移动到下一个元素时，handleMouseOver 会更新位置与内容；
  // 当用户按 ESC 或停止高亮模式时统一清理。
  return;
}

function handleClick(event) {
  if (!highlightMode) return;
  
  console.log('点击事件:', event.target.tagName, event.ctrlKey, '相似元素模式:', window.similarCaptureMode);
  
  // 检查是否按下了Ctrl键
  if (event.ctrlKey) {
    event.preventDefault();
    event.stopPropagation();
    
    const element = event.target;
    const elementInfo = getElementInfo(element);
    
    // 如果处于相似元素捕获模式
    if (window.similarCaptureMode) {
      console.log('[Content-Desktop] 捕获到第二个相似元素，开始分析');
      console.log('[Content-Desktop] 第一个元素:', window.firstElement);
      console.log('[Content-Desktop] 第二个元素:', elementInfo);
      
      // 分析两个元素的共同特征
      const analysis = analyzeSimilarElements(window.firstElement, elementInfo);
      console.log('[Content-Desktop] 分析结果:', analysis);
      
      if (analysis.success) {
        // 使用生成的选择器查找所有相似元素
        const allSimilarElements = findAllSimilarElements(analysis);
        
        console.log('[Content-Desktop] 找到', allSimilarElements.length, '个相似元素');
        
        // 高亮显示所有找到的相似元素
        highlightAllSimilarElements(allSimilarElements);
        
        // 创建结果弹窗
        showSimilarElementsResult(analysis, allSimilarElements);
      } else {
        console.log('[Content-Desktop] 分析失败原因:', analysis.reason);
        alert(`无法找到这两个元素的共同特征: ${analysis.reason}\n请选择更相似的元素`);
      }
      
      // 退出相似捕获模式
      exitSimilarCaptureMode();
      return;
    }
    
    // 正常的元素捕获流程
    const payload = buildCapturePayload(elementInfo);
    
    console.log('捕获元素:', elementInfo);
    
    // 通知background script捕获元素
    chrome.runtime.sendMessage({
      action: 'captureElement',
      element: elementInfo
    });
    
    // 复制到剪贴板
    copyTextToClipboard(payload);
    console.log('元素已捕获并复制到剪贴板:', payload);
    
    // 打开独立窗口编辑器，并退出高亮
    chrome.runtime.sendMessage({ action: 'openEditor', element: elementInfo }, () => {});
    stopHighlightMode();
  }
}

function createHighlightOverlay(element) {
  const rect = element.getBoundingClientRect();
  const overlay = document.createElement('div');
  
  console.log('创建高亮覆盖层:', rect);
  
  // 捕获/悬停时红色高亮框
  overlay.style.cssText = `
    position: fixed !important;
    top: ${rect.top}px !important;
    left: ${rect.left}px !important;
    width: ${rect.width}px !important;
    height: ${rect.height}px !important;
    border: 1px solid #ff4d4f !important;
    background-color: rgba(255, 77, 79, 0.12) !important;
    pointer-events: none !important;
    z-index: 999999 !important;
    box-sizing: border-box !important;
    transition: all 0.1s ease !important;
  `;
  
  // 添加CSS样式
  if (!document.getElementById('highlight-styles')) {
    const style = document.createElement('style');
    style.id = 'highlight-styles';
    style.textContent = `
      .element-highlight-overlay {
        position: fixed !important;
        border: 1px solid #ff4d4f !important;
        background-color: rgba(255, 77, 79, 0.12) !important;
        pointer-events: none !important;
        z-index: 999999 !important;
        box-sizing: border-box !important;
        transition: all 0.1s ease !important;
      }
      .element-capture-label {
        position: fixed !important;
        background: #ff4d4f !important;
        color: #fff !important;
        font-size: 12px !important;
        line-height: 1 !important;
        padding: 6px 8px !important;
        border-radius: 4px !important;
        z-index: 1000000 !important;
        pointer-events: none !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.2) !important;
        white-space: nowrap !important;
      }
    `;
    document.head.appendChild(style);
  }
  
  overlay.className = 'element-highlight-overlay';
  return overlay;
}

function updateOverlayRect(overlay, rect) {
  overlay.style.top = `${rect.top}px`;
  overlay.style.left = `${rect.left}px`;
  overlay.style.width = `${rect.width}px`;
  overlay.style.height = `${rect.height}px`;
}

function createCaptureTypeLabel(element, overlay) {
  const rect = element.getBoundingClientRect();
  const label = document.createElement('div');
  label.className = 'element-capture-label';
  label.textContent = getCaptureType(element);
  label.style.top = `${rect.top - 26}px`;
  label.style.left = `${rect.left}px`;
  return label;
}

function updateCaptureTypeLabel(label, element) {
  const rect = element.getBoundingClientRect();
  label.textContent = getCaptureType(element);
  label.style.top = `${rect.top - 26}px`;
  label.style.left = `${rect.left}px`;
}

function flashHighlight(element, times, interval) {
  const rect = element.getBoundingClientRect();
  if (!highlightOverlay) {
    highlightOverlay = createHighlightOverlay(element);
    document.body.appendChild(highlightOverlay);
  } else {
    updateOverlayRect(highlightOverlay, rect);
  }
  if (!highlightLabel) {
    highlightLabel = createCaptureTypeLabel(element, highlightOverlay);
    document.body.appendChild(highlightLabel);
  } else {
    updateCaptureTypeLabel(highlightLabel, element);
  }
  let count = 0;
  const toggle = () => {
    if (!highlightOverlay) return;
    const visible = highlightOverlay.style.opacity !== '0';
    highlightOverlay.style.opacity = visible ? '0' : '1';
    if (highlightLabel) highlightLabel.style.opacity = visible ? '0' : '1';
    count++;
    if (count < times * 2) setTimeout(toggle, interval);
    else {
      // 结束后复原为可见
      if (highlightOverlay) highlightOverlay.style.opacity = '1';
      if (highlightLabel) highlightLabel.style.opacity = '1';
    }
  };
  toggle();
}

function buildCapturePayload(elementInfo) {
  if (elementInfo.id) return `id:${elementInfo.id}`;
  if (elementInfo.className) return `class:${elementInfo.className}`;
  // 使用完整XPath路径作为 TagName 定位
  return `TagName:${elementInfo.xpath}`;
}

// 页面内模态编辑器已由独立窗口 editor.html/editor.js 替代。

function createBtn(text) {
  const b = document.createElement('button');
  b.className = 'capture-btn';
  b.textContent = text;
  return b;
}

function createPrimaryBtn(text) {
  const b = document.createElement('button');
  b.className = 'capture-btn primary';
  b.textContent = text;
  return b;
}

function highlightSimilarElements(elementInfo) {
  const baseEl = getElementByInfo(elementInfo);
  if (!baseEl) return;
  let list = [];
  if (elementInfo.className) {
    const classes = elementInfo.className.trim().split(/\s+/).filter(Boolean);
    const selector = '.' + classes.join('.');
    list = Array.from(document.querySelectorAll(selector));
  } else if (elementInfo.tagName) {
    list = Array.from(document.getElementsByTagName(elementInfo.tagName));
  }
  if (!list.length) list = [baseEl];
  showTempOverlays(list);
}

function showTempOverlays(elements) {
  const nodes = [];
  elements.forEach((el) => {
    const r = el.getBoundingClientRect();
    const o = document.createElement('div');
    o.className = 'element-highlight-overlay';
    updateOverlayRect(o, r);
    o.style.border = '1px dashed #ff4d4f';
    document.body.appendChild(o);
    nodes.push(o);
  });
  setTimeout(() => nodes.forEach((n) => n.remove()), 1200);
}

function getElementByInfo(info) {
  if (info.id) return document.getElementById(info.id);
  if (info.cssSelector) {
    try { return document.querySelector(info.cssSelector); } catch(e) {}
  }
  if (info.xpath) {
    try {
      const xp = document.evaluate(info.xpath, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null);
      return xp.singleNodeValue;
    } catch(e) {}
  }
  return null;
}

function getCaptureType(element) {
  const tag = element.tagName.toLowerCase();
  if (tag === 'img') return '图像';
  if (tag === 'a') return '链接';
  if (tag === 'button') return '按钮';
  if (tag === 'input') {
    const type = (element.getAttribute('type') || '').toLowerCase();
    if (['button', 'submit', 'reset'].includes(type)) return '按钮';
    return '输入';
  }
  if (tag === 'textarea' || tag === 'select') return '输入';
  return '元素';
}

function copyTextToClipboard(text) {
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(text);
    } else {
      const temp = document.createElement('textarea');
      temp.value = text;
      document.body.appendChild(temp);
      temp.select();
      document.execCommand('copy');
      temp.remove();
    }
  } catch (e) {
    console.warn('复制到剪贴板失败:', e);
  }
}

function getElementInfo(element) {
  const rect = element.getBoundingClientRect();
  
  return {
    id: element.id || '',
    tagName: element.tagName.toLowerCase(),
    className: element.className || '',
    textContent: element.textContent ? element.textContent.trim().substring(0, 100) : '',
    innerText: element.innerText ? element.innerText.trim().substring(0, 100) : '',
    textNoImage: getTextWithoutImages(element).substring(0, 100),
    xpath: getValidatedXPath(element),
    cssSelector: getCSSSelector(element),
    position: {
      x: rect.left + window.scrollX,
      y: rect.top + window.scrollY,
      width: rect.width,
      height: rect.height
    },
    attributes: getElementAttributes(element)
  };
}

function getTextWithoutImages(element) {
  try {
    // 克隆元素，移除图片相关元素和图标字体
    const clone = element.cloneNode(true);
    
    // 移除图片相关元素
    const mediaElements = clone.querySelectorAll('img,svg,canvas,video,picture,source,iframe,embed,object');
    mediaElements.forEach(el => el.remove());
    
    // 移除图标字体和装饰性元素
    const iconElements = clone.querySelectorAll('i[class*="icon"],i[class*="fa-"],span[class*="icon"],span[class*="fa-"],[class*="emoji"],[aria-hidden="true"]');
    iconElements.forEach(el => el.remove());
    
    // 移除可能包含图标的元素
    const allElements = clone.querySelectorAll('*');
    allElements.forEach(el => {
      const text = el.textContent || '';
      
      // 移除只包含表情符号或特殊字符的元素（扩大范围）
      if (text.length <= 3 && /[\u{1F000}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{1F300}-\u{1F5FF}\u{1F600}-\u{1F64F}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}]/u.test(text)) {
        el.remove();
        return;
      }
      
      // 移除常见图标字体类名的元素
      if (el.className && /\b(icon|fa-|glyphicon|material-icons|iconfont)\b/i.test(el.className)) {
        el.remove();
        return;
      }
      
      // 移除看起来像图标的单字符或短文本
      if (text.length === 1) {
        // Unicode 符号范围
        const isSymbol = /[\u2000-\u206F\u2070-\u209F\u20A0-\u20CF\u2100-\u214F\u2150-\u218F\u2190-\u21FF\u2200-\u22FF\u2300-\u23FF\u2400-\u243F\u2440-\u245F\u2460-\u24FF\u2500-\u257F\u2580-\u259F\u25A0-\u25FF\u2600-\u26FF\u2700-\u27BF]/.test(text);
        if (isSymbol) {
          el.remove();
          return;
        }
      }
      
      // 移除伪元素生成的内容（通过CSS content属性）
      const computedStyle = window.getComputedStyle(el, '::before');
      if (computedStyle && computedStyle.content && computedStyle.content !== 'none' && computedStyle.content !== '""') {
        el.remove();
        return;
      }
    });
    
    // 获取清理后的文本并进一步清理
    let text = clone.textContent || clone.innerText || '';
    
    // 移除所有 Unicode 表情符号和符号字符
    text = text.replace(/[\u{1F000}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{1F300}-\u{1F5FF}\u{1F600}-\u{1F64F}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}]/gu, '');
    
    // 移除其他常见符号
    text = text.replace(/[\u2000-\u206F\u2070-\u209F\u20A0-\u20CF\u2100-\u214F\u2150-\u218F\u2190-\u21FF\u2200-\u22FF\u2300-\u23FF\u2400-\u243F\u2440-\u245F\u2460-\u24FF\u2500-\u257F\u2580-\u259F\u25A0-\u25FF\u2600-\u26FF\u2700-\u27BF]/g, '');
    
    return text.replace(/\s+/g, ' ').trim();
  } catch (e) {
    // 兜底：至少移除明显的表情符号
    let text = (element.innerText || element.textContent || '').replace(/\s+/g, ' ').trim();
    text = text.replace(/[\u{1F000}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu, '');
    return text.trim();
  }
}

function getXPath(element) {
  if (!element || element.nodeType !== Node.ELEMENT_NODE) {
    return '';
  }
  
  // 如果有ID，直接使用ID定位
  if (element.id) {
    return `//*[@id="${element.id}"]`;
  }
  
  // 如果是body元素
  if (element === document.body) {
    return '/html/body';
  }
  
  const path = [];
  let current = element;
  
  while (current && current.nodeType === Node.ELEMENT_NODE && current !== document.documentElement) {
    let tagName = current.nodeName.toLowerCase();
    
    if (current.id) {
      // 如果当前元素有ID，使用ID并停止
      path.unshift(`${tagName}[@id="${current.id}"]`);
      break;
    } else {
      // 计算同名标签的位置
      let index = 1;
      let sibling = current.previousElementSibling;
      
      while (sibling) {
        if (sibling.nodeName.toLowerCase() === tagName) {
          index++;
        }
        sibling = sibling.previousElementSibling;
      }
      
      // 检查是否有后续同名兄弟元素
      let hasFollowingSiblings = false;
      sibling = current.nextElementSibling;
      while (sibling) {
        if (sibling.nodeName.toLowerCase() === tagName) {
          hasFollowingSiblings = true;
          break;
        }
        sibling = sibling.nextElementSibling;
      }
      
      // 如果有多个同名兄弟元素或者索引大于1，添加索引
      if (index > 1 || hasFollowingSiblings) {
        path.unshift(`${tagName}[${index}]`);
      } else {
        path.unshift(tagName);
      }
    }
    
    current = current.parentElement;
  }
  
  // 确保路径以html开头
  if (path.length === 0 || !path[0].startsWith('html')) {
    path.unshift('html');
  }
  
  return '/' + path.join('/');
}

// 验证XPath是否有效
function validateXPath(xpath, element) {
  try {
    const result = document.evaluate(xpath, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null);
    return result.singleNodeValue === element;
  } catch (e) {
    console.log('[Content] XPath验证失败:', xpath, e);
    return false;
  }
}

// 生成并验证XPath
function getValidatedXPath(element) {
  let xpath = getXPath(element);
  
  // 验证XPath是否正确
  if (!validateXPath(xpath, element)) {
    console.log('[Content] XPath验证失败，尝试使用绝对路径:', xpath);
    
    // 生成绝对路径作为备选
    const absolutePath = [];
    let current = element;
    
    while (current && current.nodeType === Node.ELEMENT_NODE) {
      let tagName = current.nodeName.toLowerCase();
      let index = 1;
      let sibling = current.previousElementSibling;
      
      while (sibling) {
        if (sibling.nodeName.toLowerCase() === tagName) {
          index++;
        }
        sibling = sibling.previousElementSibling;
      }
      
      absolutePath.unshift(`${tagName}[${index}]`);
      current = current.parentElement;
    }
    
    xpath = '/' + absolutePath.join('/');
    console.log('[Content] 使用绝对路径:', xpath);
  }
  
  return xpath;
}

function getCSSSelector(element) {
  if (element.id) {
    return `#${element.id}`;
  }
  
  const path = [];
  while (element && element.nodeType === Node.ELEMENT_NODE) {
    let selector = element.nodeName.toLowerCase();
    if (element.className) {
      const classes = element.className.trim().split(/\s+/);
      selector += '.' + classes.join('.');
    }
    path.unshift(selector);
    element = element.parentElement;
  }
  
  return path.join(' > ');
}

function getElementAttributes(element) {
  const attributes = {};
  for (let attr of element.attributes) {
    attributes[attr.name] = attr.value;
  }
  return attributes;
}

function captureCurrentElement() {
  if (highlightedElement) {
    return getElementInfo(highlightedElement);
  }
  return null;
}

// ============ 相似元素捕获功能 ============

// 显示相似元素捕获提示
function showSimilarCaptureHint() {
  // 移除之前的提示
  const existingHint = document.getElementById('similar-capture-hint');
  if (existingHint) existingHint.remove();
  
  const hint = document.createElement('div');
  hint.id = 'similar-capture-hint';
  hint.style.cssText = `
    position: fixed !important;
    top: 20px !important;
    left: 50% !important;
    transform: translateX(-50%) !important;
    background: #ff6b35 !important;
    color: white !important;
    padding: 12px 20px !important;
    border-radius: 8px !important;
    font-size: 14px !important;
    font-weight: bold !important;
    z-index: 9999999 !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
    font-family: system-ui, -apple-system, sans-serif !important;
  `;
  hint.textContent = '🔍 相似元素模式：Ctrl+点击第二个相似元素进行对比分析';
  
  document.body.appendChild(hint);
  
  // 5秒后自动隐藏提示
  setTimeout(() => {
    if (hint && hint.parentNode) {
      hint.remove();
    }
  }, 5000);
}

// 分析两个元素的相似性
function analyzeSimilarElements(element1, element2) {
  try {
    console.log('[Content-Desktop] 开始分析元素相似性');
    
    // 基础检查
    if (!element1 || !element2) {
      return { success: false, reason: '元素信息不完整' };
    }
    
    const analysis = {
      success: true,
      commonFeatures: {},
      selectors: {}
    };
    
    // 分析标签名
    if (element1.tagName && element2.tagName && 
        element1.tagName.toLowerCase() === element2.tagName.toLowerCase()) {
      analysis.commonFeatures.tagName = element1.tagName.toLowerCase();
    }
    
    // 分析类名
    const classes1 = element1.className ? element1.className.split(' ').filter(c => c.trim()) : [];
    const classes2 = element2.className ? element2.className.split(' ').filter(c => c.trim()) : [];
    const commonClasses = classes1.filter(c => classes2.includes(c));
    
    if (commonClasses.length > 0) {
      analysis.commonFeatures.classes = commonClasses;
    }
    
    // 生成选择器
    if (analysis.commonFeatures.tagName) {
      if (commonClasses.length > 0) {
        analysis.selectors.css = `${analysis.commonFeatures.tagName}.${commonClasses.join('.')}`;
        analysis.selectors.xpath = `//${analysis.commonFeatures.tagName}[${commonClasses.map(c => `contains(@class, '${c}')`).join(' and ')}]`;
      } else {
        analysis.selectors.css = analysis.commonFeatures.tagName;
        analysis.selectors.xpath = `//${analysis.commonFeatures.tagName}`;
      }
    } else {
      return { success: false, reason: '没有找到共同的标签名' };
    }
    
    console.log('[Content-Desktop] 生成的选择器:', analysis.selectors);
    return analysis;
    
  } catch (e) {
    console.error('[Content-Desktop] 分析失败:', e);
    return { success: false, reason: '分析过程发生错误: ' + e.message };
  }
}

// 查找所有相似元素
function findAllSimilarElements(analysis) {
  try {
    let elements = [];
    
    // 使用CSS选择器查找
    if (analysis.selectors.css) {
      elements = Array.from(document.querySelectorAll(analysis.selectors.css));
    }
    
    console.log('[Content-Desktop] 使用选择器', analysis.selectors.css, '找到', elements.length, '个元素');
    
    return elements.map(el => ({
      element: el,
      xpath: getValidatedXPath(el),
      cssSelector: analysis.selectors.css
    }));
    
  } catch (e) {
    console.error('[Content-Desktop] 查找相似元素失败:', e);
    return [];
  }
}

// 高亮显示所有相似元素
function highlightAllSimilarElements(elements) {
  // 清除之前的高亮
  clearAllHighlights();
  
  elements.forEach((item, index) => {
    const overlay = document.createElement('div');
    overlay.className = 'similar-element-highlight';
    
    const rect = item.element.getBoundingClientRect();
    overlay.style.cssText = `
      position: fixed !important;
      top: ${rect.top}px !important;
      left: ${rect.left}px !important;
      width: ${rect.width}px !important;
      height: ${rect.height}px !important;
      border: 2px solid #52c41a !important;
      background-color: rgba(82, 196, 26, 0.15) !important;
      pointer-events: none !important;
      z-index: 9999998 !important;
      box-sizing: border-box !important;
    `;
    
    // 添加序号标签
    const label = document.createElement('div');
    label.textContent = (index + 1).toString();
    label.style.cssText = `
      position: absolute !important;
      top: -20px !important;
      left: 0px !important;
      background: #52c41a !important;
      color: white !important;
      padding: 2px 6px !important;
      border-radius: 4px !important;
      font-size: 12px !important;
      font-weight: bold !important;
    `;
    
    overlay.appendChild(label);
    document.body.appendChild(overlay);
  });
}

// 清除所有高亮
function clearAllHighlights() {
  const highlights = document.querySelectorAll('.similar-element-highlight');
  highlights.forEach(h => h.remove());
}

// 显示相似元素结果
function showSimilarElementsResult(analysis, elements) {
  // 创建结果弹窗
  const modal = document.createElement('div');
  modal.id = 'similar-elements-result';
  modal.style.cssText = `
    position: fixed !important;
    top: 50% !important;
    left: 50% !important;
    transform: translate(-50%, -50%) !important;
    background: white !important;
    border: 1px solid #d9d9d9 !important;
    border-radius: 8px !important;
    padding: 20px !important;
    z-index: 99999999 !important;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3) !important;
    font-family: system-ui, -apple-system, sans-serif !important;
    max-width: 500px !important;
    max-height: 400px !important;
    overflow: auto !important;
  `;
  
  modal.innerHTML = `
    <h3 style="margin: 0 0 15px 0; color: #333;">相似元素分析结果</h3>
    <p><strong>找到 ${elements.length} 个相似元素</strong></p>
    <p><strong>CSS选择器:</strong> <code>${analysis.selectors.css}</code></p>
    <p><strong>XPath:</strong> <code>${analysis.selectors.xpath}</code></p>
    <div style="margin-top: 15px;">
      <button id="saveSimilarList" style="background: #1677ff; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; margin-right: 8px;">保存元素列表</button>
      <button id="closeSimilarResult" style="background: #f5f5f5; color: #333; border: 1px solid #d9d9d9; padding: 8px 16px; border-radius: 4px; cursor: pointer;">关闭</button>
    </div>
  `;
  
  document.body.appendChild(modal);
  
  // 绑定按钮事件
  document.getElementById('saveSimilarList').onclick = () => {
    saveSimilarElementsList(analysis, elements);
    modal.remove();
    clearAllHighlights();
  };
  
  document.getElementById('closeSimilarResult').onclick = () => {
    modal.remove();
    clearAllHighlights();
  };
}

// 保存相似元素列表
function saveSimilarElementsList(analysis, elements) {
  console.log('[Content-Desktop] 开始保存相似元素列表');
  
  // 构建XPath列表 - 保存实际的元素XPath
  const xpathList = elements.map(item => item.xpath);
  
  console.log('[Content-Desktop] XPath列表:', xpathList);
  
  // 创建全局变量对象 - 保存为字符串格式 ["xpath1", "xpath2", "xpath3"]
  const globalVariable = {
    name: `similar_elements_${Date.now()}`,
    type: 'TagName列表',
    value: JSON.stringify(xpathList)  // 转换为字符串格式 ["xpath1", "xpath2", "xpath3"]
  };
  
  console.log('[Content-Desktop] 准备保存全局变量:', globalVariable);
  
  // 保存到background
  chrome.runtime.sendMessage({ 
    action: 'saveGlobalVariable', 
    variable: globalVariable 
  }, (response) => {
    console.log('[Content-Desktop] Background保存响应:', response);
  });
  
  // 同时发送到Python主程序
  try {
    fetch('http://localhost:8080/save_global_variable', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ variable: globalVariable })
    }).then(response => response.json()).then(data => {
      console.log('[Content-Desktop] Python保存响应:', data);
      if (data.success) {
        alert(`✅ 已保存 ${xpathList.length} 个相似元素到全局变量`);
      } else {
        alert('❌ 保存失败: ' + data.message);
      }
    }).catch(err => {
      console.log('[Content-Desktop] Python保存失败:', err);
      alert('⚠️ 已保存到扩展，但Python服务器连接失败');
    });
  } catch (e) {
    console.log('[Content-Desktop] 保存异常:', e);
  }
}

// 退出相似捕获模式
function exitSimilarCaptureMode() {
  window.similarCaptureMode = false;
  window.firstElement = null;
  
  // 移除页面提示
  const hint = document.getElementById('similar-capture-hint');
  if (hint) hint.remove();
  
  // 停止普通高亮模式
  stopHighlightMode();
}

// 页面加载完成后自动启动（如果之前已启用）
chrome.storage.local.get(['highlightMode'], (result) => {
  if (result.highlightMode) {
    startHighlightMode();
  }
});
