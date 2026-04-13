// 登录页面JavaScript
class LoginManager {
    constructor() {
        this.init();
        this.bindEvents();
        this.checkAuthStatus();
    }

    init() {
        // 获取DOM元素
        this.tabBtns = document.querySelectorAll('.tab-btn');
        this.forms = document.querySelectorAll('.login-form');
        this.passwordForm = document.getElementById('passwordForm');
        this.smsForm = document.getElementById('smsForm');
        this.registerForm = document.getElementById('registerForm');
        
        // 按钮元素
        this.passwordLoginBtn = document.getElementById('passwordLoginBtn');
        this.smsLoginBtn = document.getElementById('smsLoginBtn');
        this.registerBtn = document.getElementById('registerBtn');
        this.sendSmsBtn = document.getElementById('sendSmsBtn');
        
        // 输入框元素
        this.usernameInput = document.getElementById('username');
        this.passwordInput = document.getElementById('password');
        this.phoneInput = document.getElementById('phone');
        this.smsCodeInput = document.getElementById('smsCode');
        
        // 注册表单元素
        this.regUsernameInput = document.getElementById('regUsername');
        this.regRealNameInput = document.getElementById('regRealName');
        this.regPasswordInput = document.getElementById('regPassword');
        this.regConfirmPasswordInput = document.getElementById('regConfirmPassword');
        this.regPhoneInput = document.getElementById('regPhone');
        this.regEmailInput = document.getElementById('regEmail');
        
        // 链接元素
        this.showRegisterLink = document.getElementById('showRegister');
        this.showLoginLink = document.getElementById('showLogin');
        
        // 倒计时相关
        this.countdownInterval = null;
        this.countdownText = this.sendSmsBtn.querySelector('.countdown');
        this.btnText = this.sendSmsBtn.querySelector('.btn-text');
    }

