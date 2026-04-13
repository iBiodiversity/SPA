import json
import hashlib
import random
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
import pymysql
from config import DB_CONFIG

class AuthManager:
    """认证管理器"""
    
    def __init__(self):
        self.sms_codes = {}  # 存储短信验证码
    
    def get_db_connection(self):
        """获取数据库连接"""
        return pymysql.connect(**DB_CONFIG)
    
    def generate_salt(self) -> str:
        """生成随机salt"""
        return hashlib.sha256(str(random.random()).encode()).hexdigest()

    def hash_password(self, password: str, salt: str = None) -> Tuple[str, str]:
        """
        密码哈希（使用 PBKDF2）

        Args:
            password: 明文密码
            salt: 盐值（如果为None则生成新的）

        Returns:
            (password_hash, salt) 元组
        """
        if salt is None:
            salt = self.generate_salt()

        # 使用 PBKDF2 进行密码哈希
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # 迭代次数，增加计算成本防止暴力破解
        ).hex()

        return password_hash, salt

    def verify_password(self, password: str, stored_hash: str, salt: str) -> bool:
        """
        验证密码

        Args:
            password: 明文密码
            stored_hash: 存储的密码哈希
            salt: 盐值

        Returns:
            验证是否成功
        """
        computed_hash, _ = self.hash_password(password, salt)
        return computed_hash == stored_hash
    
    def generate_sms_code(self) -> str:
        """生成6位数字验证码"""
        return str(random.randint(100000, 999999))
    
    def verify_user_credentials(self, username: str, password: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """验证用户凭据"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_id = %s', (username,))
            user = cursor.fetchone()
            conn.close()

            if user:
                # user[3] = password_hash, user[4] = password_salt
                stored_hash = user[3]
                salt = user[4]

                # 如果没有 salt（旧用户），使用旧的验证方式
                if not salt:
                    # 兼容旧的用户数据：使用简单的 SHA256
                    old_hash = hashlib.sha256(password.encode()).hexdigest()
                    if old_hash == stored_hash:
                        return True, {
                            'user_id': user[0],
                            'phone_number': user[1],
                            'email': user[2],
                            'real_name': user[5],
                            'role': user[7]
                        }
                    return False, None

                # 使用新的带 salt 的验证方式
                if self.verify_password(password, stored_hash, salt):
                    return True, {
                        'user_id': user[0],
                        'phone_number': user[1],
                        'email': user[2],
                        'real_name': user[5],
                        'role': user[7]
                    }

            return False, None

        except Exception as e:
            print(f"验证用户凭据失败: {e}")
            return False, None
    
    def update_user_login_info(self, user_id: str, ip_address: str):
        """更新用户登录信息"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users SET 
                last_login_time = NOW(), 
                last_login_ip = %s,
                login_error_count = 0
                WHERE user_id = %s
            """, (ip_address, user_id))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"更新用户登录信息失败: {e}")
    
    def register_user(self, user_data: Dict[str, Any]) -> Tuple[bool, str]:
        """注册新用户"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()

            # 检查用户ID是否已存在
            cursor.execute('SELECT user_id FROM users WHERE user_id = %s', (user_data['user_id'],))
            if cursor.fetchone():
                conn.close()
                return False, "用户ID已存在"

            # 检查是否是第一个用户
            cursor.execute('SELECT COUNT(*) as user_count FROM users')
            user_count_result = cursor.fetchone()
            is_first_user = (user_count_result[0] == 0)

            # 确定用户角色：第一个用户为 root，其他为 user
            if is_first_user:
                user_role = 'root'
            else:
                user_role = user_data.get('role', 'user')

            # 处理手机号：如果为空，生成一个唯一的占位符
            phone_number = user_data.get('phone_number', '').strip()
            if not phone_number:
                # 使用 user_id 作为唯一标识，确保 phone_number 的唯一性
                phone_number = f"no_phone_{user_data['user_id']}"

            # 检查手机号是否已存在（仅在提供了有效手机号时检查）
            if not phone_number.startswith('no_phone_'):
                cursor.execute('SELECT phone_number FROM users WHERE phone_number = %s', (phone_number,))
                if cursor.fetchone():
                    conn.close()
                    return False, "手机号已被注册"

            # 检查邮箱是否已存在（如果提供了邮箱）
            email = user_data.get('email', '').strip()
            if email:
                cursor.execute('SELECT email FROM users WHERE email = %s', (email,))
                if cursor.fetchone():
                    conn.close()
                    return False, "邮箱已被注册"

            # 插入新用户（使用带 salt 的密码哈希）
            password_hash, password_salt = self.hash_password(user_data['password'])
            cursor.execute("""
                INSERT INTO users (user_id, phone_number, email, password_hash, password_salt, real_name, identity_info, role)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_data['user_id'],
                phone_number,
                email or None,
                password_hash,
                password_salt,
                user_data.get('real_name', user_data['user_id']),
                user_data.get('identity_info'),
                user_role
            ))

            conn.commit()
            conn.close()

            # 根据角色返回不同的提示信息
            if is_first_user:
                return True, "注册成功！您是系统第一个用户，已自动设置为管理员权限"
            else:
                return True, "注册成功"

        except Exception as e:
            print(f"注册用户失败: {e}")
            return False, f"注册失败: {str(e)}"
    
    def send_sms_code(self, phone_number: str) -> Tuple[bool, str]:
        """发送短信验证码"""
        try:
            # 检查手机号是否已注册
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM users WHERE phone_number = %s', (phone_number,))
            user = cursor.fetchone()
            conn.close()
            
            if not user:
                return False, "该手机号未注册"
            
            # 生成验证码
            sms_code = self.generate_sms_code()
            self.sms_codes[phone_number] = {
                'code': sms_code,
                'timestamp': time.time(),
                'attempts': 0
            }
            
            # 这里应该调用真实的短信服务
            print(f"向 {phone_number} 发送验证码: {sms_code}")
            
            return True, "验证码已发送"
            
        except Exception as e:
            print(f"发送短信验证码失败: {e}")
            return False, f"发送失败: {str(e)}"
    
    def verify_sms_code(self, phone_number: str, sms_code: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """验证短信验证码"""
        if phone_number not in self.sms_codes:
            return False, None
        
        sms_data = self.sms_codes[phone_number]
        
        # 检查验证码是否过期（5分钟）
        if time.time() - sms_data['timestamp'] > 300:
            del self.sms_codes[phone_number]
            return False, None
        
        # 检查尝试次数
        if sms_data['attempts'] >= 3:
            del self.sms_codes[phone_number]
            return False, None
        
        sms_data['attempts'] += 1
        
        if sms_data['code'] == sms_code:
            # 验证成功，获取用户信息
            try:
                conn = self.get_db_connection()
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM users WHERE phone_number = %s', (phone_number,))
                user = cursor.fetchone()
                conn.close()
                
                if user:
                    del self.sms_codes[phone_number]
                    return True, {
                        'user_id': user[0],
                        'phone_number': user[1],
                        'email': user[2],
                        'real_name': user[5],
                        'role': user[7]
                    }
            except Exception as e:
                print(f"获取用户信息失败: {e}")
        
        return False, None
    
    def log_user_action(self, user_id: Optional[str], action: str, ip_address: str, 
                       user_agent: str, request_params: Dict[str, Any], 
                       status: str = 'success', error_message: str = None):
        """记录用户操作日志"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_logs (user_id, action, ip_address, user_agent, request_params, status, error_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                action,
                ip_address,
                user_agent,
                json.dumps(request_params),
                status,
                error_message
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"记录日志失败: {e}")
    
    def create_user_session(self, user_id: str, ip_address: str, user_agent: str) -> str:
        """创建用户会话"""
        session_id = str(uuid.uuid4())
        expires_at = datetime.now() + timedelta(hours=24)
        
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO user_sessions (session_id, user_id, session_data, ip_address, user_agent, expires_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                session_id,
                user_id,
                json.dumps({'user_id': user_id}),
                ip_address,
                user_agent,
                expires_at
            ))
            conn.commit()
            conn.close()
            return session_id
        except Exception as e:
            print(f"创建用户会话失败: {e}")
            return session_id
    
    def validate_session(self, session_id: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """验证会话有效性"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT user_id, session_data, expires_at 
                FROM user_sessions 
                WHERE session_id = %s AND expires_at > NOW()
            """, (session_id,))
            result = cursor.fetchone()
            conn.close()
            
            if result:
                user_id, session_data, expires_at = result
                return True, {
                    'user_id': user_id,
                    'session_data': json.loads(session_data),
                    'expires_at': expires_at
                }
            return False, None
            
        except Exception as e:
            print(f"验证会话失败: {e}")
            return False, None
    
    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM user_sessions WHERE session_id = %s", (session_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"删除会话失败: {e}")
            return False 