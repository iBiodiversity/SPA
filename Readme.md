# 智能保育专家系统 SPA (Smart Plant Attendant)

本系统目标是实现基于大语言模型，实现对活植物数据库的SQL自动化分析。

## 系统架构

1、系统是 Web 系统，基于 Python 的 Flask 设计，基于 mysql8 数据库  
2、server 目录下是后端服务系统  
3、public 目录是前端 Web 应用界面  
4、prompts 目录是系统级提示词，用于改进 Text2SQL，可以自行修改，不断改进  
5、dev 目录是开发期间文件，系统运行是不需要  

## 使用说明

1、创建 mysql8 数据库，根据 dev/DB.sql 创建相应的数据库结构  
2、根据自己的实际引种数据，填充bgdata表当中的内容，实现数据迁移  
3、根据 server/reqyirements.txt, 使用 pip install -r requirements.txt 安装组件  
4、运行 python server/app.py 启动后台服务  
5、打开浏览器，访问 http://localhost:8003   