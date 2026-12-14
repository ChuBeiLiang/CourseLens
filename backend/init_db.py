"""STEP 3：只检查连接并创建缺失表；不自动创建MySQL数据库或修改已有列。"""
from sqlalchemy import text
from database import engine, initialize_schema

if __name__ == '__main__':
    with engine.connect() as connection:
        connection.execute(text('SELECT 1'))
    initialize_schema()
    print('Connection and missing-table initialization completed; dialect:', engine.dialect.name)
