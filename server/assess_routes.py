from flask import request, jsonify, session
from functools import wraps
from typing import Dict, Any, List
import pymysql
import json
from datetime import datetime
from config import DB_CONFIG

class AssessRoutes:
    """评测系统路由管理器"""

    def __init__(self):
        pass

    def get_db_connection(self):
        """获取数据库连接"""
        return pymysql.connect(**DB_CONFIG)

    def require_admin(self, f):
        """权限验证装饰器：要求用户角色为 root 或 admin"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 检查用户是否登录
            user_id = session.get('user_id')
            if not user_id:
                return jsonify({'success': False, 'message': '请先登录'}), 401

            # 获取用户信息
            try:
                conn = self.get_db_connection()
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
                if role not in ['root', 'admin']:
                    return jsonify({'success': False, 'message': '权限不足，仅限管理员访问'}), 403

                # 通过验证，执行原函数
                return f(*args, **kwargs)

            except Exception as e:
                return jsonify({'success': False, 'message': f'权限验证失败: {str(e)}'}), 500

        return decorated_function

    def register_routes(self, app):
        """注册评测系统路由"""

        # API: 获取对话列表（分页）
        @app.route('/api/assess/dialogs', methods=['GET'])
        @self.require_admin
        def get_dialogs():
            """获取对话列表，按时间倒序，分页显示"""
            try:
                # 获取分页参数
                page = int(request.args.get('page', 1))
                page_size = int(request.args.get('page_size', 20))

                # 计算偏移量
                offset = (page - 1) * page_size

                conn = self.get_db_connection()
                cursor = conn.cursor(pymysql.cursors.DictCursor)

                # 获取总数
                cursor.execute("""
                    SELECT COUNT(*) as total
                    FROM ai_conversations
                    WHERE user_message IS NOT NULL AND user_message != ''
                """)
                total_result = cursor.fetchone()
                total_count = total_result['total']

                # 获取对话列表
                cursor.execute("""
                    SELECT
                        id,
                        user_id,
                        session_id,
                        agent_name,
                        user_message,
                        ai_response,
                        sql_query,
                        created_at,
                        status,
                        sql_success,
                        result_valid
                    FROM ai_conversations
                    WHERE user_message IS NOT NULL AND user_message != ''
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """, (page_size, offset))

                dialogs = cursor.fetchall()
                conn.close()

                # 处理ai_response JSON字段
                for dialog in dialogs:
                    if dialog.get('ai_response'):
                        try:
                            dialog['ai_response'] = json.loads(dialog['ai_response'])
                        except:
                            pass

                return jsonify({
                    'success': True,
                    'dialogs': dialogs,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size
                    }
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取对话列表失败: {str(e)}'}), 500

        # API: 获取单个对话详情
        @app.route('/api/assess/dialog/<int:dialog_id>', methods=['GET'])
        @self.require_admin
        def get_dialog_detail(dialog_id):
            """获取单个对话的完整详情"""
            try:
                conn = self.get_db_connection()
                cursor = conn.cursor(pymysql.cursors.DictCursor)

                cursor.execute("""
                    SELECT
                        id,
                        user_id,
                        session_id,
                        agent_id,
                        agent_name,
                        user_message,
                        ai_response,
                        sql_query,
                        execution_result,
                        created_at,
                        status,
                        sql_success,
                        result_valid,
                        user_feedback,
                        analysis,
                        selected
                    FROM ai_conversations
                    WHERE id = %s
                """, (dialog_id,))

                dialog = cursor.fetchone()
                conn.close()

                if not dialog:
                    return jsonify({'success': False, 'message': '对话不存在'}), 404

                # 解析JSON字段
                if dialog.get('ai_response'):
                    try:
                        dialog['ai_response'] = json.loads(dialog['ai_response'])
                    except:
                        pass

                if dialog.get('execution_result'):
                    try:
                        dialog['execution_result'] = json.loads(dialog['execution_result'])
                    except:
                        pass

                return jsonify({
                    'success': True,
                    'dialog': dialog
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取对话详情失败: {str(e)}'}), 500

        # API: 获取会话的所有对话
        @app.route('/api/assess/session/<session_id>/dialogs', methods=['GET'])
        @self.require_admin
        def get_session_dialogs(session_id):
            """获取某个会话的所有对话"""
            try:
                conn = self.get_db_connection()
                cursor = conn.cursor(pymysql.cursors.DictCursor)

                cursor.execute("""
                    SELECT
                        id,
                        user_id,
                        session_id,
                        agent_name,
                        user_message,
                        ai_response,
                        sql_query,
                        created_at,
                        status,
                        sql_success,
                        result_valid
                    FROM ai_conversations
                    WHERE session_id = %s
                    ORDER BY created_at ASC
                """, (session_id,))

                dialogs = cursor.fetchall()
                conn.close()

                # 处理ai_response JSON字段
                for dialog in dialogs:
                    if dialog.get('ai_response'):
                        try:
                            dialog['ai_response'] = json.loads(dialog['ai_response'])
                        except:
                            pass

                return jsonify({
                    'success': True,
                    'dialogs': dialogs
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取会话对话失败: {str(e)}'}), 500

        # API: 搜索对话
        @app.route('/api/assess/dialogs/search', methods=['GET'])
        @self.require_admin
        def search_dialogs():
            """搜索对话（支持按用户、会话ID、关键词搜索）"""
            try:
                # 获取搜索参数
                keyword = request.args.get('keyword', '')
                user_id = request.args.get('user_id', '')
                agent_name = request.args.get('agent_name', '')
                page = int(request.args.get('page', 1))
                page_size = int(request.args.get('page_size', 20))

                offset = (page - 1) * page_size

                conn = self.get_db_connection()
                cursor = conn.cursor(pymysql.cursors.DictCursor)

                # 构建WHERE条件
                where_conditions = ["user_message IS NOT NULL AND user_message != ''"]
                params = []

                if keyword:
                    where_conditions.append("(user_message LIKE %s OR ai_response LIKE %s)")
                    keyword_param = f'%{keyword}%'
                    params.extend([keyword_param, keyword_param])

                if user_id:
                    where_conditions.append("user_id = %s")
                    params.append(user_id)

                if agent_name:
                    where_conditions.append("agent_name = %s")
                    params.append(agent_name)

                where_clause = " AND ".join(where_conditions)

                # 获取总数
                count_query = f"""
                    SELECT COUNT(*) as total
                    FROM ai_conversations
                    WHERE {where_clause}
                """
                cursor.execute(count_query, params)
                total_result = cursor.fetchone()
                total_count = total_result['total']

                # 获取搜索结果
                search_query = f"""
                    SELECT
                        id,
                        user_id,
                        session_id,
                        agent_name,
                        user_message,
                        ai_response,
                        sql_query,
                        created_at,
                        status,
                        sql_success,
                        result_valid
                    FROM ai_conversations
                    WHERE {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """
                cursor.execute(search_query, params + [page_size, offset])
                dialogs = cursor.fetchall()
                conn.close()

                # 处理ai_response JSON字段
                for dialog in dialogs:
                    if dialog.get('ai_response'):
                        try:
                            dialog['ai_response'] = json.loads(dialog['ai_response'])
                        except:
                            pass

                return jsonify({
                    'success': True,
                    'dialogs': dialogs,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size
                    }
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'搜索失败: {str(e)}'}), 500

        # API: 获取统计信息
        @app.route('/api/assess/statistics', methods=['GET'])
        @self.require_admin
        def get_statistics():
            """获取评测系统统计信息"""
            try:
                conn = self.get_db_connection()
                cursor = conn.cursor(pymysql.cursors.DictCursor)

                # 总对话数
                cursor.execute("""
                    SELECT COUNT(*) as total_dialogs
                    FROM ai_conversations
                    WHERE user_message IS NOT NULL AND user_message != ''
                """)
                total_dialogs = cursor.fetchone()['total_dialogs']

                # 各AI引擎对话数
                cursor.execute("""
                    SELECT agent_name, COUNT(*) as count
                    FROM ai_conversations
                    WHERE user_message IS NOT NULL AND user_message != ''
                    GROUP BY agent_name
                    ORDER BY count DESC
                """)
                agent_stats = cursor.fetchall()

                # SQL成功率
                cursor.execute("""
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN sql_success = 'Yes' THEN 1 ELSE 0 END) as success_count
                    FROM ai_conversations
                    WHERE sql_query IS NOT NULL AND sql_query != ''
                """)
                sql_stats = cursor.fetchone()

                sql_success_rate = 0
                if sql_stats['total'] > 0:
                    sql_success_rate = (sql_stats['success_count'] / sql_stats['total']) * 100

                # 用户反馈统计
                cursor.execute("""
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN result_valid = 'True' THEN 1 ELSE 0 END) as valid_count
                    FROM ai_conversations
                    WHERE result_valid IS NOT NULL
                """)
                feedback_stats = cursor.fetchone()

                feedback_valid_rate = 0
                if feedback_stats['total'] > 0:
                    feedback_valid_rate = (feedback_stats['valid_count'] / feedback_stats['total']) * 100

                conn.close()

                return jsonify({
                    'success': True,
                    'statistics': {
                        'total_dialogs': total_dialogs,
                        'agent_stats': agent_stats,
                        'sql_stats': {
                            'total_with_sql': sql_stats['total'],
                            'success_count': sql_stats['success_count'],
                            'success_rate': round(sql_success_rate, 2)
                        },
                        'feedback_stats': {
                            'total_with_feedback': feedback_stats['total'],
                            'valid_count': feedback_stats['valid_count'],
                            'valid_rate': round(feedback_valid_rate, 2)
                        }
                    }
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'获取统计信息失败: {str(e)}'}), 500

        # API: 更新对话评测结果
        @app.route('/api/assess/dialog/<int:dialog_id>/evaluate', methods=['POST'])
        @self.require_admin
        def evaluate_dialog(dialog_id):
            """更新对话的评测结果"""
            try:
                data = request.get_json()
                analysis = data.get('analysis', '')
                selected = data.get('selected', '')

                conn = self.get_db_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    UPDATE ai_conversations
                    SET analysis = %s, selected = %s
                    WHERE id = %s
                """, (
                    analysis,
                    selected,
                    dialog_id
                ))

                conn.commit()
                conn.close()

                return jsonify({
                    'success': True,
                    'message': '评测结果已保存'
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'保存评测结果失败: {str(e)}'}), 500

        # API: 批量删除对话
        @app.route('/api/assess/dialogs/delete', methods=['POST'])
        @self.require_admin
        def delete_dialogs():
            """批量删除对话"""
            try:
                data = request.get_json()
                dialog_ids = data.get('dialog_ids', [])

                if not dialog_ids:
                    return jsonify({'success': False, 'message': '请选择要删除的对话'}), 400

                conn = self.get_db_connection()
                cursor = conn.cursor()

                placeholders = ','.join(['%s'] * len(dialog_ids))
                cursor.execute(f"""
                    DELETE FROM ai_conversations
                    WHERE id IN ({placeholders})
                """, dialog_ids)

                conn.commit()
                conn.close()

                return jsonify({
                    'success': True,
                    'message': f'已删除 {len(dialog_ids)} 条对话'
                })

            except Exception as e:
                return jsonify({'success': False, 'message': f'删除对话失败: {str(e)}'}), 500
