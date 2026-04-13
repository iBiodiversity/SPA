import json
import uuid
import re
import os
from typing import Dict, Any, Optional, Generator, Tuple
import pymysql
from config import DB_CONFIG
from ai_agent import AIAgentManager, AIAgent
from session_manager import SessionManager
from prompt_manager import PromptManager

class AIChatManager:
    """AI对话管理器"""
    
    def __init__(self, ai_manager: AIAgentManager, session_manager: SessionManager):
        self.ai_manager = ai_manager
        self.session_manager = session_manager
        self.prompt_manager = PromptManager()
    
    def parse_think_and_json(self, content: str) -> Tuple[Optional[str], Dict[str, Any]]:
        """
        解析AI响应中的think标签和JSON内容
        注意：think标签内容将被直接丢弃，不会保存到响应或返回给前端

        Args:
            content: AI返回的完整内容

        Returns:
            (None, parsed_json) - 第一个返回值始终为None，第二个是解析后的JSON
        """
        think_content = None
        json_content = content

        # 尝试提取think标签内容
        think_pattern = r'<think>(.*?)</think>'
        think_match = re.search(think_pattern, content, re.DOTALL)

        if think_match:
            think_content = think_match.group(1).strip()
            # 移除think标签，获取剩余的JSON内容
            json_content = re.sub(think_pattern, '', content, flags=re.DOTALL).strip()

        # 尝试解析JSON
        try:
            parsed_json = json.loads(json_content)
        except json.JSONDecodeError:
            # 如果直接解析失败，尝试查找JSON对象
            # 查找第一个{到最后一个}
            start_idx = json_content.find('{')
            end_idx = json_content.rfind('}') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_str = json_content[start_idx:end_idx]
                try:
                    parsed_json = json.loads(json_str)
                except json.JSONDecodeError:
                    # 如果还是失败，返回原始内容作为explanation
                    parsed_json = {
                        "user_intent": "AI响应",
                        "sql_query": None,
                        "explanation": json_content
                    }
            else:
                parsed_json = {
                    "user_intent": "AI响应",
                    "sql_query": None,
                    "explanation": json_content
                }

        # think内容始终丢弃，不添加到响应中
        # 如果检测到think标签被移除，记录日志但不返回
        if think_content:
            print(f"[Think] 已丢弃think标签内容（长度: {len(think_content)}字符）")

        return None, parsed_json

    def get_db_schema(self) -> str:
        """获取数据库模式"""
        try:
            # 数据库schema文件位置：prompts/system/DBSchema.txt
            schema_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'prompts',
                'system',
                'DBSchema.txt'
            )

            with open(schema_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            raise Exception(f"读取数据库模式失败: {str(e)}")
    
    def build_system_prompt(self, db_schema: str) -> str:
        """构建系统提示词"""
        try:
            # 从PromptManager获取提示词
            return self.prompt_manager.get_prompt(
                'sql_assistant',
                category='system',
                db_schema=db_schema
            )
        except Exception as e:
            # 如果读取失败，返回基础提示词
            print(f"读取提示词文件失败，使用默认提示词: {e}")
            return f"""你是一个专业的数据库查询助手。

数据库结构如下：
{db_schema}

请按照以下JSON格式回复：
{{
    "user_intent": "用户意图解释",
    "sql_query": "生成的SQL查询语句",
    "explanation": "SQL查询说明",
    "visualCode": "ECharts可视化代码（如果数据适合可视化，否则为空字符串）"
}}"""
    
    def process_chat(self, message: str, session_id: str, user_id: Optional[str] = None, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """处理AI对话"""
        if not message:
            return {'success': False, 'message': '消息不能为空'}

        # 获取AI代理（如果指定了agent_name则使用指定的，否则使用默认的）
        if agent_name:
            agent = self.ai_manager.get_agent(agent_name)
            if not agent:
                return {'success': False, 'message': f'指定的AI引擎 {agent_name} 不可用'}
        else:
            agent = self.ai_manager.get_default_agent()
            if not agent:
                return {'success': False, 'message': '没有可用的AI代理'}
        
        try:
            # 获取数据库模式
            db_schema = self.get_db_schema()
            system_prompt = self.build_system_prompt(db_schema)
            
            # 添加用户消息到会话
            self.session_manager.add_user_message(session_id, message, user_id)
            
            # 获取对话历史
            conversation_history = self.session_manager.get_conversation_history(session_id)
            
            # 发送消息到AI
            response = agent.send_message(message, system_prompt, conversation_history)
            
            if 'error' in response:
                return {'success': False, 'message': f'AI服务错误: {response["error"]}'}
            
            ai_content = response.get('choices', [{}])[0].get('message', {}).get('content', '')

            # 解析think标签和JSON响应
            think_content, ai_response = self.parse_think_and_json(ai_content)
            
            # 添加AI响应到会话
            self.session_manager.add_assistant_message(session_id, ai_content)
            
            # 检查是否需要会话摘要
            current_session = self.session_manager.get_or_create_session(session_id, user_id)
            if current_session.total_chars > self.session_manager.max_conversation_chars:
                # 进行会话摘要
                self.session_manager.summarize_conversation(session_id)
            
            # 保存会话到数据库
            self.session_manager.save_session_to_db(current_session)

            # 记录对话历史
            self._log_conversation(user_id, session_id, message, ai_response, agent.get_agent_name(), agent)

            return {
                'success': True,
                'response': ai_response,
                'session_id': session_id,
                'llm': agent.get_model_name()
            }
            
        except Exception as e:
            return {'success': False, 'message': f'处理失败: {str(e)}'}
    
    def process_chat_stream(self, message: str, session_id: str, user_id: Optional[str] = None, agent_name: Optional[str] = None) -> Generator[Dict[str, Any], None, None]:
        """处理AI对话流式响应"""
        if not message:
            yield {'error': '消息不能为空'}
            return

        # 获取AI代理（如果指定了agent_name则使用指定的，否则使用默认的）
        if agent_name:
            agent = self.ai_manager.get_agent(agent_name)
            if not agent:
                yield {'error': f'指定的AI引擎 {agent_name} 不可用'}
                return
        else:
            agent = self.ai_manager.get_default_agent()
            if not agent:
                yield {'error': '没有可用的AI代理'}
                return

        # 获取模型名称
        model_name = agent.get_model_name()

        try:
            # 获取数据库模式
            db_schema = self.get_db_schema()
            system_prompt = self.build_system_prompt(db_schema)

            # 添加用户消息到会话
            self.session_manager.add_user_message(session_id, message, user_id)

            # 获取对话历史
            conversation_history = self.session_manager.get_conversation_history(session_id)

            full_response = ""
            for chunk in agent.send_message_stream(message, system_prompt, conversation_history):
                if 'error' in chunk:
                    yield {'error': chunk['error']}
                    return

                if 'choices' in chunk and chunk['choices']:
                    delta = chunk['choices'][0].get('delta', {})
                    content = delta.get('content', '')
                    if content:
                        full_response += content
                        yield {'content': content, 'type': 'content'}

            # 尝试解析完整的JSON响应
            if full_response.strip():
                # 使用新的解析函数处理think标签
                think_content, ai_response = self.parse_think_and_json(full_response)
                yield {'response': ai_response, 'type': 'complete', 'llm': model_name}
            else:
                ai_response = {
                    "user_intent": "AI响应",
                    "sql_query": None,
                    "explanation": "AI没有返回有效响应"
                }
                yield {'response': ai_response, 'type': 'complete', 'llm': model_name}

            # 添加AI响应到会话
            self.session_manager.add_assistant_message(session_id, full_response)

            # 检查是否需要会话摘要
            current_session = self.session_manager.get_or_create_session(session_id, user_id)
            if current_session.total_chars > self.session_manager.max_conversation_chars:
                # 进行会话摘要
                self.session_manager.summarize_conversation(session_id)

            # 保存会话到数据库
            self.session_manager.save_session_to_db(current_session)

            # 记录对话历史
            self._log_conversation(user_id, session_id, message, ai_response, agent.get_agent_name(), agent)

        except Exception as e:
            yield {'error': str(e)}
    
    def execute_sql(self, sql_query: str, session_id: str = None) -> Dict[str, Any]:
        """执行SQL查询"""
        if not sql_query:
            return {'success': False, 'message': 'SQL查询不能为空'}

        # 安全检查：只允许SELECT语句
        sql_upper = sql_query.strip().upper()
        if not sql_upper.startswith('SELECT'):
            error_msg = '只允许执行SELECT查询语句'
            if session_id:
                self._update_conversation_after_sql(session_id, sql_query, None, False, False, error_msg)
            return {'success': False, 'message': error_msg}

        try:
            # 连接到bgdata数据库
            bgdata_config = DB_CONFIG.copy()
            bgdata_config['database'] = 'bgdata'
            conn = pymysql.connect(**bgdata_config)
            cursor = conn.cursor(pymysql.cursors.DictCursor)

            cursor.execute(sql_query)
            results = cursor.fetchall()

            # 获取列名
            columns = [desc[0] for desc in cursor.description] if cursor.description else []

            conn.close()

            # 更新对话记录
            if session_id:
                result_json = json.dumps({'data': results, 'columns': columns, 'row_count': len(results)}, ensure_ascii=False)
                self._update_conversation_after_sql(session_id, sql_query, result_json, True, True, None)

            return {
                'success': True,
                'data': results,
                'columns': columns,
                'row_count': len(results)
            }

        except Exception as e:
            error_msg = f'SQL执行失败: {str(e)}'
            if session_id:
                self._update_conversation_after_sql(session_id, sql_query, None, False, False, error_msg)
            return {'success': False, 'message': error_msg}

    def _update_conversation_after_sql(self, session_id: str, sql_query: str,
                                       execution_result: str = None, sql_success: bool = False,
                                       result_valid: bool = False, error_message: str = None):
        """在SQL执行后更新对话记录"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # 准备更新数据
            execution_result_value = execution_result if execution_result is not None else (error_message or '')
            sql_success_value = 'Yes' if sql_success else 'No'
            result_valid_value = 'True' if result_valid else 'False'

            # 更新该会话中最近一条包含此SQL查询的记录
            cursor.execute("""
                UPDATE ai_conversations
                SET execution_result = %s,
                    sql_success = %s,
                    result_valid = %s
                WHERE session_id = %s
                  AND sql_query IS NOT NULL
                  AND sql_query != ''
                ORDER BY id DESC
                LIMIT 1
            """, (
                execution_result_value,
                sql_success_value,
                result_valid_value,
                session_id
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f"更新对话记录失败: {e}")

    def update_user_feedback(self, session_id: str, result_valid: bool, user_feedback: str = '') -> Dict[str, Any]:
        """更新用户反馈"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()

            # 准备更新数据
            result_valid_value = 'True' if result_valid else 'False'

            # 更新该会话中最近一条包含SQL查询的记录
            cursor.execute("""
                UPDATE ai_conversations
                SET result_valid = %s,
                    user_feedback = %s
                WHERE session_id = %s
                  AND sql_query IS NOT NULL
                  AND sql_query != ''
                ORDER BY id DESC
                LIMIT 1
            """, (
                result_valid_value,
                user_feedback,
                session_id
            ))

            conn.commit()
            conn.close()

            return {'success': True, 'message': '反馈已保存'}

        except Exception as e:
            print(f"更新用户反馈失败: {e}")
            return {'success': False, 'message': f'保存失败: {str(e)}'}

    def _log_conversation(self, user_id: Optional[str], session_id: str,
                         user_message: str, ai_response: Dict[str, Any], agent_name: str, agent: AIAgent):
        """记录对话历史"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ai_conversations (user_id, session_id, agent_id, agent_name, user_message, ai_response, sql_query, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                session_id,
                agent.agent_id,
                agent_name,
                user_message,
                json.dumps(ai_response),
                ai_response.get('sql_query'),
                'completed'
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"记录对话历史失败: {e}")
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        return self.session_manager.get_session_info(session_id)
    
    def cleanup_expired_sessions(self):
        """清理过期会话"""
        self.session_manager.cleanup_expired_sessions() 