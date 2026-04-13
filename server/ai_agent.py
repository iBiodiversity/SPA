import json
import requests
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Generator, List
import pymysql
from config import DB_CONFIG

class AIAgent(ABC):
    """AI代理基类"""

    def __init__(self, api_key: str = '', base_url: str = '', model: str = '', agent_name: str = '', agent_id: str = ''):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.agent_name = agent_name
        self.agent_id = agent_id
        self.headers = {
            'Content-Type': 'application/json'
        }
        if api_key:
            self.headers['Authorization'] = f'Bearer {api_key}'

    @abstractmethod
    def send_message(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Dict[str, Any]:
        """发送消息到AI并获取响应"""
        pass

    @abstractmethod
    def send_message_stream(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Generator[Dict[str, Any], None, None]:
        """发送消息到AI并获取流式响应"""
        pass

    def get_model_name(self) -> str:
        """获取当前使用的模型名称"""
        return self.model or 'unknown'

    def get_agent_name(self) -> str:
        """获取AI代理名称"""
        return self.agent_name or 'unknown'

class DeepSeekAgent(AIAgent):
    """DeepSeek AI代理实现"""

    def __init__(self, api_key: str, model: str = 'deepseek-chat', agent_name: str = '', agent_id: str = ''):
        super().__init__(api_key, "https://api.deepseek.com/chat/completions", model, agent_name, agent_id)

    def build_payload(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, stream: bool = False, model: str = None) -> Dict[str, Any]:
        """构建API请求数据"""
        messages = []

        # 添加系统提示
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # 添加历史对话
        if conversation_history:
            for history_msg in conversation_history:
                if history_msg and 'role' in history_msg and 'content' in history_msg:
                    messages.append({
                        "role": history_msg['role'],
                        "content": history_msg['content']
                    })

        # 添加当前用户消息
        messages.append({"role": "user", "content": message})

        return {
            "messages": messages,
            "model": model or self.model,
            "frequency_penalty": 0,
            "max_tokens": 2048,
            "presence_penalty": 0,
            "response_format": {
                "type": "text"
            },
            "stop": None,
            "stream": stream,
            "stream_options": None,
            "temperature": 1,
            "top_p": 1,
            "tools": None,
            "tool_choice": "none",
            "logprobs": False,
            "top_logprobs": None
        }

    def handle_api_error(self, response: requests.Response) -> Dict[str, Any]:
        """处理API错误响应"""
        if response.status_code == 401:
            return {"error": "401 未授权错误：请检查API密钥是否正确设置"}
        elif response.status_code == 403:
            return {"error": "403 禁止访问：API密钥可能没有足够的权限或配额已用完"}
        elif response.status_code == 429:
            return {"error": "429 请求过于频繁：请稍后再试"}
        elif response.status_code >= 500:
            return {"error": f"服务器错误 ({response.status_code})：DeepSeek服务器暂时不可用"}
        else:
            return {"error": f"API请求失败，状态码: {response.status_code}"}

    def send_message(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Dict[str, Any]:
        """发送消息到DeepSeek并获取响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=False, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=30
            )

            if response.status_code != 200:
                return self.handle_api_error(response)

            result = response.json()
            return result

        except requests.exceptions.RequestException as e:
            return {"error": f"API请求错误: {str(e)}"}
        except Exception as e:
            return {"error": f"未知错误: {str(e)}"}

    def send_message_stream(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Generator[Dict[str, Any], None, None]:
        """发送消息到DeepSeek并获取流式响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=True, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=30,
                stream=True
            )

            if response.status_code != 200:
                yield self.handle_api_error(response)
                return

            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            yield data
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            yield {"error": f"流式请求错误: {str(e)}"}

class OllamaAgent(AIAgent):
    """Ollama AI代理实现（本地部署）"""

    def __init__(self, base_url: str = None, model: str = 'llama2', agent_name: str = '', agent_id: str = ''):
        # Ollama 不需要 API Key，使用默认本地地址
        # 默认地址: http://localhost:11434
        default_url = base_url or 'http://localhost:11434'
        # 确保 base_url 以 /api/chat 结尾
        if not default_url.endswith('/api/chat'):
            if default_url.endswith('/'):
                default_url = default_url + 'api/chat'
            else:
                default_url = default_url + '/api/chat'
        super().__init__('', default_url, model, agent_name, agent_id)

    def build_payload(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, stream: bool = False, model: str = None) -> Dict[str, Any]:
        """构建Ollama API请求数据"""
        messages = []

        # 添加系统提示
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # 添加历史对话
        if conversation_history:
            for history_msg in conversation_history:
                if history_msg and 'role' in history_msg and 'content' in history_msg:
                    messages.append({
                        "role": history_msg['role'],
                        "content": history_msg['content']
                    })

        # 添加当前用户消息
        messages.append({"role": "user", "content": message})

        return {
            "model": model or self.model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "num_predict": 2048
            }
        }

    def handle_api_error(self, response: requests.Response) -> Dict[str, Any]:
        """处理Ollama API错误响应"""
        if response.status_code == 404:
            return {"error": "404 未找到：请检查Ollama服务是否运行，以及模型是否已下载"}
        elif response.status_code >= 500:
            return {"error": f"Ollama服务器错误 ({response.status_code})：请检查Ollama服务状态"}
        else:
            return {"error": f"Ollama API请求失败，状态码: {response.status_code}"}

    def send_message(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Dict[str, Any]:
        """发送消息到Ollama并获取响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=False, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=120  # Ollama 本地部署可能需要更长时间
            )

            if response.status_code != 200:
                return self.handle_api_error(response)

            result = response.json()

            # Ollama 的响应格式与 DeepSeek 不同，需要统一处理
            # Ollama 返回格式: {"message": {"role": "assistant", "content": "..."}, "done": true}
            if 'message' in result and 'content' in result['message']:
                return {
                    "choices": [{
                        "message": {
                            "role": "assistant",
                            "content": result['message']['content']
                        }
                    }],
                    "model": result.get('model', self.model)
                }
            else:
                return {"error": "Ollama 返回的数据格式不正确"}

        except requests.exceptions.ConnectionError:
            return {"error": "无法连接到Ollama服务：请确保Ollama正在运行并且地址配置正确"}
        except requests.exceptions.RequestException as e:
            return {"error": f"Ollama API请求错误: {str(e)}"}
        except Exception as e:
            return {"error": f"未知错误: {str(e)}"}

    def send_message_stream(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Generator[Dict[str, Any], None, None]:
        """发送消息到Ollama并获取流式响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=True, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=120,
                stream=True
            )

            if response.status_code != 200:
                yield self.handle_api_error(response)
                return

            # Ollama 流式响应每行是一个完整的 JSON 对象
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    try:
                        data = json.loads(line)

                        # 检查是否完成
                        if data.get('done'):
                            break

                        # 转换为与 DeepSeek 兼容的格式
                        if 'message' in data and 'content' in data['message']:
                            yield {
                                "choices": [{
                                    "delta": {
                                        "content": data['message']['content']
                                    }
                                }]
                            }
                    except json.JSONDecodeError:
                        continue

        except requests.exceptions.ConnectionError:
            yield {"error": "无法连接到Ollama服务：请确保Ollama正在运行并且地址配置正确"}
        except Exception as e:
            yield {"error": f"Ollama 流式请求错误: {str(e)}"}

class GLMAgent(AIAgent):
    """GLM (智谱AI) 代理实现"""

    def __init__(self, api_key: str, base_url: str = None, model: str = 'glm-4.7', agent_name: str = '', agent_id: str = ''):
        # 默认使用智谱AI的API地址
        default_url = base_url or 'https://open.bigmodel.cn/api/paas/v4/chat/completions'
        super().__init__(api_key, default_url, model, agent_name, agent_id)

    def build_payload(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, stream: bool = False, model: str = None) -> Dict[str, Any]:
        """构建GLM API请求数据"""
        messages = []

        # 添加系统提示
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # 添加历史对话
        if conversation_history:
            for history_msg in conversation_history:
                if history_msg and 'role' in history_msg and 'content' in history_msg:
                    messages.append({
                        "role": history_msg['role'],
                        "content": history_msg['content']
                    })

        # 添加当前用户消息
        messages.append({"role": "user", "content": message})

        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": stream,
            "temperature": 1.0,
            "top_p": 1.0,
            "max_tokens": 65536
        }

        # 添加thinking参数（GLM特有），默认关闭以节省时间
        # 如需启用，将 "disabled" 改为 "enabled"
        payload["thinking"] = {
             "type": "disabled"
        }

        return payload

    def handle_api_error(self, response: requests.Response) -> Dict[str, Any]:
        """处理GLM API错误响应"""
        if response.status_code == 401:
            return {"error": "401 未授权错误：请检查API密钥是否正确设置"}
        elif response.status_code == 403:
            return {"error": "403 禁止访问：API密钥可能没有足够的权限或配额已用完"}
        elif response.status_code == 429:
            return {"error": "429 请求过于频繁：请稍后再试"}
        elif response.status_code >= 500:
            return {"error": f"服务器错误 ({response.status_code})：智谱AI服务器暂时不可用"}
        else:
            return {"error": f"GLM API请求失败，状态码: {response.status_code}"}

    def send_message(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Dict[str, Any]:
        """发送消息到GLM并获取响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=False, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=60  # GLM可能需要更长的处理时间
            )

            if response.status_code != 200:
                return self.handle_api_error(response)

            result = response.json()

            # GLM 的响应格式与 OpenAI 兼容，直接返回
            return result

        except requests.exceptions.RequestException as e:
            return {"error": f"GLM API请求错误: {str(e)}"}
        except Exception as e:
            return {"error": f"GLM 未知错误: {str(e)}"}

    def send_message_stream(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Generator[Dict[str, Any], None, None]:
        """发送消息到GLM并获取流式响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=True, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=60,
                stream=True
            )

            if response.status_code != 200:
                yield self.handle_api_error(response)
                return

            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            yield data
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            yield {"error": f"GLM 流式请求错误: {str(e)}"}


