# Prompts 目录说明

本目录用于存放系统中所有可配置的提示词和模板。

## 目录结构

```
prompts/
├── system/          # 系统级提示词
│   ├── sql_assistant.txt
│   ├── data_analyst.txt
│   └── README.md
├── templates/       # 提示词模板（支持变量替换）
└── versions/        # 历史版本备份（自动生成）
```

## 文件命名规范

- 使用小写字母和下划线
- 描述性强，例如 `sql_assistant.txt` 而不是 `prompt1.txt`
- 文件扩展名为 `.txt` 或 `.md`

## 提示词文件格式

提示词文件使用纯文本格式，支持以下变量：

- `{db_schema}`: 数据库结构定义
- `{date}`: 当前日期
- `{time}`: 当前时间

示例：
```
你是一个专业的数据库查询助手。

数据库结构如下：
{db_schema}

请根据用户问题生成SQL查询...
```

## 版本管理

- 修改提示词时，系统会自动备份旧版本到 `versions/` 目录
- 备份文件命名格式：`filename_YYYYMMDD_HHMMSS.txt`
- 使用 Git 进行版本控制，所有修改都会被追踪

## 热加载

- 开发环境下，修改提示词文件后会自动重新加载
- 生产环境下，需要重启服务才能生效

## 使用方式

在代码中使用 `PromptManager` 类来加载和管理提示词：

```python
from prompt_manager import PromptManager

prompt_manager = PromptManager()
system_prompt = prompt_manager.get_prompt('sql_assistant', db_schema=schema)
```
