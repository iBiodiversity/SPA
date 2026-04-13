# 数据库配置

DB_CONFIG = {

    'host': 'localhost',

    'user': 'spa',

    'password': 'your-secret-key-here',  # 请根据实际密码修改

    'database': 'bgagent',

    'charset': 'utf8mb4',

    'autocommit': True,

    'port': 3306

}



# Flask应用配置

class Config:

    SECRET_KEY = 'your-secret-key-here'  # 请根据实际密码修改

    DEBUG = True

    HOST = '0.0.0.0'

    PORT = 8003 