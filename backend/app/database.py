import os
import time
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# 从环境变量获取数据库连接地址，默认连 docker compose 里的 db 容器
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@db:5432/research_db"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(String, index=True)
    task = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    """初始化数据库表结构，带重试机制防止 Postgres 启动慢"""
    for i in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            print("✅ 数据库表结构初始化成功")
            break
        except Exception as e:
            print(f"⏳ 等待数据库启动 ({i+1}/10): {e}")
            time.sleep(2)