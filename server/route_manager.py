from flask import request, jsonify, session, Response
from typing import Dict, Any
from functools import wraps
from auth_manager import AuthManager
from ai_chat_manager import AIChatManager
from ai_agent import AIAgentManager
from prompt_manager import PromptManager
import json

class RouteManager:
    """路由管理器"""

    def __init__(self, auth_manager: AuthManager, ai_chat_manager: AIChatManager, ai_manager: AIAgentManager):
        self.auth_manager = auth_manager
        self.ai_chat_manager = ai_chat_manager
        self.ai_manager = ai_manager
        self.prompt_manager = PromptManager()

    def require_root(self, f):
        """权限验证装饰器：要求用户角色为 root"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 检查用户是否登录
            user_id = session.get('user_id')
            if not user_id:
                return jsonify({'success': False, 'message': '请先登录'}), 401

            # 获取用户信息
            try:
                conn = self.auth_manager.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT user_id, role FROM users WHERE user_id = %s
                """, (user_id,))
                user = cursor.fetchone()
                conn.close()

                if not user:
                    return jsonify({'success': False, 'message': '用户不存在'}), 401

                # 检查用户角色
                role = user[1]
                if role != 'root':
                    return jsonify({'success': False, 'message': '权限不足，仅限管理员访问'}), 403

                # 通过验证，执行原函数
                return f(*args, **kwargs)

            except Exception as e:
                return jsonify({'success': False, 'message': f'权限验证失败: {str(e)}'}), 500

        return decorated_function

    def register_routes(self, app):
        """注册所有路由"""

        # 认证相关路由
        @app.route('/api/auth/login', methods=['POST'])
        def login():
            """用户登录"""
            data = request.get_json()
            username = data.get('username')
            password = data.get('password')
            
            if not username or not password:
                self.auth_manager.log_user_action(None, 'login', request.remote_addr, 
                                                request.headers.get('User-Agent'), data, 'failed', '用户名和密码不能为空')
                return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
            
            success, user_info = self.auth_manager.verify_user_credentials(username, password)
            
            if success:
                # 更新登录信息
                self.auth_manager.update_user_login_info(username, request.remote_addr)
                
                # 创建会话
                session_id = self.auth_manager.create_user_session(
                    username, request.remote_addr, request.headers.get('User-Agent')
                )
                
                # 设置Flask session
                session['user_id'] = username
                session['session_id'] = session_id
                
                self.auth_manager.log_user_action(username, 'login', request.remote_addr, 
                                                request.headers.get('User-Agent'), data)
                
                return jsonify({
                    'success': True,
                    'message': '登录成功',
                    'user': user_info,
                    'session_id': session_id
                })
            else:
                self.auth_manager.log_user_action(None, 'login', request.remote_addr, 
                                                request.headers.get('User-Agent'), data, 'failed', '用户名或密码错误')
                return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
        
        @app.route('/api/auth/register', methods=['POST'])
        def register():
            """用户注册"""
            data = request.get_json()

            # 兼容前端字段名
            username = data.get('username') or data.get('user_id')
            realName = data.get('realName') or data.get('real_name')
            phone = data.get('phone') or data.get('phone_number')
            password = data.get('password')
            email = data.get('email')

            # 验证必填字段
            if not username:
                return jsonify({'success': False, 'message': '用户ID不能为空'}), 400
            if not realName:
                return jsonify({'success': False, 'message': '真实姓名不能为空'}), 400
            if not password:
                return jsonify({'success': False, 'message': '密码不能为空'}), 400

            # 构建用户数据
            user_data = {
                'user_id': username,
                'password': password,
                'phone_number': phone or '',  # 手机号可选
                'email': email or '',
                'real_name': realName,  # 使用前端传递的真实姓名
                'identity_info': None,
                'role': None  # 由 register_user 根据是否是第一个用户来决定
            }

            success, message = self.auth_manager.register_user(user_data)
            
            if success:
                self.auth_manager.log_user_action(None, 'register', request.remote_addr, 
                                                request.headers.get('User-Agent'), data)
                return jsonify({'success': True, 'message': message})
            else:
                self.auth_manager.log_user_action(None, 'register', request.remote_addr, 
                                                request.headers.get('User-Agent'), data, 'failed', message)
                return jsonify({'success': False, 'message': message}), 400
        
        @app.route('/api/auth/sms/send', methods=['POST'])
        def send_sms():
            """发送短信验证码"""
            data = request.get_json()
            phone_number = data.get('phone_number')
            
            if not phone_number:
                return jsonify({'success': False, 'message': '手机号不能为空'}), 400
            
            success, message = self.auth_manager.send_sms_code(phone_number)
            
            if success:
                self.auth_manager.log_user_action(None, 'send_sms', request.remote_addr, 
                                                request.headers.get('User-Agent'), data)
                return jsonify({'success': True, 'message': message})
            else:
                self.auth_manager.log_user_action(None, 'send_sms', request.remote_addr, 
                                                request.headers.get('User-Agent'), data, 'failed', message)
                return jsonify({'success': False, 'message': message}), 400
        
        @app.route('/api/auth/sms/login', methods=['POST'])
        def sms_login():
            """短信验证码登录"""
            data = request.get_json()
            phone_number = data.get('phone_number')
            sms_code = data.get('sms_code')
            
            if not phone_number or not sms_code:
                return jsonify({'success': False, 'message': '手机号和验证码不能为空'}), 400
            
            success, user_info = self.auth_manager.verify_sms_code(phone_number, sms_code)
            
            if success:
                # 更新登录信息
                self.auth_manager.update_user_login_info(user_info['user_id'], request.remote_addr)
                
                # 创建会话
                session_id = self.auth_manager.create_user_session(
                    user_info['user_id'], request.remote_addr, request.headers.get('User-Agent')
                )
                
                # 设置Flask session
                session['user_id'] = user_info['user_id']
                session['session_id'] = session_id
                
                self.auth_manager.log_user_action(user_info['user_id'], 'sms_login', request.remote_addr, 
                                                request.headers.get('User-Agent'), data)
                
                return jsonify({
                    'success': True,
                    'message': '登录成功',
                    'user': user_info,
                    'session_id': session_id
                })
            else:
                self.auth_manager.log_user_action(None, 'sms_login', request.remote_addr, 
                                                request.headers.get('User-Agent'), data, 'failed', '验证码错误或已过期')
                return jsonify({'success': False, 'message': '验证码错误或已过期'}), 401
        
        @app.route('/api/auth/logout', methods=['POST'])
        def logout():
            """用户注销"""
            session_id = session.get('session_id')
            user_id = session.get('user_id')
            
            if session_id:
                self.auth_manager.delete_session(session_id)
            
            # 清除Flask session
            session.clear()
            
            self.auth_manager.log_user_action(user_id, 'logout', request.remote_addr, 
                                            request.headers.get('User-Agent'), {})
            
            return jsonify({'success': True, 'message': '注销成功'})
        
        @app.route('/api/auth/check', methods=['GET'])
        def check_auth():
            """检查认证状态"""
            session_id = session.get('session_id')
            
            if session_id:
                valid, session_info = self.auth_manager.validate_session(session_id)
                if valid:
                    # 获取完整的用户信息
                    try:
                        conn = self.auth_manager.get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute("""
                            SELECT user_id, phone_number, email, real_name, role
                            FROM users WHERE user_id = %s
                        """, (session_info['user_id'],))
                        user = cursor.fetchone()
                        conn.close()
                        
                        if user:
                            return jsonify({
                                'success': True,
                                'authenticated': True,
                                'user': {
                                    'user_id': user[0],
                                    'phone_number': user[1],
                                    'email': user[2],
                                    'real_name': user[3],
                                    'role': user[4]
                                }
                            })
                    except Exception as e:
                        print(f"获取用户信息失败: {e}")
                        # 如果获取用户信息失败，至少返回基本的认证状态
                        return jsonify({
                            'success': True,
                            'authenticated': True,
                            'user': {
                                'user_id': session_info['user_id'],
                                'real_name': session_info['user_id']
                            }
                        })
            
            return jsonify({
                'success': True,
                'authenticated': False
            })
        
        # AI代理管理路由（需要 root 权限）
        @app.route('/api/ai/agents', methods=['GET'])
        @self.require_root
        def get_ai_agents():
            """获取AI代理列表"""
            try:
                conn = self.auth_manager.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, agent_name, agent_type, base_url, model, is_active, priority, created_at, updated_at
                    FROM ai_agents ORDER BY priority ASC, created_at DESC
                """)
                agents = cursor.fetchall()
                conn.close()

                return jsonify({
                    'success': True,
                    'agents': agents
                })
            except Exception as e:
                return jsonify({'success': False, 'message': f'获取AI代理失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/add', methods=['POST'])
        @self.require_root
        def add_ai_agent():
            """添加AI代理"""
            data = request.get_json()
            agent_id = data.get('id')
            agent_name = data.get('agent_name')
            api_key = data.get('api_key', '')
            agent_type = data.get('agent_type')
            base_url = data.get('base_url', '')
            model = data.get('model', '')
            priority = data.get('priority', 100)

            if not all([agent_id, agent_name, agent_type]):
                return jsonify({'success': False, 'message': '引擎ID、AI引擎名称和推理框架不能为空'}), 400

            try:
                self.ai_manager.add_agent(agent_id, agent_name, api_key, agent_type, base_url, model, priority)
                return jsonify({'success': True, 'message': 'AI引擎添加成功'})
            except Exception as e:
                return jsonify({'success': False, 'message': f'添加AI引擎失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/<agent_id>', methods=['GET'])
        @self.require_root
        def get_ai_agent(agent_id):
            """获取单个AI代理配置"""
            try:
                agent = self.ai_manager.get_agent_by_id(agent_id)
                if agent:
                    return jsonify({'success': True, 'agent': agent})
                else:
                    return jsonify({'success': False, 'message': 'AI引擎不存在'}), 404
            except Exception as e:
                return jsonify({'success': False, 'message': f'获取AI引擎失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/active', methods=['GET'])
        def get_active_agents():
            """获取已激活的AI代理列表（无需root权限）"""
            try:
                conn = self.auth_manager.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT agent_name, agent_type, model
                    FROM ai_agents WHERE is_active = 1
                    ORDER BY priority ASC
                """)
                agents = cursor.fetchall()
                conn.close()

                return jsonify({
                    'success': True,
                    'agents': [{'name': a[0], 'type': a[1], 'model': a[2]} for a in agents]
                })
            except Exception as e:
                return jsonify({'success': False, 'message': f'获取AI引擎列表失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/set-default', methods=['POST'])
        def set_default_agent():
            """设置默认AI引擎（无需登录）"""
            data = request.get_json()
            agent_name = data.get('agent_name')

            if not agent_name:
                return jsonify({'success': False, 'message': 'AI引擎名称不能为空'}), 400

            # 将默认引擎存储到session中（无需登录检查）
            session['default_agent'] = agent_name

            return jsonify({'success': True, 'message': f'已设置 {agent_name} 为默认引擎'})

        @app.route('/api/ai/agents/default', methods=['GET'])
        def get_default_agent():
            """获取当前默认AI引擎"""
            try:
                # 从session获取默认引擎
                agent_name = session.get('default_agent')

                # 如果session中没有，返回系统默认的优先级最高的引擎
                if not agent_name:
                    conn = self.auth_manager.get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT agent_name, model
                        FROM ai_agents WHERE is_active = 1
                        ORDER BY priority ASC
                        LIMIT 1
                    """)
                    result = cursor.fetchone()
                    conn.close()

                    if result:
                        return jsonify({
                            'success': True,
                            'agent_name': result[0],
                            'model': result[1]
                        })
                    else:
                        return jsonify({'success': False, 'message': '没有可用的AI引擎'}), 404
                else:
                    # 验证引擎是否存在且激活
                    conn = self.auth_manager.get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT agent_name, model
                        FROM ai_agents WHERE agent_name = %s AND is_active = 1
                    """, (agent_name,))
                    result = cursor.fetchone()
                    conn.close()

                    if result:
                        return jsonify({
                            'success': True,
                            'agent_name': result[0],
                            'model': result[1]
                        })
                    else:
                        # 如果设置的引擎不存在，清除session并返回系统默认
                        session.pop('default_agent', None)
                        return jsonify({'success': False, 'message': '设置的引擎不存在'}), 404

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取默认引擎失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/update', methods=['POST'])
        @self.require_root
        def update_ai_agent():
            """更新AI代理"""
            data = request.get_json()
            agent_id = data.get('id')
            agent_name = data.get('agent_name')
            api_key = data.get('api_key', '')
            agent_type = data.get('agent_type')
            base_url = data.get('base_url', '')
            model = data.get('model', '')
            priority = data.get('priority', 100)

            if not agent_id:
                return jsonify({'success': False, 'message': 'AI引擎ID不能为空'}), 400

            if not all([agent_name, agent_type]):
                return jsonify({'success': False, 'message': 'AI引擎名称和推理框架不能为空'}), 400

            try:
                self.ai_manager.update_agent(agent_id, agent_name, api_key, agent_type, base_url, model, priority)
                return jsonify({'success': True, 'message': 'AI引擎更新成功'})
            except Exception as e:
                return jsonify({'success': False, 'message': f'更新AI引擎失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/toggle', methods=['POST'])
        @self.require_root
        def toggle_ai_agent():
            """切换AI代理状态"""
            data = request.get_json()
            agent_name = data.get('agent_name')
            
            if not agent_name:
                return jsonify({'success': False, 'message': '代理名称不能为空'}), 400
            
            try:
                conn = self.auth_manager.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE ai_agents SET is_active = NOT is_active WHERE agent_name = %s
                """, (agent_name,))
                conn.commit()
                conn.close()
                
                # 重新加载代理
                self.ai_manager._load_agents()
                
                return jsonify({'success': True, 'message': 'AI代理状态切换成功'})
            except Exception as e:
                return jsonify({'success': False, 'message': f'切换AI代理状态失败: {str(e)}'}), 500

        @app.route('/api/ai/agents/delete', methods=['POST'])
        @self.require_root
        def delete_ai_agent():
            """删除AI代理"""
            data = request.get_json()
            agent_name = data.get('agent_name')
            
            if not agent_name:
                return jsonify({'success': False, 'message': '代理名称不能为空'}), 400
            
            try:
                conn = self.auth_manager.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM ai_agents WHERE agent_name = %s", (agent_name,))
                conn.commit()
                conn.close()
                
                # 从内存中删除代理
                if agent_name in self.ai_manager.agents:
                    del self.ai_manager.agents[agent_name]
                
                return jsonify({'success': True, 'message': 'AI代理删除成功'})
            except Exception as e:
                return jsonify({'success': False, 'message': f'删除AI代理失败: {str(e)}'}), 500
        
        # AI对话路由
        @app.route('/api/ai/chat', methods=['POST'])
        def ai_chat():
            """AI对话接口"""
            data = request.get_json()
            message = data.get('message')
            session_id = data.get('session_id')
            user_id = session.get('user_id')
            agent_name = data.get('agent_name')  # 可选，指定使用的AI引擎

            # 如果没有指定引擎，从session获取默认引擎
            if not agent_name:
                agent_name = session.get('default_agent')

            result = self.ai_chat_manager.process_chat(message, session_id, user_id, agent_name)

            if result['success']:
                return jsonify(result)
            else:
                return jsonify(result), 500

        @app.route('/api/ai/chat/stream', methods=['POST'])
        def ai_chat_stream():
            """AI对话流式接口"""
            data = request.get_json()
            message = data.get('message')
            session_id = data.get('session_id')
            user_id = session.get('user_id')
            agent_name = data.get('agent_name')  # 可选，指定使用的AI引擎

            # 如果没有指定引擎，从session获取默认引擎
            if not agent_name:
                agent_name = session.get('default_agent')

            def generate():
                for chunk in self.ai_chat_manager.process_chat_stream(message, session_id, user_id, agent_name):
                    if 'error' in chunk:
                        yield f"data: {json.dumps({'error': chunk['error']})}\n\n"
                    elif 'content' in chunk:
                        yield f"data: {json.dumps({'content': chunk['content'], 'type': 'content'})}\n\n"
                    elif 'response' in chunk:
                        yield f"data: {json.dumps({'response': chunk['response'], 'type': 'complete', 'llm': chunk.get('llm', '')})}\n\n"

            return Response(generate(), mimetype='text/plain')
        
        @app.route('/api/ai/execute-sql', methods=['POST'])
        def execute_sql():
            """执行SQL查询"""
            data = request.get_json()
            sql_query = data.get('sql_query')
            session_id = data.get('session_id')

            result = self.ai_chat_manager.execute_sql(sql_query, session_id)

            if result['success']:
                return jsonify(result)
            else:
                return jsonify(result), 500

        @app.route('/api/ai/submit-feedback', methods=['POST'])
        def submit_feedback():
            """提交用户反馈"""
            data = request.get_json()
            session_id = data.get('session_id')
            result_valid = data.get('result_valid')
            user_feedback = data.get('user_feedback', '')

            result = self.ai_chat_manager.update_user_feedback(session_id, result_valid, user_feedback)

            if result['success']:
                return jsonify(result)
            else:
                return jsonify(result), 500

        # 会话管理路由
        @app.route('/api/session/info', methods=['GET'])
        def get_session_info():
            """获取会话信息"""
            session_id = request.args.get('session_id')
            if not session_id:
                return jsonify({'success': False, 'message': '会话ID不能为空'}), 400
            
            session_info = self.ai_chat_manager.get_session_info(session_id)
            if session_info:
                return jsonify({'success': True, 'session': session_info})
            else:
                return jsonify({'success': False, 'message': '会话不存在'}), 404
        
        @app.route('/api/session/cleanup', methods=['POST'])
        def cleanup_sessions():
            """清理过期会话"""
            self.ai_chat_manager.cleanup_expired_sessions()
            return jsonify({'success': True, 'message': '过期会话清理完成'})

        # 首页选中的对话路由
        @app.route('/api/homepage/selected-conversations', methods=['GET'])
        def get_selected_conversations():
            """获取选中的对话（用于首页常见问题列表）"""
            try:
                import pymysql
                from config import DB_CONFIG

                conn = pymysql.connect(**DB_CONFIG)
                cursor = conn.cursor()

                # 查询选中的对话（简化版本，不做排序）
                cursor.execute("""
                    SELECT DISTINCT user_message
                    FROM ai_conversations
                    WHERE selected = 'Yes'
                    LIMIT 5
                """)

                results = cursor.fetchall()
                conn.close()

                # 提取问题列表
                selected_questions = [row[0] for row in results if row[0]]

                # 默认问题（如果不足5条）
                default_questions = [
                    "请按年份统计引种植物的科的数量、属的数量、物种数量？",
                    "请统计引种人引种物种数量给出排行榜（前10个）？",
                    "请给出植物园总共的科、属、种的总体数量"
                ]

                # 如果选中问题不足5条，用默认问题补充
                if len(selected_questions) < 5:
                    # 添加默认问题直到达到5条
                    for default_q in default_questions:
                        if len(selected_questions) >= 5:
                            break
                        if default_q not in selected_questions:
                            selected_questions.append(default_q)

                # 确保返回不超过5条
                selected_questions = selected_questions[:5]

                return jsonify({
                    'success': True,
                    'questions': selected_questions,
                    'count': len(selected_questions)
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取选中对话失败: {str(e)}'}), 500

        # 提示词管理路由（需要 root 权限）
        @app.route('/api/prompts', methods=['GET'])
        @self.require_root
        def get_prompts():
            """获取提示词列表"""
            try:
                category = request.args.get('category', 'system')
                prompts = self.prompt_manager.list_prompts(category)
                return jsonify({
                    'success': True,
                    'prompts': prompts
                })
            except Exception as e:
                return jsonify({'success': False, 'message': f'获取提示词列表失败: {str(e)}'}), 500

        @app.route('/api/prompts/<prompt_name>', methods=['GET'])
        @self.require_root
        def get_prompt_detail(prompt_name):
            """获取提示词详情"""
            try:
                category = request.args.get('category', 'system')
                prompt_info = self.prompt_manager.get_prompt_info(prompt_name, category)
                if prompt_info:
                    return jsonify({
                        'success': True,
                        'prompt': prompt_info
                    })
                else:
                    return jsonify({'success': False, 'message': '提示词不存在'}), 404
            except Exception as e:
                return jsonify({'success': False, 'message': f'获取提示词失败: {str(e)}'}), 500

        @app.route('/api/prompts/update', methods=['POST'])
        @self.require_root
        def update_prompt():
            """更新提示词"""
            try:
                data = request.get_json()
                prompt_name = data.get('prompt_name')
                content = data.get('content')
                category = data.get('category', 'system')
                backup = data.get('backup', True)

                if not prompt_name or content is None:
                    return jsonify({'success': False, 'message': '提示词名称和内容不能为空'}), 400

                result = self.prompt_manager.update_prompt(prompt_name, content, category, backup)

                if result['success']:
                    # 重新加载ai_chat_manager中的提示词缓存
                    self.ai_chat_manager.prompt_manager.reload_prompt(prompt_name, category)
                    return jsonify(result)
                else:
                    return jsonify(result), 500

            except Exception as e:
                return jsonify({'success': False, 'message': f'更新提示词失败: {str(e)}'}), 500

        @app.route('/api/prompts/reload', methods=['POST'])
        @self.require_root
        def reload_prompt():
            """重新加载提示词"""
            try:
                data = request.get_json()
                prompt_name = data.get('prompt_name')
                category = data.get('category', 'system')

                if prompt_name:
                    # 重新加载指定提示词
                    self.prompt_manager.reload_prompt(prompt_name, category)
                    self.ai_chat_manager.prompt_manager.reload_prompt(prompt_name, category)
                    return jsonify({'success': True, 'message': f'提示词 {prompt_name} 重新加载成功'})
                else:
                    # 清除所有缓存
                    self.prompt_manager.clear_cache()
                    self.ai_chat_manager.prompt_manager.clear_cache()
                    return jsonify({'success': True, 'message': '所有提示词缓存已清除'})

            except Exception as e:
                return jsonify({'success': False, 'message': f'重新加载提示词失败: {str(e)}'}), 500 