    bindEvents() {
        // 标签页切换
        this.tabBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.switchTab(e.target.dataset.tab);
            });
        });

        // 密码登录
        this.passwordLoginBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.handlePasswordLogin();
        });

        // 短信登录
        this.smsLoginBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.handleSmsLogin();
        });

        // 发送短信验证码
        this.sendSmsBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.handleSendSms();
        });

        // 注册
        this.registerBtn.addEventListener('click', (e) => {
            e.preventDefault();
            this.handleRegister();
        });

        // 显示注册表单
        this.showRegisterLink.addEventListener('click', (e) => {
            e.preventDefault();
            this.showRegisterForm();
        });

        // 显示登录表单
        this.showLoginLink.addEventListener('click', (e) => {
            e.preventDefault();
            this.showLoginForm();
        });

        // 回车键登录
        this.passwordForm.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.handlePasswordLogin();
            }
        });

        this.smsForm.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.handleSmsLogin();
            }
        });

        this.registerForm.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.handleRegister();
            }
        });
    }

    switchTab(tabName) {
        // 更新标签页状态
        this.tabBtns.forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.tab === tabName) {
                btn.classList.add('active');
            }
        });

        // 更新表单显示
        this.forms.forEach(form => {
            form.classList.remove('active');
        });

        if (tabName === 'password') {
            this.passwordForm.classList.add('active');
        } else if (tabName === 'sms') {
            this.smsForm.classList.add('active');
        }
    }

    showRegisterForm() {
        this.forms.forEach(form => {
            form.classList.remove('active');
        });
        this.registerForm.style.display = 'block';
        this.registerForm.classList.add('active');
        
        // 隐藏标签页
        document.querySelector('.login-tabs').style.display = 'none';
    }

    showLoginForm() {
        this.registerForm.style.display = 'none';
        this.registerForm.classList.remove('active');
        document.querySelector('.login-tabs').style.display = 'flex';
        this.switchTab('password');
    }

    async handlePasswordLogin() {
        const username = this.usernameInput.value.trim();
        const password = this.passwordInput.value.trim();

        if (!this.validatePasswordForm(username, password)) {
            return;
        }

        this.setButtonLoading(this.passwordLoginBtn, true);

        try {
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ username, password })
            });

            const data = await response.json();

            if (data.success) {
                this.showMessage('登录成功！正在跳转...', 'success');
                setTimeout(() => {
                    window.location.href = '/';
                }, 1500);
            } else {
                this.showMessage(data.message || '登录失败', 'error');
            }
        } catch (error) {
            this.showMessage('网络错误，请稍后重试', 'error');
        } finally {
            this.setButtonLoading(this.passwordLoginBtn, false);
        }
    }

    async handleSmsLogin() {
        const phone = this.phoneInput.value.trim();
        const code = this.smsCodeInput.value.trim();

        if (!this.validateSmsForm(phone, code)) {
            return;
        }

        this.setButtonLoading(this.smsLoginBtn, true);

        try {
            const response = await fetch('/api/auth/sms/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ phone_number: phone, sms_code: code })
            });

            const data = await response.json();

            if (data.success) {
                this.showMessage('登录成功！正在跳转...', 'success');
                setTimeout(() => {
                    window.location.href = '/';
                }, 1500);
            } else {
                this.showMessage(data.message || '登录失败', 'error');
            }
        } catch (error) {
            this.showMessage('网络错误，请稍后重试', 'error');
        } finally {
            this.setButtonLoading(this.smsLoginBtn, false);
        }
    }

    async handleSendSms() {
        const phone = this.phoneInput.value.trim();

        if (!this.validatePhone(phone)) {
            return;
        }

        this.setButtonLoading(this.sendSmsBtn, true);

        try {
            const response = await fetch('/api/auth/sms/send', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ phone_number: phone })
            });

            const data = await response.json();

            if (data.success) {
                this.showMessage('验证码已发送', 'success');
                this.startCountdown();
            } else {
                this.showMessage(data.message || '发送失败', 'error');
            }
        } catch (error) {
            this.showMessage('网络错误，请稍后重试', 'error');
        } finally {
            this.setButtonLoading(this.sendSmsBtn, false);
        }
    }

    async handleRegister() {
        const username = this.regUsernameInput.value.trim();
        const realName = this.regRealNameInput.value.trim();
        const password = this.regPasswordInput.value.trim();
        const confirmPassword = this.regConfirmPasswordInput.value.trim();
        const phone = this.regPhoneInput.value.trim();
        const email = this.regEmailInput.value.trim();

        if (!this.validateRegisterForm(username, realName, password, confirmPassword, phone, email)) {
            return;
        }

        this.setButtonLoading(this.registerBtn, true);

        try {
            const response = await fetch('/api/auth/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ username, realName, password, phone, email })
            });

            const data = await response.json();

            if (data.success) {
                this.showMessage('注册成功！请登录', 'success');
                setTimeout(() => {
                    this.showLoginForm();
                }, 1500);
            } else {
                this.showMessage(data.message || '注册失败', 'error');
            }
        } catch (error) {
            this.showMessage('网络错误，请稍后重试', 'error');
        } finally {
            this.setButtonLoading(this.registerBtn, false);
        }
    }

    validatePasswordForm(username, password) {
        if (!username) {
            this.showMessage('请输入用户ID', 'error');
            return false;
        }
        if (!password) {
            this.showMessage('请输入密码', 'error');
            return false;
        }
        return true;
    }

    validateSmsForm(phone, code) {
        if (!this.validatePhone(phone)) {
            return false;
        }
        if (!code) {
            this.showMessage('请输入验证码', 'error');
            return false;
        }
        if (code.length !== 6) {
            this.showMessage('验证码应为6位数字', 'error');
            return false;
        }
        return true;
    }

    validatePhone(phone) {
        if (!phone) {
            this.showMessage('请输入手机号', 'error');
            return false;
        }
        const phoneRegex = /^1[3-9]\d{9}$/;
        if (!phoneRegex.test(phone)) {
            this.showMessage('请输入正确的手机号', 'error');
            return false;
        }
        return true;
    }

    validateRegisterForm(username, realName, password, confirmPassword, phone, email) {
        if (!username) {
            this.showMessage('请输入用户ID', 'error');
            return false;
        }
        if (username.length < 3) {
            this.showMessage('用户ID至少3个字符', 'error');
            return false;
        }
        if (!realName) {
            this.showMessage('请输入真实姓名', 'error');
            return false;
        }
        if (!password) {
            this.showMessage('请输入密码', 'error');
            return false;
        }
        if (password.length < 6) {
            this.showMessage('密码至少6个字符', 'error');
            return false;
        }
        if (password !== confirmPassword) {
            this.showMessage('两次输入的密码不一致', 'error');
            return false;
        }
        if (phone && !this.validatePhone(phone)) {
            return false;
        }
        if (email && !this.validateEmail(email)) {
            this.showMessage('请输入正确的邮箱地址', 'error');
            return false;
        }
        return true;
    }

    validateEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    setButtonLoading(button, loading) {
        if (loading) {
            button.classList.add('loading');
            button.disabled = true;
        } else {
            button.classList.remove('loading');
            button.disabled = false;
        }
    }

    startCountdown() {
        let countdown = 60;
        this.sendSmsBtn.disabled = true;
        this.btnText.style.display = 'none';
        this.countdownText.style.display = 'inline';
        this.countdownText.textContent = `${countdown}s`;

        this.countdownInterval = setInterval(() => {
            countdown--;
            this.countdownText.textContent = `${countdown}s`;
            
            if (countdown <= 0) {
                clearInterval(this.countdownInterval);
                this.sendSmsBtn.disabled = false;
                this.btnText.style.display = 'inline';
                this.countdownText.style.display = 'none';
            }
        }, 1000);
    }

    showMessage(message, type) {
        // 移除之前的消息
        const existingMessage = document.querySelector('.error-message, .success-message');
        if (existingMessage) {
            existingMessage.remove();
        }

        // 创建新消息
        const messageDiv = document.createElement('div');
        messageDiv.className = `${type}-message`;
        messageDiv.textContent = message;

        // 插入到表单前面
        const activeForm = document.querySelector('.login-form.active');
        activeForm.insertBefore(messageDiv, activeForm.firstChild);

        // 3秒后自动移除
        setTimeout(() => {
            if (messageDiv.parentNode) {
                messageDiv.remove();
            }
        }, 3000);
    }

    async checkAuthStatus() {
        try {
            const response = await fetch('/api/auth/check');
            const data = await response.json();
            
            if (data.success && data.authenticated) {
                // 已登录，跳转到主页
                window.location.href = '/';
            }
        } catch (error) {
            console.log('检查登录状态失败:', error);
        }
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    new LoginManager();
}); 