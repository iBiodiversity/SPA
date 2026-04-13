// SPA智能保育专家应用主JavaScript文件

/**
 * 获取 SVG 图标
 * @param {string} iconName - 图标名称
 * @returns {string} SVG HTML 字符串
 */
function getIcon(iconName) {
    if (typeof getSVGIcon === 'function') {
        return getSVGIcon(iconName);
    }
    // 如果 svg-icons.js 未加载，返回空
    return '';
}

class SPAApp {
    constructor() {
        this.init();
        this.bindEvents();
        this.checkAuthStatus();
        // 初始化时加载AI引擎列表，以便处理URL参数
        this.loadAvailableAgents();
    }

    init() {
        // 获取DOM元素
        this.leftSidebar = document.getElementById('leftSidebar');
        this.rightSidebar = document.getElementById('rightSidebar');
        this.mainContent = document.getElementById('mainContent');
        this.leftSidebarToggle = document.getElementById('leftSidebarToggle');
        this.rightSidebarToggle = document.getElementById('rightSidebarToggle');
        this.messageInput = document.getElementById('messageInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.chatMessages = document.getElementById('chatMessages');
        this.historyList = document.getElementById('historyList');

        // AI引擎选择器元素
        this.aiAgentSelector = document.getElementById('aiAgentSelector');
        this.agentCapsule = document.getElementById('agentCapsule');
        this.agentDropdownMenu = document.getElementById('agentDropdownMenu');
        this.currentAgentName = document.getElementById('currentAgentName');
        this.agentList = document.getElementById('agentList');

        // 用户信息元素
        this.userName = document.querySelector('.user-name');
        this.userStatus = document.querySelector('.user-status');
        this.userInfo = document.querySelector('.user-info');
        
        // 调试：检查DOM元素是否正确获取
        console.log('=== DOM元素检查 ===');
        console.log('userName元素:', this.userName);
        console.log('userStatus元素:', this.userStatus);
        console.log('userInfo元素:', this.userInfo);
        console.log('========================');
        
        // 为登录按钮添加点击事件
        const loginBtn = document.getElementById('loginBtn');
        if (loginBtn) {
            loginBtn.onclick = () => {
                window.location.href = '/login.html';
            };
        }

        // 初始化状态
        this.isLeftSidebarCollapsed = false;
        this.isRightSidebarCollapsed = false;
        this.currentUser = null;
        this.agents = []; // 存储可用的AI引擎列表
        this.agentsLoaded = false; // 标记AI引擎列表是否已加载
        this.urlParamsProcessed = false; // 标记URL参数是否已处理
    }

    bindEvents() {
        // 侧边栏切换
        this.leftSidebarToggle.addEventListener('click', () => {
            this.toggleLeftSidebar();
        });

        this.rightSidebarToggle.addEventListener('click', () => {
            this.toggleRightSidebar();
        });

        // 发送消息
        this.sendBtn.addEventListener('click', () => {
            this.sendMessage();
        });

        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // 添加输入框自动高度调整
        this.messageInput.addEventListener('input', () => {
            this.adjustTextareaHeight();
        });

        // 上传按钮事件
        const uploadBtn = document.getElementById('uploadBtn');
        if (uploadBtn) {
            uploadBtn.addEventListener('click', () => {
                this.handleFileUpload();
            });
        }

        // 用户信息区域不显示菜单
        // this.userInfo.addEventListener('click', () => {
        //     this.showUserMenu();
        // });

        // 常见问题点击
        document.querySelectorAll('.conversation-item').forEach(item => {
            item.addEventListener('click', () => {
                const text = item.querySelector('span').textContent;
                this.messageInput.value = text;
                this.messageInput.focus();
            });
        });

        // 开启新对话按钮
        const newChatBtn = document.getElementById('newChatBtn');
        if (newChatBtn) {
            newChatBtn.addEventListener('click', () => {
                this.startNewChat();
            });
        }

        // 配置图标点击事件
        const configIcon = document.getElementById('configIcon');
        if (configIcon) {
            configIcon.addEventListener('click', () => {
                this.handleConfigClick();
            });
        }

        // 刷新系统提示词缓存按钮
        const reloadPromptIcon = document.getElementById('reloadPromptIcon');
        if (reloadPromptIcon) {
            reloadPromptIcon.addEventListener('click', () => {
                this.handleReloadPromptClick();
            });
        }

        // AI引擎选择器事件
        if (this.agentCapsule) {
            this.agentCapsule.addEventListener('click', (e) => {
                e.stopPropagation();
                this.toggleAgentDropdown();
            });
        }

        // 点击页面其他地方关闭下拉菜单
        document.addEventListener('click', () => {
            if (this.agentDropdownMenu && this.agentDropdownMenu.classList.contains('show')) {
                this.agentDropdownMenu.classList.remove('show');
                if (this.agentCapsule) {
                    this.agentCapsule.classList.remove('active');
                }
            }
        });

        // 阻止下拉菜单内的点击事件冒泡
        if (this.agentDropdownMenu) {
            this.agentDropdownMenu.addEventListener('click', (e) => {
                e.stopPropagation();
            });
        }
    }

    async checkAuthStatus() {
        try {
            const response = await fetch('/api/auth/check');
            const data = await response.json();
            
            // 打印原始数据用于调试
            console.log('=== 登录状态检查原始数据 ===');
            console.log('完整响应数据:', data);
            console.log('data.success:', data.success);
            console.log('data.authenticated:', data.authenticated);
            console.log('data.user:', data.user);
            console.log('========================');
            
            if (data.success && data.authenticated) {
                this.currentUser = data.user;
                console.log('设置当前用户:', this.currentUser);
                this.updateUserInfo();
            } else {
                console.log('用户未登录，显示登录按钮');
                // 未登录时，只更新用户信息显示，不跳转
                this.currentUser = null;
                this.updateUserInfo();
            }
        } catch (error) {
            console.log('检查登录状态失败:', error);
            // 网络错误时，显示未登录状态
            this.currentUser = null;
            this.updateUserInfo();
        }

        // 设置配置图标
        this.setConfigIcon();

        // 加载当前默认AI引擎
        this.loadCurrentAgent();

        // 加载选中的对话（用于首页常见问题列表）
        this.loadSelectedConversations();
    }

    setConfigIcon() {
        // 设置配置图标
        const configIcon = document.getElementById('configIcon');
        if (configIcon) {
            configIcon.innerHTML = getIcon('cog');
        }
    }

    updateUserInfo() {
        console.log('=== updateUserInfo 方法调用 ===');
        console.log('this.currentUser:', this.currentUser);
        console.log('this.userName元素:', this.userName);
        
        if (this.currentUser) {
            console.log('用户对象字段:', Object.keys(this.currentUser));
            console.log('real_name:', this.currentUser.real_name);
            console.log('user_id:', this.currentUser.user_id);
            console.log('role:', this.currentUser.role);
            
            // 如果real_name存在且不为空，使用real_name，否则使用user_id
            const displayName = this.currentUser.real_name && this.currentUser.real_name.trim() !== '' 
                ? this.currentUser.real_name 
                : this.currentUser.user_id;
            
            console.log('最终显示的用户名:', displayName);
            
            // 更新左侧边栏用户信息
            this.userName.textContent = displayName;
            this.userStatus.textContent = '在线';
            
            // 更新右侧边栏用户信息
            const rightSidebarUserName = document.querySelector('.right-sidebar-footer .user-name');
            const rightSidebarUserStatus = document.querySelector('.right-sidebar-footer .user-status');
            if (rightSidebarUserName) rightSidebarUserName.textContent = displayName;
            if (rightSidebarUserStatus) rightSidebarUserStatus.textContent = '在线';
            
            // 显示注销按钮，隐藏登录按钮
            const loginBtn = document.getElementById('loginBtn');
            const logoutBtn = document.getElementById('logoutBtn');
            if (loginBtn) loginBtn.style.display = 'none';
            if (logoutBtn) {
                logoutBtn.style.display = 'block';
                // 为注销按钮添加点击事件
                logoutBtn.onclick = () => {
                    window.location.href = '/logout.html';
                };
            }
            
            // 检查是否为管理员，显示管理员工具区
            const adminTools = document.getElementById('adminTools');
            const configIcon = document.getElementById('configIcon');
            const assessIcon = document.getElementById('assessIcon');
            const reloadPromptIcon = document.getElementById('reloadPromptIcon');

            // 如果用户是root或admin，显示管理员工具区
            if (this.currentUser.role === 'root' || this.currentUser.role === 'admin') {
                if (adminTools) adminTools.style.display = 'flex';

                // 配置图标只有root角色才显示
                if (this.currentUser.role === 'root') {
                    if (configIcon) configIcon.style.display = 'inline-block';
                    if (reloadPromptIcon) reloadPromptIcon.style.display = 'inline-block';
                } else {
                    if (configIcon) configIcon.style.display = 'none';
                    if (reloadPromptIcon) reloadPromptIcon.style.display = 'none';
                }

                // 审核图标root和admin角色都显示
                if (assessIcon) assessIcon.style.display = 'inline-block';
            } else {
                // 非管理员，隐藏整个管理员工具区
                if (adminTools) adminTools.style.display = 'none';
            }
            
            console.log('用户名设置完成，当前显示:', this.userName.textContent);
        } else {
            console.log('currentUser为空，无法更新用户信息');
            
            // 更新左侧边栏用户信息
            this.userName.textContent = '未登录';
            this.userStatus.textContent = '离线';
            
            // 更新右侧边栏用户信息
            const rightSidebarUserName = document.querySelector('.right-sidebar-footer .user-name');
            const rightSidebarUserStatus = document.querySelector('.right-sidebar-footer .user-status');
            if (rightSidebarUserName) rightSidebarUserName.textContent = '未登录';
            if (rightSidebarUserStatus) rightSidebarUserStatus.textContent = '离线';
            
            // 显示登录按钮，隐藏注销按钮和管理员工具区
            const loginBtn = document.getElementById('loginBtn');
            const logoutBtn = document.getElementById('logoutBtn');
            const adminTools = document.getElementById('adminTools');
            if (loginBtn) loginBtn.style.display = 'block';
            if (logoutBtn) logoutBtn.style.display = 'none';
            if (adminTools) adminTools.style.display = 'none';
        }
        console.log('========================');
    }

    toggleLeftSidebar() {
        this.isLeftSidebarCollapsed = !this.isLeftSidebarCollapsed;
        
        if (this.isLeftSidebarCollapsed) {
            this.leftSidebar.classList.add('collapsed');
            this.leftSidebarToggle.querySelector('i').classList.remove('fa-chevron-left');
            this.leftSidebarToggle.querySelector('i').classList.add('fa-chevron-right');
        } else {
            this.leftSidebar.classList.remove('collapsed');
            this.leftSidebarToggle.querySelector('i').classList.remove('fa-chevron-right');
            this.leftSidebarToggle.querySelector('i').classList.add('fa-chevron-left');
        }
    }

    toggleRightSidebar() {
        this.isRightSidebarCollapsed = !this.isRightSidebarCollapsed;
        
        if (this.isRightSidebarCollapsed) {
            this.rightSidebar.classList.add('collapsed');
            this.rightSidebarToggle.querySelector('i').classList.remove('fa-chevron-left');
            this.rightSidebarToggle.querySelector('i').classList.add('fa-chevron-right');
        } else {
            this.rightSidebar.classList.remove('collapsed');
            this.rightSidebarToggle.querySelector('i').classList.remove('fa-chevron-right');
            this.rightSidebarToggle.querySelector('i').classList.add('fa-chevron-left');
        }
    }

    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message) return;

