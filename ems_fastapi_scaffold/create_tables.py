# create_tables.py — 在 ems_fastapi_scaffold/ 目录下运行一次即可
from app.db.base import Base
from app.db.session import engine
from app.db import models  # noqa: F401 — 导入所有模型

print("Creating all tables...")
Base.metadata.create_all(bind=engine)
print("[OK] All tables created.")