class OpenAIAgent(AIAgent):
    """OpenAI兼容AI代理实现（支持所有OpenAI格式的API）"""

    def __init__(self, api_key: str, base_url: str = None, model: str = 'gpt-3.5-turbo', agent_name: str = '', agent_id: str = ''):
        """
        初始化OpenAI兼容代理

        Args:
            api_key: API密钥
            base_url: API基础URL（如果为None，使用OpenAI官方地址）
            model: 模型名称
            agent_name: 代理名称
            agent_id: 代理ID
        """
        # 默认使用OpenAI官方API地址
        default_url = base_url or 'https://api.openai.com/v1/chat/completions'
        super().__init__(api_key, default_url, model, agent_name, agent_id)

    def build_payload(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, stream: bool = False, model: str = None) -> Dict[str, Any]:
        """构建OpenAI兼容API请求数据"""
        messages = []

        # 添加系统提示
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # 添加历史对话
        if conversation_history:
            for history_msg in conversation_history:
                if history_msg and 'role' in history_msg and 'content' in history_msg:
                    messages.append({
                        "role": history_msg['role'],
                        "content": history_msg['content']
                    })

        # 添加当前用户消息
        messages.append({"role": "user", "content": message})

        return {
            "messages": messages,
            "model": model or self.model,
            "temperature": 1.0,
            "top_p": 1.0,
            "max_tokens": 2048,
            "stream": stream
        }

    def handle_api_error(self, response: requests.Response) -> Dict[str, Any]:
        """处理OpenAI兼容API错误响应"""
        if response.status_code == 401:
            return {"error": "401 未授权错误：请检查API密钥是否正确设置"}
        elif response.status_code == 403:
            return {"error": "403 禁止访问：API密钥可能没有足够的权限或配额已用完"}
        elif response.status_code == 429:
            return {"error": "429 请求过于频繁：请稍后再试"}
        elif response.status_code >= 500:
            return {"error": f"服务器错误 ({response.status_code})：服务暂时不可用"}
        else:
            return {"error": f"API请求失败，状态码: {response.status_code}"}

    def send_message(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Dict[str, Any]:
        """发送消息到OpenAI兼容API并获取响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=False, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=60
            )

            if response.status_code != 200:
                return self.handle_api_error(response)

            result = response.json()
            return result

        except requests.exceptions.RequestException as e:
            return {"error": f"API请求错误: {str(e)}"}
        except Exception as e:
            return {"error": f"未知错误: {str(e)}"}

    def send_message_stream(self, message: str, system_prompt: str = None, conversation_history: List[Dict[str, str]] = None, model: str = None) -> Generator[Dict[str, Any], None, None]:
        """发送消息到OpenAI兼容API并获取流式响应"""
        try:
            payload = self.build_payload(message, system_prompt, conversation_history, stream=True, model=model)

            response = requests.post(
                self.base_url,
                headers=self.headers,
                data=json.dumps(payload),
                timeout=60,
                stream=True
            )

            if response.status_code != 200:
                yield self.handle_api_error(response)
                return

            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            yield data
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            yield {"error": f"流式请求错误: {str(e)}"}


class AIAgentManager:
    """AI代理管理器"""

    def __init__(self):
        self.agents = {}
        self._load_agents()

    def _load_agents(self):
        """从数据库加载AI代理配置（按优先级排序）"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, agent_name, api_key, agent_type, base_url, model, priority
                FROM ai_agents WHERE is_active = 1
                ORDER BY priority ASC, agent_name ASC
            """)
            agents = cursor.fetchall()
            conn.close()

            for agent in agents:
                agent_id, agent_name, api_key, agent_type, base_url, model, priority = agent

                # 根据不同的代理类型创建相应的实例
                if agent_type == 'deepseek':
                    self.agents[agent_name] = DeepSeekAgent(api_key, model or 'deepseek-chat', agent_name, agent_id)
                    print(f"加载AI引擎: {agent_name} (类型: {agent_type}, 模型: {model or 'deepseek-chat'}, 优先级: {priority})")
                elif agent_type == 'ollama':
                    self.agents[agent_name] = OllamaAgent(base_url, model or 'llama2', agent_name, agent_id)
                    print(f"加载AI引擎: {agent_name} (类型: {agent_type}, 模型: {model or 'llama2'}, 优先级: {priority}, 地址: {base_url or 'localhost'})")
                elif agent_type == 'glm':
                    self.agents[agent_name] = GLMAgent(api_key, base_url, model or 'glm-4.7', agent_name, agent_id)
                    print(f"加载AI引擎: {agent_name} (类型: {agent_type}, 模型: {model or 'glm-4.7'}, 优先级: {priority}, 地址: {base_url or 'https://open.bigmodel.cn/api/paas/v4/chat/completions'})")
                elif agent_type == 'openai':
                    self.agents[agent_name] = OpenAIAgent(api_key, base_url, model or 'gpt-3.5-turbo', agent_name, agent_id)
                    print(f"加载AI引擎: {agent_name} (类型: {agent_type}, 模型: {model or 'gpt-3.5-turbo'}, 优先级: {priority}, 地址: {base_url or 'https://api.openai.com/v1/chat/completions'})")
                elif agent_type == 'claude':
                    # 可以在这里添加 Claude 支持
                    print(f"警告: Claude 类型尚未实现，跳过 {agent_name}")
                elif agent_type == 'lmstudio':
                    # 可以在这里添加 LM Studio 支持
                    print(f"警告: LM Studio 类型尚未实现，跳过 {agent_name}")
                else:
                    print(f"警告: 未知的AI引擎类型 '{agent_type}'，跳过 {agent_name}")

            # 如果没有激活的代理，尝试加载优先级最高的可用代理
            if not self.agents:
                conn = pymysql.connect(**DB_CONFIG)
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, agent_name, api_key, agent_type, base_url, model, priority
                    FROM ai_agents
                    ORDER BY priority ASC, agent_name ASC
                    LIMIT 1
                """)
                agents = cursor.fetchall()
                conn.close()

                for agent in agents:
                    agent_id, agent_name, api_key, agent_type, base_url, model, priority = agent
                    if agent_type == 'deepseek':
                        self.agents[agent_name] = DeepSeekAgent(api_key, model or 'deepseek-chat', agent_name, agent_id)
                        print(f"加载未激活的代理: {agent_name} (类型: deepseek)")
                    elif agent_type == 'ollama':
                        self.agents[agent_name] = OllamaAgent(base_url, model or 'llama2', agent_name, agent_id)
                        print(f"加载未激活的代理: {agent_name} (类型: ollama)")
                    elif agent_type == 'glm':
                        self.agents[agent_name] = GLMAgent(api_key, base_url, model or 'glm-4.7', agent_name, agent_id)
                        print(f"加载未激活的代理: {agent_name} (类型: glm)")
                    elif agent_type == 'openai':
                        self.agents[agent_name] = OpenAIAgent(api_key, base_url, model or 'gpt-3.5-turbo', agent_name, agent_id)
                        print(f"加载未激活的代理: {agent_name} (类型: openai)")
        except Exception as e:
            print(f"加载AI引擎失败: {e}")

    def get_agent(self, agent_name: str) -> Optional[AIAgent]:
        """获取指定的AI代理"""
        return self.agents.get(agent_name)

    def get_default_agent(self) -> Optional[AIAgent]:
        """获取默认AI代理（优先级最高的）"""
        # 由于加载时已按优先级排序，第一个就是优先级最高的
        return next(iter(self.agents.values()), None)
    
    def add_agent(self, agent_id: str, agent_name: str, api_key: str, agent_type: str, base_url: str = None, model: str = '', priority: int = 100):
        """添加新的AI代理"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ai_agents (id, agent_name, api_key, agent_type, base_url, model, priority, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
                ON DUPLICATE KEY UPDATE
                api_key = VALUES(api_key),
                agent_type = VALUES(agent_type),
                base_url = VALUES(base_url),
                model = VALUES(model),
                priority = VALUES(priority),
                is_active = 1
            """, (agent_id, agent_name, api_key, agent_type, base_url, model, priority))
            conn.commit()
            conn.close()

            # 重新加载代理
            self._load_agents()

        except Exception as e:
            print(f"添加AI引擎失败: {e}")
            raise e

    def update_agent(self, agent_id: str, agent_name: str, api_key: str, agent_type: str,
                     base_url: str = None, model: str = '', priority: int = 100):
        """更新AI代理"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE ai_agents
                SET agent_name = %s, api_key = %s, agent_type = %s,
                    base_url = %s, model = %s, priority = %s
                WHERE id = %s
            """, (agent_name, api_key, agent_type, base_url, model, priority, agent_id))
            conn.commit()
            conn.close()

            # 重新加载代理
            self._load_agents()

        except Exception as e:
            print(f"更新AI引擎失败: {e}")
            raise e

    def get_agent_by_id(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取AI代理配置"""
        try:
            conn = pymysql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, agent_name, agent_type, api_key, model, base_url, priority, is_active
                FROM ai_agents WHERE id = %s
            """, (agent_id,))
            agent = cursor.fetchone()
            conn.close()

            if agent:
                return {
                    'id': agent[0],
                    'agent_name': agent[1],
                    'agent_type': agent[2],
                    'api_key': agent[3],
                    'model': agent[4],
                    'base_url': agent[5],
                    'priority': agent[6],
                    'is_active': agent[7]
                }
            return None
        except Exception as e:
            print(f"获取AI引擎失败: {e}")
            raise e 