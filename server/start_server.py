#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SPA智能保育专家系统启动脚本
"""

import os
import sys
import subprocess

def check_dependencies():
    """检查依赖"""
    try:
        import flask
        import pymysql
        import requests
        print("✓ 所有依赖已安装")
        return True
    except ImportError as e:
        print(f"✗ 缺少依赖: {e}")
        print("请运行: pip install flask pymysql requests")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("SPA智能保育专家系统启动器")
    print("=" * 50)

    # 检查依赖
    if not check_dependencies():
        return

    # 数据库已初始化，跳过此步骤
    print("\n跳过数据库初始化（数据库已配置）")

    print("\n启动服务器...")
    print("服务器地址: http://localhost:8003")
    print("AI配置页面: http://localhost:8003/ai-config")
    print("按 Ctrl+C 停止服务器")
    print("=" * 50)
    
    # 启动Flask应用
    try:
        from app import app
        app.run(
            host='0.0.0.0',
            port=8003,
            debug=True,
            threaded=True
        )
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"启动服务器失败: {e}")

if __name__ == '__main__':
    main() 