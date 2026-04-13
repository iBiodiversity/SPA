# Smart Plant Attendant（智能保育系统）

Smart Plant Attendant（SPA，中文名：智能保育系统）是一个基于 Python Flask 的 Web 项目，旨在实现植物保育数据库的智能化问答。项目核心目标是将大语言模型（LLM）与植物保育领域数据相结合，通过 Text2SQL 技术，让用户能够以自然语言的方式查询和分析植物保育专题数据。

## 项目目标

- **智能化问答**：基于大语言模型，将用户的自然语言问题自动转换为 SQL 查询语句，实现对植物保育数据库的智能问答。
- **领域应用**：专注于植物保育领域，支持复杂的数据查询、统计与分析。
- **可定制 AI 引擎**：通过系统提示词（Prompt）引导大语言模型，用户可自定义和优化提示词，持续提升问答效果。

## 目录结构

```
SPA/
├── dev/              # 开发期间目录，系统运行时不需要
├── prompts/          # 系统提示词目录，用于改进大语言模型问答效果
├── public/           # 前端静态资源目录（HTML、CSS、JS、图片等）
└── server/           # Flask 后端服务目录
```

### 各目录说明

- **`server/`**：Flask 后端服务，负责处理前端请求、管理会话、调用大语言模型、执行 SQL 查询并返回结果。
- **`public/`**：前端页面与静态资源，包括 HTML 页面、CSS 样式、JavaScript 脚本及图片等。
- **`prompts/`**：系统提示词模板，用于引导和优化大语言模型的问答表现。用户可自定义、修改相关提示词，实现对 AI 引擎的引导，改进问答效果。
- **`dev/`**：开发期间使用的辅助文件，系统运行时不需要。包含数据库初始化脚本 `DB.sql` 等。

## 安装与部署

### 1. 创建数据库

本项目使用 MySQL 8。请根据 `dev/DB.sql` 脚本创建数据库。数据库包括两个主要库：

- **`bgagent`**：用于配置大语言模型，保存大语言模型问答的会话数据。
- **`bgdata`**：用于保存植物保育专题数据表。

### 2. 配置数据库连接

请根据 `server/config.py` 中的配置信息，设置访问数据库的用户账号：

```python
# server/config.py
DB_CONFIG = {
    'host': 'localhost',
    'user': 'spa',
    'password': 'your-secret-key-here',  # 请修改为实际密码
    'database': 'bgagent',
    'charset': 'utf8mb4',
    'autocommit': True,
    'port': 3306
}
```

> **安全建议**：访问 `bgdata` 数据库的账号请设为**只读权限**，避免误操作对数据造成破坏，保证系统安全。

### 3. 安装依赖并启动服务

进入 `server/` 目录，安装 Python 依赖：

```bash
cd server
pip install -r requirements.txt
```

启动 Flask 服务：

```bash
python app.py
```

服务默认运行在 `http://0.0.0.0:8003/`。

## 数据安全建议

- `bgdata` 数据库中的植物保育专题数据尽量采用从正式数据库导入的备份数据。
- 建议将本系统部署在**内部网络**中使用，避免直接暴露在互联网环境。
- 请妥善保管 `server/config.py` 中的数据库密码和 Flask `SECRET_KEY`，不要将其提交到代码仓库。

## 技术栈

- **后端**：Python + Flask
- **前端**：HTML + CSS + JavaScript
- **数据库**：MySQL 8
- **AI 能力**：大语言模型（LLM）+ Text2SQL