        // 显示用户消息
        this.addMessage('user', message);
        this.messageInput.value = '';
        this.adjustTextareaHeight(); // 重置输入框高度

        // 显示加载状态
        this.addMessage('assistant', '正在思考...', true);

        try {
            // 调用AI对话API
            const response = await fetch('/api/ai/chat/stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message: message,
                    session_id: this.getSessionId()
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            // 处理流式响应
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let fullResponse = '';
            let aiResponse = null;

            this.removeLoadingMessage();
            const messageDiv = this.addMessage('assistant', '', false, true);

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        try {
                            const data = JSON.parse(line.slice(6));
                            
                            if (data.error) {
                                this.updateMessageContent(messageDiv, `<div class="ai-section error-section">
                                    <h4>${getIcon('exclamation-triangle')} 错误信息</h4>
                                    <p>${data.error}</p>
                                </div>`);
                                return;
                            }

                            if (data.type === 'content' && data.content) {
                                fullResponse += data.content;
                                // 在流式响应期间只显示简单的加载信息
                                this.updateMessageContent(messageDiv, `<div class="ai-section">
                                    <h4>${getIcon('spinner')} 正在生成回复...</h4>
                                    <p>正在处理您的请求，请稍候...</p>
                                </div>`);
                            }

                            if (data.type === 'complete' && data.response) {
                                aiResponse = data.response;
                                // 显示完整的AI响应，包括调试信息
                                this.displayAIResponse(messageDiv, aiResponse, fullResponse);
                            }
                        } catch (e) {
                            console.error('解析响应数据失败:', e);
                        }
                    }
                }
            }

        } catch (error) {
            this.removeLoadingMessage();
            this.addMessage('assistant', `抱歉，发生了错误: ${error.message}`);
        }
    }

    getSessionId() {
        if (!this.sessionId) {
            this.sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        }
        return this.sessionId;
    }

    toggleThinkSection(event) {
        // 保存展开/折叠状态
        const details = event.target.closest('details');
        const isOpen = details.hasAttribute('open');
        localStorage.setItem('think-expanded', (!isOpen).toString());
    }

    toggleDebugSection(toggleElement) {
        // 找到对应的debug-section
        const messageDiv = toggleElement.closest('.message');
        const debugSection = messageDiv.querySelector('.debug-section');

        if (debugSection) {
            // 切换显示/隐藏
            const isHidden = debugSection.style.display === 'none';
            debugSection.style.display = isHidden ? 'block' : 'none';

            // 更新标签样式
            toggleElement.classList.toggle('active', isHidden);
        }
    }

    displayAIResponse(messageDiv, aiResponse, fullResponse = '') {
        let content = '';

        // 显示调试信息（开发期）- 默认隐藏
        content += `<div class="ai-section debug-section" style="display: none;">
            <h4>${getIcon('bug')} 调试信息</h4>
            <div class="debug-content">
                <details>
                    <summary>查看完整AI响应</summary>
                    <pre class="debug-code">${JSON.stringify(aiResponse, null, 2)}</pre>
                </details>
                <details>
                    <summary>查看原始流式响应</summary>
                    <pre class="debug-code">${fullResponse}</pre>
                </details>
            </div>
        </div>`;

        // 显示用户意图
        if (aiResponse.user_intent) {
            content += `<div class="ai-section">
                <h4>${getIcon('lightbulb')} 用户意图解释</h4>
                <p>${aiResponse.user_intent}</p>
            </div>`;
        }

        // 显示普通回复（与SQL无关的回答）
        if (aiResponse.normal_reply) {
            // 使用 marked.js 渲染 Markdown
            const markdownHtml = typeof marked !== 'undefined' ? marked.parse(aiResponse.normal_reply) : aiResponse.normal_reply;

            content += `<div class="ai-reply">
                <h4>${getIcon('comment')} 回复</h4>
                <div class="markdown-content">${markdownHtml}</div>
            </div>`;
        }

        // 显示思考过程（Think）
        // 已禁用：think标签内容在后端被直接丢弃
        // 如需重新启用，取消以下注释即可
        /*
        if (aiResponse.think) {
            content += `<div class="ai-section think-section">
                <h4>${getIcon('cpu')} 思考过程 (Think)</h4>
                <details ${localStorage.getItem('think-expanded') === 'true' ? 'open' : ''}>
                    <summary onclick="app.toggleThinkSection(event)">
                        ${getIcon('chevron-right')} 查看AI思考过程
                    </summary>
                    <div class="think-content">
                        <pre class="think-text">${aiResponse.think}</pre>
                    </div>
                </details>
            </div>`;
        }
        */

        // 显示SQL查询
        if (aiResponse.sql_query) {
            const visualCode = aiResponse.visualCode || '';
            // 使用messageDiv的时间戳生成唯一ID，确保与后续自动执行时使用相同的ID
            const sqlQueryId = 'sql-' + (messageDiv.timestamp || Date.now());
            const visualCodeId = 'visual-' + (messageDiv.timestamp || Date.now());

            // 将数据存储到全局变量中
            if (!window.sqlQueries) window.sqlQueries = {};
            if (!window.visualCodes) window.visualCodes = {};

            window.sqlQueries[sqlQueryId] = aiResponse.sql_query;
            window.visualCodes[visualCodeId] = visualCode;

            content += `<div class="ai-section">
                <h4>${getIcon('database')} SQL查询</h4>
                <pre class="sql-code">${aiResponse.sql_query}</pre>
                <button class="execute-sql-btn" id="${sqlQueryId}-btn" onclick="app.executeSQLFromStorage('${sqlQueryId}', '${visualCodeId}')">
                    ${getIcon('play')} 执行SQL
                </button>
            </div>`;
        }

        // 显示说明
        if (aiResponse.explanation) {
            content += `<div class="ai-section">
                <h4>${getIcon('info-circle')} 说明</h4>
                <p>${aiResponse.explanation}</p>
            </div>`;
        }

        this.updateMessageContent(messageDiv, content);

        // 自动滚动到底部
        this.scrollToBottom();

        // 如果有SQL查询，1秒后自动执行
        if (aiResponse.sql_query) {
            const sqlQueryId = 'sql-' + (messageDiv.timestamp || Date.now());
            const sqlBtn = document.getElementById(`${sqlQueryId}-btn`);
            if (sqlBtn) {
                setTimeout(() => {
                    sqlBtn.click();
                }, 1000);
            }
        }
    }

    async executeSQLFromStorage(sqlQueryId, visualCodeId) {
        // 从存储中获取SQL查询和visualCode
        const sqlQuery = window.sqlQueries[sqlQueryId];
        const visualCode = window.visualCodes[visualCodeId];
        
        if (!sqlQuery) {
            alert('SQL查询数据丢失');
            return;
        }
        
        console.log('执行SQL查询:', sqlQuery);
        console.log('可视化代码:', visualCode);
        
        await this.executeSQL(sqlQuery, visualCode);
    }
    
    async executeSQL(sqlQuery, visualCode = null) {
        try {
            console.log('发送SQL执行请求:', sqlQuery);

            const response = await fetch('/api/ai/execute-sql', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    sql_query: sqlQuery,
                    session_id: this.getSessionId()
                })
            });

            const data = await response.json();
            console.log('SQL执行响应:', data);

            if (data.success) {
                this.displaySQLResults(data, visualCode);
            } else {
                alert(`SQL执行失败: ${data.message}`);
            }
        } catch (error) {
            console.error('SQL执行错误:', error);
            alert(`执行SQL时发生错误: ${error.message}`);
        }
    }

    displaySQLResults(data, visualCode = null) {
        const resultsDiv = document.createElement('div');
        resultsDiv.className = 'sql-results';

        let tableHTML = `
            <div class="results-header">
                <h4>${getIcon('table')} 查询结果 (${data.row_count} 行)</h4>
            </div>
            <div class="table-container">
                <table class="results-table">
                    <thead>
                        <tr>
        `;

        // 添加表头
        data.columns.forEach(column => {
            tableHTML += `<th>${column}</th>`;
        });
        tableHTML += '</tr></thead><tbody>';

        // 添加数据行
        data.data.forEach(row => {
            tableHTML += '<tr>';
            data.columns.forEach(column => {
                const value = row[column] !== null ? row[column] : '';
                tableHTML += `<td>${value}</td>`;
            });
            tableHTML += '</tr>';
        });

        tableHTML += '</tbody></table></div>';
        resultsDiv.innerHTML = tableHTML;

        // 添加到聊天区域
        this.chatMessages.appendChild(resultsDiv);
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;

        // 如果有可视化代码，渲染图表
        if (visualCode && visualCode.trim() !== '') {
            this.renderVisualization(data, visualCode, resultsDiv);
        }

        // 添加评价区域
        this.addFeedbackSection(resultsDiv);
    }
    
    renderVisualization(data, visualCode, containerDiv) {
        try {
            // 创建图表容器
            const chartContainer = document.createElement('div');
            chartContainer.className = 'chart-container';
            chartContainer.style.cssText = 'width: 100%; height: 400px; margin-top: 20px; border: 1px solid #e0e0e0; border-radius: 8px;';
            
            // 添加图表标题
            const chartHeader = document.createElement('div');
            chartHeader.className = 'chart-header';
            chartHeader.innerHTML = `<h4>${getIcon('chart-bar')} 数据可视化</h4>`;
            chartContainer.appendChild(chartHeader);
            
            // 添加图表容器
            const chartDiv = document.createElement('div');
            chartDiv.id = `chart-${Date.now()}`;
            chartDiv.style.cssText = 'width: 100%; height: 350px;';
            chartContainer.appendChild(chartDiv);
            
            // 添加到结果容器
            containerDiv.appendChild(chartContainer);
            
            // 初始化ECharts
            const chart = echarts.init(chartDiv);
            
            // 解析并执行可视化代码
            let option;
            try {
                console.log('原始visualCode:', visualCode);
                
                // 如果visualCode是字符串，尝试解析
                if (typeof visualCode === 'string') {
                    try {
                        // 首先尝试标准JSON解析
                        option = JSON.parse(visualCode);
                    } catch (jsonError) {
                        console.log('标准JSON解析失败，尝试JavaScript对象解析');
                        // 如果JSON解析失败，尝试作为JavaScript对象解析
                        try {
                            // 将JavaScript对象字符串转换为标准JSON
                            const cleanedCode = this.cleanJavaScriptObject(visualCode);
                            option = JSON.parse(cleanedCode);
                        } catch (jsError) {
                            console.error('JavaScript对象解析也失败:', jsError);
                            throw new Error('无法解析visualCode格式');
                        }
                    }
                } else {
                    option = visualCode;
                }
                
                console.log('解析后的option:', option);
                
                // 替换数据占位符
                option = this.processVisualCode(option, data);
                
                // 设置图表选项
                chart.setOption(option);

                // 图表渲染完成后自动滚动到底部
                this.scrollToBottom();

                console.log('图表渲染成功');
            } catch (error) {
                console.error('图表渲染失败:', error);
                chartDiv.innerHTML = `<div style="padding: 20px; text-align: center; color: #999;">
                    图表渲染失败: ${error.message}<br>
                    <small>visualCode: ${visualCode}</small>
                </div>`;
            }
            
        } catch (error) {
            console.error('创建图表容器失败:', error);
        }
    }
    
    processVisualCode(option, data) {
        // 处理可视化代码中的数据替换
        const processedOption = JSON.parse(JSON.stringify(option));
        
        // 如果option中有series，处理数据
        if (processedOption.series && Array.isArray(processedOption.series)) {
            processedOption.series.forEach(series => {
                if (series.data && Array.isArray(series.data)) {
                    // 将查询结果数据映射到图表数据
                    series.data = this.mapDataToChart(series.data, data);
                }
            });
        }
        
        // 如果option中有xAxis，处理x轴数据
        if (processedOption.xAxis && processedOption.xAxis.data) {
            // 对于x轴，我们需要提取类别名称（第一列）
            if (data.data && data.data.length > 0 && data.columns && data.columns.length > 0) {
                processedOption.xAxis.data = data.data.map(row => row[data.columns[0]]);
            }
        }
        
        return processedOption;
    }
    
    cleanJavaScriptObject(jsObjectStr) {
        // 安全地解析JavaScript对象字符串
        try {
            // 使用Function构造函数安全地执行JavaScript对象
            const func = new Function('return ' + jsObjectStr);
            const result = func();
            console.log('解析的JavaScript对象:', result);
            return JSON.stringify(result);
        } catch (error) {
            console.error('JavaScript对象解析失败:', error);
            throw new Error('无法解析JavaScript对象格式');
        }
    }
    
    mapDataToChart(chartData, sqlData) {
        // 将SQL查询结果映射到图表数据
        // 这里可以根据实际数据结构进行调整
        if (sqlData.data && sqlData.data.length > 0) {
            const columns = sqlData.columns;
            const rows = sqlData.data;
            
            // 根据图表类型返回不同的数据格式
            if (columns.length >= 2) {
                // 如果是数组格式，返回简单的数值数组（用于柱状图、折线图）
                if (Array.isArray(chartData)) {
                    return rows.map(row => parseFloat(row[columns[1]]) || 0);
                }
                // 如果是对象数组格式，返回对象数组（用于饼图等）
                else if (typeof chartData === 'object' && chartData.length > 0 && chartData[0].name) {
                    return rows.map(row => ({
                        name: row[columns[0]],
                        value: parseFloat(row[columns[1]]) || 0
                    }));
                }
            }
        }
        
        return chartData;
    }

    updateMessageContent(messageDiv, content) {
        const contentDiv = messageDiv.querySelector('.message-content');
        if (contentDiv) {
            contentDiv.innerHTML = content;
            // 内容更新后自动滚动到底部
            this.scrollToBottom();
        }
    }

    scrollToBottom() {
        // 滚动聊天容器到底部
        if (this.chatMessages) {
            this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        }
    }

    addFeedbackSection(containerDiv) {
        // 创建评价区域
        const feedbackDiv = document.createElement('div');
        feedbackDiv.className = 'feedback-section';
        feedbackDiv.style.cssText = 'margin-top: 20px; padding: 15px; background: #f9f9f9; border-radius: 8px; border: 1px solid #e0e0e0;';

        const feedbackId = `feedback-${Date.now()}`;

        feedbackDiv.innerHTML = `
            <div style="display: flex; align-items: center; gap: 15px; flex-wrap: wrap;">
                <span style="font-weight: 600; color: #333;">结果评价:</span>
                <label style="display: flex; align-items: center; gap: 5px; cursor: pointer;">
                    <input type="radio" name="${feedbackId}-valid" value="true" style="cursor: pointer;">
                    <span>结果有效</span>
                </label>
                <label style="display: flex; align-items: center; gap: 5px; cursor: pointer;">
                    <input type="radio" name="${feedbackId}-valid" value="false" style="cursor: pointer;">
                    <span>结果无效</span>
                </label>
                <input type="text"
                       id="${feedbackId}-comment"
                       placeholder="请输入评价意见或建议..."
                       style="flex: 1; min-width: 200px; padding: 8px 12px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px;">
                <button onclick="app.submitFeedback('${feedbackId}', this)"
                        style="padding: 8px 20px; background: #4CAF50; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: 600;">
                    提交
                </button>
            </div>
        `;

        containerDiv.appendChild(feedbackDiv);

        // 添加评价区域后自动滚动到底部
        this.scrollToBottom();
    }

    async submitFeedback(feedbackId, buttonElement) {
        // 获取选中的值
        const selectedOption = document.querySelector(`input[name="${feedbackId}-valid"]:checked`);
        const commentInput = document.getElementById(`${feedbackId}-comment`);

        if (!selectedOption) {
            alert('请选择结果是否有效');
            return;
        }

        const isValid = selectedOption.value === 'true';
        const comment = commentInput.value.trim();

        try {
            const response = await fetch('/api/ai/submit-feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    session_id: this.getSessionId(),
                    result_valid: isValid,
                    user_feedback: comment
                })
            });

            const data = await response.json();

            if (data.success) {
                // 找到评价区域的父元素并移除评价区域
                const feedbackSection = buttonElement.closest('.feedback-section');
                if (feedbackSection) {
                    feedbackSection.remove();
                }
            } else {
                alert(`提交失败: ${data.message}`);
            }
        } catch (error) {
            console.error('提交评价失败:', error);
            alert(`提交评价时发生错误: ${error.message}`);
        }
    }

    formatDateTime(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        const hours = String(date.getHours()).padStart(2, '0');
        const minutes = String(date.getMinutes()).padStart(2, '0');
        
        return `${year}/${month}/${day} ${hours}:${minutes}`;
    }

    addMessage(sender, content, isLoading = false, isStreaming = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;
        if (isLoading) {
            messageDiv.classList.add('loading-message');
        }

        // 添加时间戳，用于后续自动执行SQL
        messageDiv.timestamp = Date.now();

        const icon = sender === 'user' ? 'user' : 'robot';
        const name = sender === 'user' ? '我' : 'SPA助手';

        messageDiv.innerHTML = `
            <div class="message-header">
                ${getIcon(icon)}
                <span class="message-sender">${name}</span>
                <span class="message-time">${this.formatDateTime(new Date())}</span>
                ${sender === 'assistant' ? '<span class="debug-toggle" onclick="app.toggleDebugSection(this)">调试信息</span>' : ''}
            </div>
            <div class="message-content">
                ${isLoading ? '<div class="loading-dots"><span></span><span></span><span></span></div>' : content}
            </div>
        `;

        this.chatMessages.appendChild(messageDiv);
        this.chatMessages.style.display = 'block';
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;

        // 添加到历史记录
        if (!isLoading && !isStreaming) {
            this.addToHistory(content, sender);
        }

        return messageDiv;
    }

    removeLoadingMessage() {
        const loadingMessage = this.chatMessages.querySelector('.loading-message');
        if (loadingMessage) {
            loadingMessage.remove();
        }
    }

    addToHistory(content, sender) {
        const historyItem = document.createElement('div');
        historyItem.className = 'history-item';
        historyItem.innerHTML = `
            <div class="history-content">
                <i class="${sender === 'user' ? 'fas fa-user' : 'fas fa-robot'}"></i>
                <span>${content.substring(0, 30)}${content.length > 30 ? '...' : ''}</span>
            </div>
            <div class="history-time">${this.formatDateTime(new Date())}</div>
        `;

        this.historyList.appendChild(historyItem);
    }

    async showUserMenu() {
        // 创建用户菜单
        const menu = document.createElement('div');
        menu.className = 'user-menu';
        menu.innerHTML = `
            <div class="menu-item" id="profile">
                ${getIcon('user')}
                个人信息
            </div>
            <div class="menu-item" id="settings">
                ${getIcon('cog')}
                设置
            </div>
            <div class="menu-item" id="logout">
                ${getIcon('sign-out-alt')}
                退出登录
            </div>
        `;

        // 添加到页面
        document.body.appendChild(menu);

        // 定位菜单
        const userInfoRect = this.userInfo.getBoundingClientRect();
        menu.style.position = 'absolute';
        menu.style.top = `${userInfoRect.bottom + 5}px`;
        menu.style.left = `${userInfoRect.left}px`;
        menu.style.zIndex = '1000';

        // 绑定菜单事件
        menu.querySelector('#logout').addEventListener('click', () => {
            this.logout();
        });

        menu.querySelector('#profile').addEventListener('click', () => {
            alert('个人信息功能开发中...');
            menu.remove();
        });

        menu.querySelector('#settings').addEventListener('click', () => {
            alert('设置功能开发中...');
            menu.remove();
        });

        // 点击其他地方关闭菜单
        document.addEventListener('click', function closeMenu(e) {
            if (!menu.contains(e.target) && !this.userInfo.contains(e.target)) {
                menu.remove();
                document.removeEventListener('click', closeMenu);
            }
        }.bind(this));
    }

    startNewChat() {
        console.log('开启新对话');
        
        // 清空聊天消息区域
        if (this.chatMessages) {
            this.chatMessages.innerHTML = '';
            this.chatMessages.style.display = 'none';
        }
        
        // 清空用户输入区域
        if (this.messageInput) {
            this.messageInput.value = '';
            this.messageInput.focus();
            this.adjustTextareaHeight(); // 重置输入框高度
        }
        
        // 清空历史记录
        if (this.historyList) {
            this.historyList.innerHTML = '';
        }
        
        // 清除全局存储的SQL查询和可视化代码
        if (window.sqlQueries) {
            window.sqlQueries = {};
        }
        if (window.visualCodes) {
            window.visualCodes = {};
        }
        
        // 生成新的会话ID
        const newSessionId = 'session-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
        this.currentSessionId = newSessionId;
        
        console.log('新会话ID:', newSessionId);
        
        // 显示成功提示
        this.showNotification('新对话已开启', 'success');
    }

    handleConfigClick() {
        console.log('配置图标被点击');

        // 检查用户是否登录
        if (!this.currentUser) {
            this.showNotification('请先登录', 'error');
            return;
        }

        // 检查用户角色是否为 root
        if (this.currentUser.role !== 'root') {
            this.showNotification('AI配置功能仅限管理员访问', 'error');
            return;
        }

        // 通过所有检查，跳转到配置页面
        window.location.href = '/ai-config';
    }

    async handleReloadPromptClick() {
        console.log('刷新系统提示词缓存按钮被点击');

        // 检查用户是否登录
        if (!this.currentUser) {
            this.showNotification('请先登录', 'error');
            return;
        }

        // 检查用户角色是否为 root
        if (this.currentUser.role !== 'root') {
            this.showNotification('刷新系统提示词功能仅限管理员访问', 'error');
            return;
        }

        // 确认操作
        if (!confirm('确定要刷新系统提示词缓存吗？这将重新加载所有系统提示词文件。')) {
            return;
        }

        try {
            // 显示加载提示
            this.showNotification('正在刷新系统提示词缓存...', 'info');

            // 调用API刷新提示词
            const response = await fetch('/api/prompts/reload', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    prompt_name: 'sql_assistant',
                    category: 'system'
                })
            });

            const data = await response.json();

            if (data.success) {
                this.showNotification('系统提示词缓存刷新成功！', 'success');
                console.log('提示词刷新成功:', data.message);
            } else {
                this.showNotification('刷新失败: ' + data.message, 'error');
            }
        } catch (error) {
            console.error('刷新系统提示词失败:', error);
            this.showNotification('刷新系统提示词失败: ' + error.message, 'error');
        }
    }

    handleFileUpload() {
        // 创建文件输入元素
        const fileInput = document.createElement('input');
        fileInput.type = 'file';
        fileInput.accept = '.txt,.doc,.docx,.pdf,.jpg,.jpeg,.png'; // 支持的文件类型
        fileInput.style.display = 'none';
        
        // 添加文件选择事件
        fileInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                console.log('选择的文件:', file.name, '大小:', file.size);
                // 这里可以添加文件上传逻辑
                // 暂时显示提示信息
                alert(`已选择文件: ${file.name}\n文件大小: ${(file.size / 1024).toFixed(2)} KB\n\n文件上传功能正在开发中...`);
            }
        });
        
        // 触发文件选择对话框
        document.body.appendChild(fileInput);
        fileInput.click();
        
        // 清理DOM
        setTimeout(() => {
            document.body.removeChild(fileInput);
        }, 1000);
    }

    adjustTextareaHeight() {
        // 重置高度以获取正确的scrollHeight
        this.messageInput.style.height = 'auto';
        // 设置高度为scrollHeight，但最小为18px（1.5个字体高度）
        const newHeight = Math.max(18, this.messageInput.scrollHeight);
        this.messageInput.style.height = newHeight + 'px';
    }

    showNotification(message, type = 'info') {
        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 20px;
            border-radius: 6px;
            color: white;
            font-weight: 500;
            z-index: 1000;
            animation: slideIn 0.3s ease;
        `;
        
        // 根据类型设置背景色
        if (type === 'success') {
            notification.style.background = '#28a745';
        } else if (type === 'error') {
            notification.style.background = '#dc3545';
        } else {
            notification.style.background = '#007bff';
        }
        
        // 添加到页面
        document.body.appendChild(notification);
        
        // 3秒后自动移除
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 3000);
    }

    async logout() {
        try {
            const response = await fetch('/api/auth/logout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            const data = await response.json();
            
            if (data.success) {
                // 跳转到登录页面
                window.location.href = '/login.html';
            } else {
                alert('退出登录失败，请稍后重试');
            }
        } catch (error) {
            console.log('退出登录失败:', error);
            alert('网络错误，请稍后重试');
        }
    }

    // ========== AI引擎选择器相关方法 ==========

    /**
     * 切换AI引擎下拉菜单
     */
    toggleAgentDropdown() {
        if (!this.agentDropdownMenu || !this.agentCapsule) return;

        const isShown = this.agentDropdownMenu.classList.contains('show');
        if (isShown) {
            this.agentDropdownMenu.classList.remove('show');
            this.agentCapsule.classList.remove('active');
        } else {
            this.loadAvailableAgents();
            this.agentDropdownMenu.classList.add('show');
            this.agentCapsule.classList.add('active');
        }
    }

    /**
     * 加载可用的AI引擎列表
     * @param {boolean} force - 是否强制重新加载
     */
    async loadAvailableAgents(force = false) {
        // 如果已经加载过且不强制重新加载，直接返回
        if (this.agentsLoaded && !force) {
            return;
        }

        try {
            const response = await fetch('/api/ai/agents/active');
            const data = await response.json();

            if (data.success && data.agents && data.agents.length > 0) {
                // 获取当前默认引擎
                const defaultResponse = await fetch('/api/ai/agents/default');
                const defaultData = await defaultResponse.json();
                const currentAgentName = defaultData.success ? defaultData.agent_name : null;

                // 渲染引擎列表
                this.renderAgentList(data.agents, currentAgentName);
                this.agentsLoaded = true;

                // 引擎列表加载完成后，处理URL参数（只处理一次）
                this.processUrlParams();
            } else {
                this.agentList.innerHTML = '<li style="padding: 12px 16px; color: #999; text-align: center;">暂无可用的AI引擎</li>';
                this.agentsLoaded = true;
                // 即使没有引擎，也处理URL参数（可能有q参数）
                this.processUrlParams();
            }
        } catch (error) {
            console.error('加载AI引擎列表失败:', error);
            this.agentList.innerHTML = '<li style="padding: 12px 16px; color: #f44336; text-align: center;">加载失败，请稍后重试</li>';
            // 即使加载失败，也处理URL参数
            this.processUrlParams();
        }
    }

    /**
     * 渲染AI引擎列表
     */
    renderAgentList(agents, currentAgentName) {
        this.agentList.innerHTML = '';

        // 保存agents列表供后续使用
        this.agents = agents;

        agents.forEach(agent => {
            const li = document.createElement('li');
            li.className = 'agent-list-item';
            if (agent.name === currentAgentName) {
                li.classList.add('selected');
            }

            // 获取引擎类型对应的图标
            const iconClass = this.getAgentIconClass(agent.type);

            li.innerHTML = `
                <div class="agent-icon">
                    <i class="${iconClass}"></i>
                </div>
                <div class="agent-info">
                    <div class="agent-display-name">${this.getAgentDisplayName(agent)}</div>
                </div>
                <i class="fas fa-check check-icon"></i>
            `;

            li.addEventListener('click', () => {
                this.selectAgent(agent);
            });

            this.agentList.appendChild(li);
        });
    }

    /**
     * 选择AI引擎
     */
    async selectAgent(agent) {
        try {
            const response = await fetch('/api/ai/agents/set-default', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    agent_name: agent.name
                })
            });

            const data = await response.json();

            if (data.success) {
                // 更新显示
                this.updateCurrentAgentDisplay(agent);
                // 关闭下拉菜单
                this.agentDropdownMenu.classList.remove('show');
                this.agentCapsule.classList.remove('active');
                // 显示提示
                this.showToast(`已切换至 ${this.getAgentDisplayName(agent)}`);
            } else {
                alert('切换引擎失败：' + data.message);
            }
        } catch (error) {
            console.error('切换AI引擎失败:', error);
            alert('切换引擎失败，请稍后重试');
        }
    }

    /**
     * 更新当前引擎显示
     */
    updateCurrentAgentDisplay(agent) {
        if (this.currentAgentName) {
            this.currentAgentName.textContent = this.getAgentDisplayName(agent);
        }
    }

    /**
     * 获取引擎显示名称
     * 优先显示用户自定义的 agent.name，如果没有则根据类型和 model 生成显示名称
     */
    getAgentDisplayName(agent) {
        // 如果 agent.name 存在且不是默认名称格式，直接使用用户自定义的名称
        if (agent.name && !agent.name.startsWith('agent_')) {
            return agent.name;
        }

        // 否则根据类型生成显示名称
        if (agent.type === 'deepseek') {
            return agent.model || 'DeepSeek';
        } else if (agent.type === 'ollama') {
            return `Ollama - ${agent.model || 'Llama2'}`;
        } else if (agent.type === 'openai') {
            return agent.model || 'OpenAI';
        } else if (agent.type === 'claude') {
            return agent.model || 'Claude';
        } else {
            // 最后回退到使用 agent.name
            return agent.name || agent.model || '未知引擎';
        }
    }

    /**
     * 获取引擎类型对应的图标
     */
    getAgentIconClass(type) {
        const iconMap = {
            'deepseek': 'fas fa-brain',
            'ollama': 'fas fa-server',
            'openai': 'fas fa-robot',
            'claude': 'fas fa-microchip'
        };
        return iconMap[type] || 'fas fa-cog';
    }

    /**
     * 加载并显示当前默认引擎
     */
    async loadCurrentAgent() {
        try {
            const response = await fetch('/api/ai/agents/default');
            const data = await response.json();

            if (data.success && this.currentAgentName) {
                // 优先显示 agent_name（用户自定义的引擎名称），如果没有则显示 model
                this.currentAgentName.textContent = data.agent_name || data.model || '未知';
            }
        } catch (error) {
            console.error('加载当前引擎失败:', error);
            if (this.currentAgentName) {
                this.currentAgentName.textContent = '加载失败';
            }
        }
    }

    /**
     * 加载选中的对话（用于首页常见问题列表）
     */
    async loadSelectedConversations() {
        try {
            const response = await fetch('/api/homepage/selected-conversations');
            const data = await response.json();

            if (data.success && data.questions && data.questions.length > 0) {
                // 获取selected_conversations元素
                const container = document.getElementById('selected_conversations');
                if (container) {
                    // 清空现有内容
                    container.innerHTML = '';

                    // 添加问题列表
                    data.questions.forEach(question => {
                        const li = document.createElement('li');
                        li.className = 'conversation-item';

                        const span = document.createElement('span');
                        span.textContent = question;

                        li.appendChild(span);
                        container.appendChild(li);

                        // 为每个新添加的元素绑定点击事件
                        li.addEventListener('click', () => {
                            const text = li.querySelector('span').textContent;
                            this.messageInput.value = text;
                            this.messageInput.focus();
                        });
                    });

                    console.log(`已加载 ${data.count} 个常见问题`);
                }
            } else {
                console.log('没有找到选中的对话，使用静态列表');
            }
        } catch (error) {
            console.error('加载选中对话失败:', error);
        }
    }

    /**
     * 安全解析URL参数
     * @returns {Object} 包含解析后参数的对象
     */
    parseUrlParams() {
        try {
            console.log('=== 解析URL参数 ===');
            console.log('当前URL:', window.location.href);

            const params = new URLSearchParams(window.location.search);
            const result = {};

            // 安全获取q参数（问题）
            if (params.has('q')) {
                const q = params.get('q');
                console.log('检测到q参数:', q);
                // 使用textContent方式避免XSS，而不是innerHTML
                // 创建一个临时元素来安全解码HTML实体
                const temp = document.createElement('div');
                temp.textContent = q;
                result.question = temp.textContent;
                console.log('解码后的问题:', result.question);
            }

            // 安全获取ai参数（AI模型）
            if (params.has('ai')) {
                const ai = params.get('ai');
                console.log('检测到ai参数:', ai);
                // 验证ai参数只包含安全字符（字母、数字、下划线、短横线）
                if (/^[a-zA-Z0-9_-]+$/.test(ai)) {
                    result.ai = ai;
                    console.log('AI模型参数有效:', result.ai);
                } else {
                    console.warn('Invalid ai parameter:', ai);
                }
            }

            console.log('解析结果:', result);
            console.log('==================');
            return result;
        } catch (error) {
            console.error('解析URL参数失败:', error);
            return {};
        }
    }

    /**
     * 处理URL参数
     * 在AI引擎列表加载完成后调用
     */
    async processUrlParams() {
        // 避免重复处理
        if (this.urlParamsProcessed) {
            console.log('URL参数已处理过，跳过');
            return;
        }
        this.urlParamsProcessed = true;

        console.log('=== 开始处理URL参数 ===');
        const params = this.parseUrlParams();

        // 如果没有有效参数，直接返回
        if (!params.question && !params.ai) {
            console.log('没有有效的URL参数');
            return;
        }

        try {
            // 1. 如果指定了AI模型，先切换AI模型
            if (params.ai) {
                console.log('查找AI模型:', params.ai);
                console.log('可用的AI模型:', this.agents.map(a => ({ name: a.name, model: a.model })));

                const agent = this.agents.find(a => a.name === params.ai || a.model === params.ai);
                if (agent) {
                    console.log('找到AI模型，切换到:', params.ai);
                    await this.selectAgent(agent);
                    // 等待切换完成
                    await new Promise(resolve => setTimeout(resolve, 500));
                } else {
                    console.warn('未找到指定的AI模型:', params.ai);
                    this.showNotification(`未找到AI模型: ${params.ai}`, 'warning');
                }
            }

            // 2. 如果有问题，填充输入框并自动提交
            if (params.question) {
                console.log('准备自动提交问题:', params.question);
                // 填充问题到输入框
                this.messageInput.value = params.question;
                this.adjustTextareaHeight();

                // 等待一段时间确保AI模型切换完成（如果有）
                await new Promise(resolve => setTimeout(resolve, 300));

                // 自动发送消息
                console.log('发送消息...');
                this.sendMessage();
            }
        } catch (error) {
            console.error('处理URL参数时出错:', error);
            this.showNotification('处理URL参数时出错', 'error');
        }
    }

    /**
     * 显示提示消息
     */
    showToast(message) {
        // 创建toast元素
        const toast = document.createElement('div');
        toast.className = 'toast-message';
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            top: 80px;
            right: 20px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            padding: 12px 24px;
            border-radius: 8px;
            z-index: 10001;
            animation: slideIn 0.3s ease;
        `;

        document.body.appendChild(toast);

        // 2秒后自动消失
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => {
                document.body.removeChild(toast);
            }, 300);
        }, 2000);
    }
}

// 全局app对象
let app;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    app = new SPAApp();
}); 