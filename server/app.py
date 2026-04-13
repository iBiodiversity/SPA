from flask import Flask, send_from_directory, request, jsonify, session, Response
import os
import json
import pymysql
import hashlib
import random
import time
import uuid
from datetime import datetime, timedelta
import re

from config import DB_CONFIG, Config
from ai_agent import AIAgentManager
from session_manager import SessionManager
from auth_manager import AuthManager
from ai_chat_manager import AIChatManager
from route_manager import RouteManager
from assess_routes import AssessRoutes

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY  # 用于session加密

# 设置静态文件目录
app.static_folder = '../public'

# 数据库连接函数
def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

# 初始化管理器
ai_manager = AIAgentManager()
session_manager = SessionManager(ai_manager)
auth_manager = AuthManager()
ai_chat_manager = AIChatManager(ai_manager, session_manager)
route_manager = RouteManager(auth_manager, ai_chat_manager, ai_manager)
assess_routes = AssessRoutes()

# 注册路由
route_manager.register_routes(app)
assess_routes.register_routes(app)

# 静态文件路由
@app.route('/')
def index():
    """主页路由"""
    return send_from_directory('../public', 'index.html')

@app.route('/ai-config')
def ai_config():
    """AI配置页面路由"""
    return send_from_directory('../public', 'ai-config.html')

@app.route('/assess')
def assess():
    """AI对话评测系统页面路由"""
    return send_from_directory('../public', 'assess.html')

@app.route('/login')
def login_page():
    """登录页面路由"""
    return send_from_directory('../public', 'login.html')

@app.route('/logout')
def logout_page():
    """注销页面路由"""
    return send_from_directory('../public', 'logout.html')

@app.route('/<path:filename>')
def static_files(filename):
    """处理所有静态文件请求"""
    return send_from_directory('../public', filename)

@app.route('/css/<path:filename>')
def css_files(filename):
    """处理CSS文件请求"""
    return send_from_directory('../public/css', filename)

@app.route('/js/<path:filename>')
def js_files(filename):
    """处理JavaScript文件请求"""
    return send_from_directory('../public/js', filename)

if __name__ == '__main__':
    print("启动SPA智能保育专家服务器...")
    print("服务器地址: http://localhost:8003")
    print("按 Ctrl+C 停止服务器")
    
    # 启动Flask应用，监听8003端口
    app.run(
        host='0.0.0.0',  # 允许外部访问
        port=8003,        # 监听8003端口
        debug=True,       # 开发模式，自动重载
        threaded=True     # 启用多线程
    ) 