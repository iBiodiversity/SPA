import json
import uuid
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pymysql
from config import DB_CONFIG
from ai_agent import AIAgentManager

class ConversationMessage:
    """对话消息类"""
    
    def __init__(self, role: str, content: str, timestamp: datetime = None):
        self.role = role  # 'user' 或 'assistant'
        self.content = content
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'role': self.role,
            'content': self.content,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationMessage':
        return cls(
            role=data['role'],
            content=data['content'],
            timestamp=datetime.fromisoformat(data['timestamp'])
        )

class ConversationSession:
    """对话会话类"""
    
    def __init__(self, session_id: str, user_id: Optional[str] = None):
        self.session_id = session_id
        self.user_id = user_id
        self.messages: List[ConversationMessage] = []
        self.summary: Optional[str] = None
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.total_chars = 0
    
    def add_message(self, role: str, content: str):
        """添加消息到会话"""
        message = ConversationMessage(role, content)
        self.messages.append(message)
        self.last_activity = datetime.now()
        self.total_chars += len(content)
    
    def get_messages_for_prompt(self, max_chars: int = 1000) -> List[Dict[str, str]]:
        """获取用于提示词的消息列表，如果超过字符限制则使用摘要"""
        if self.total_chars <= max_chars:
            return [msg.to_dict() for msg in self.messages]
        
        # 如果超过字符限制且有摘要，使用摘要
        if self.summary:
            return [
                {'role': 'system', 'content': f'之前的对话摘要：{self.summary}'},
                self.messages[-1].to_dict() if self.messages else None
            ]
        
        # 如果没有摘要，返回最近的消息
        recent_messages = []
        current_chars = 0
        for msg in reversed(self.messages):
            if current_chars + len(msg.content) <= max_chars:
                recent_messages.insert(0, msg.to_dict())
                current_chars += len(msg.content)
            else:
                break
        
        return recent_messages
    
    def get_conversation_text(self) -> str:
        """获取完整对话文本"""
        return '\n'.join([f"{msg.role}: {msg.content}" for msg in self.messages])
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'messages': [msg.to_dict() for msg in self.messages],
            'summary': self.summary,
            'created_at': self.created_at.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'total_chars': self.total_chars
        }

class SessionManager:
    """会话管理器"""
    
    def __init__(self, ai_manager: AIAgentManager):
        self.ai_manager = ai_manager
        self.sessions: Dict[str, ConversationSession] = {}
        self.max_conversation_chars = 1000  # 会话字符数限制
        self.session_timeout = timedelta(hours=24)  # 会话超时时间
    
    def get_or_create_session(self, session_id: str, user_id: Optional[str] = None) -> ConversationSession:
        """获取或创建会话"""
        if session_id not in self.sessions:
            self.sessions[session_id] = ConversationSession(session_id, user_id)
        return self.sessions[session_id]
    
    def add_user_message(self, session_id: str, message: str, user_id: Optional[str] = None):
        """添加用户消息"""
        session = self.get_or_create_session(session_id, user_id)
        session.add_message('user', message)
        return session
    
    def add_assistant_message(self, session_id: str, message: str):
        """添加助手消息"""
        session = self.get_or_create_session(session_id)
        session.add_message('assistant', message)
        return session
    
    def get_conversation_history(self, session_id: str, max_chars: int = None) -> List[Dict[str, str]]:
        """获取对话历史"""
        if session_id not in self.sessions:
            return []
        
        session = self.sessions[session_id]
        max_chars = max_chars or self.max_conversation_chars
        return session.get_messages_for_prompt(max_chars)
    
    def summarize_conversation(self, session_id: str) -> bool:
        """对会话进行摘要"""
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        if session.total_chars <= self.max_conversation_chars:
            return True  # 不需要摘要
        
        # 获取AI代理
        agent = self.ai_manager.get_default_agent()
        if not agent:
            return False
        
        # 构建摘要请求
        conversation_text = session.get_conversation_text()
        summary_prompt = f"""请对以下对话进行简要总结，保留重要信息，控制在200字以内：

{conversation_text}

请直接返回摘要内容，不要添加任何格式标记。"""
        
        try:
            response = agent.send_message(conversation_text, summary_prompt)
            if 'error' in response:
                return False
            
            ai_content = response.get('choices', [{}])[0].get('message', {}).get('content', '')
            if ai_content:
                session.summary = ai_content.strip()
                # 保留最近的消息，清空历史消息
                if len(session.messages) > 1:
                    session.messages = session.messages[-1:]
                    session.total_chars = len(session.messages[0].content)
                return True
        
        except Exception as e:
            print(f"会话摘要失败: {e}")
            return False
        
        return False
    
    def cleanup_expired_sessions(self):
        """清理过期的会话"""
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            if current_time - session.last_activity > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
    
    def save_session_to_db(self, session: ConversationSession):
        """保存会话到数据库"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            
            # 检查会话表是否存在
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS `conversation_sessions` (
                  `session_id` varchar(36) NOT NULL COMMENT '会话ID',
                  `user_id` varchar(50) DEFAULT NULL COMMENT '用户ID',
                  `session_data` text NOT NULL COMMENT '会话数据（JSON格式）',
                  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                  `last_activity` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最后活动时间',
                  PRIMARY KEY (`session_id`),
                  KEY `idx_user_id` (`user_id`),
                  KEY `idx_last_activity` (`last_activity`)
                ) ENGINE=MyISAM DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话会话表'
            """)
            
            # 保存或更新会话
            cursor.execute("""
                INSERT INTO conversation_sessions (session_id, user_id, session_data, last_activity)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                session_data = VALUES(session_data),
                last_activity = VALUES(last_activity)
            """, (
                session.session_id,
                session.user_id,
                json.dumps(session.to_dict()),
                session.last_activity
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"保存会话到数据库失败: {e}")
            return False
    
    def load_session_from_db(self, session_id: str) -> Optional[ConversationSession]:
        """从数据库加载会话"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT session_data FROM conversation_sessions 
                WHERE session_id = %s
            """, (session_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                session_data = json.loads(result[0])
                session = ConversationSession(session_data['session_id'], session_data['user_id'])
                session.messages = [ConversationMessage.from_dict(msg) for msg in session_data['messages']]
                session.summary = session_data.get('summary')
                session.created_at = datetime.fromisoformat(session_data['created_at'])
                session.last_activity = datetime.fromisoformat(session_data['last_activity'])
                session.total_chars = session_data.get('total_chars', 0)
                return session
            
        except Exception as e:
            print(f"从数据库加载会话失败: {e}")
        
        return None
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        if session_id in self.sessions:
            return self.sessions[session_id].to_dict()
        else:
            session = self.load_session_from_db(session_id)
            if session:
                self.sessions[session_id] = session
                return session.to_dict()
        return None 