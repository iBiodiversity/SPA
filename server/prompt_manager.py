import os
import json
from datetime import datetime
from typing import Dict, Optional, Any
import shutil


class PromptManager:
    """提示词管理器"""

    def __init__(self, base_dir: str = None):
        """
        初始化提示词管理器

        Args:
            base_dir: prompts目录的路径（如果为None，则自动查找）
        """
        if base_dir is None:
            # 自动查找prompts目录
            # 当前文件在server目录，prompts在上一级目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.base_dir = os.path.join(os.path.dirname(current_dir), 'prompts')
        else:
            self.base_dir = os.path.abspath(base_dir)

        self.system_dir = os.path.join(self.base_dir, 'system')
        self.templates_dir = os.path.join(self.base_dir, 'templates')
        self.versions_dir = os.path.join(self.base_dir, 'versions')

        # 确保目录存在
        os.makedirs(self.system_dir, exist_ok=True)
        os.makedirs(self.templates_dir, exist_ok=True)
        os.makedirs(self.versions_dir, exist_ok=True)

        # 提示词缓存
        self._cache: Dict[str, str] = {}

    def get_prompt_path(self, prompt_name: str, category: str = 'system') -> str:
        """
        获取提示词文件路径

        Args:
            prompt_name: 提示词名称（不含扩展名）
            category: 分类（system或templates）

        Returns:
            文件的完整路径
        """
        if category == 'system':
            return os.path.join(self.system_dir, f'{prompt_name}.txt')
        elif category == 'templates':
            return os.path.join(self.templates_dir, f'{prompt_name}.txt')
        else:
            raise ValueError(f"未知的分类: {category}")

    def get_prompt(self, prompt_name: str, category: str = 'system',
                   **variables) -> str:
        """
        获取提示词内容并替换变量

        Args:
            prompt_name: 提示词名称
            category: 分类（system或templates）
            **variables: 要替换的变量

        Returns:
            提示词内容
        """
        # 从缓存或文件读取
        cache_key = f"{category}:{prompt_name}"

        if cache_key not in self._cache:
            file_path = self.get_prompt_path(prompt_name, category)
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"提示词文件不存在: {file_path}")

            with open(file_path, 'r', encoding='utf-8') as f:
                self._cache[cache_key] = f.read()

        prompt_content = self._cache[cache_key]

        # 替换变量
        if variables:
            prompt_content = prompt_content.format(**variables)

        return prompt_content

    def update_prompt(self, prompt_name: str, content: str,
                     category: str = 'system', backup: bool = True) -> Dict[str, Any]:
        """
        更新提示词内容

        Args:
            prompt_name: 提示词名称
            content: 新内容
            category: 分类
            backup: 是否备份旧版本

        Returns:
            操作结果
        """
        try:
            file_path = self.get_prompt_path(prompt_name, category)

            # 备份旧版本
            if backup and os.path.exists(file_path):
                self._backup_prompt(file_path)

            # 写入新内容
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            # 清除缓存
            cache_key = f"{category}:{prompt_name}"
            if cache_key in self._cache:
                del self._cache[cache_key]

            return {
                'success': True,
                'message': '提示词更新成功',
                'file_path': file_path
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'更新失败: {str(e)}'
            }

    def _backup_prompt(self, file_path: str):
        """
        备份提示词文件

        Args:
            file_path: 原文件路径
        """
        try:
            filename = os.path.basename(file_path)
            name_without_ext = os.path.splitext(filename)[0]
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"{name_without_ext}_{timestamp}.txt"
            backup_path = os.path.join(self.versions_dir, backup_filename)

            shutil.copy2(file_path, backup_path)

        except Exception as e:
            print(f"备份提示词失败: {e}")

    def reload_prompt(self, prompt_name: str, category: str = 'system'):
        """
        重新加载提示词（清除缓存）

        Args:
            prompt_name: 提示词名称
            category: 分类
        """
        cache_key = f"{category}:{prompt_name}"
        if cache_key in self._cache:
            del self._cache[cache_key]

    def list_prompts(self, category: str = 'system') -> list:
        """
        列出所有提示词

        Args:
            category: 分类

        Returns:
            提示词列表
        """
        target_dir = self.system_dir if category == 'system' else self.templates_dir

        if not os.path.exists(target_dir):
            return []

        prompts = []
        for filename in os.listdir(target_dir):
            if filename.endswith('.txt') and filename != 'README.md':
                name = os.path.splitext(filename)[0]
                file_path = os.path.join(target_dir, filename)
                stat = os.stat(file_path)
                prompts.append({
                    'name': name,
                    'category': category,
                    'file_path': file_path,
                    'size': stat.st_size,
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                })

        return prompts

    def get_prompt_info(self, prompt_name: str, category: str = 'system') -> Optional[Dict[str, Any]]:
        """
        获取提示词详细信息

        Args:
            prompt_name: 提示词名称
            category: 分类

        Returns:
            提示词信息
        """
        file_path = self.get_prompt_path(prompt_name, category)

        if not os.path.exists(file_path):
            return None

        stat = os.stat(file_path)

        return {
            'name': prompt_name,
            'category': category,
            'file_path': file_path,
            'size': stat.st_size,
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'content': self.get_prompt(prompt_name, category)
        }

    def clear_cache(self):
        """清除所有缓存"""
        self._cache.clear()
