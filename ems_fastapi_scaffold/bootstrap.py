# bootstrap.py — 在 ems_fastapi_scaffold/ 目录下运行一次即可
import bcrypt
from app.db.session import SessionLocal
from app.db.models import User, Role

db = SessionLocal()

try:
    # 创建系统管理员角色
    admin_role = db.query(Role).filter(Role.code == "system_admin", Role.is_deleted.is_(False)).first()
    if not admin_role:
        admin_role = Role(code="system_admin", name="系统管理员")
        db.add(admin_role)
        db.flush()
        print("[OK] Admin role created")
    else:
        print("[INFO] Admin role already exists")

    # 创建管理员用户
    admin = db.query(User).filter(User.username == "admin", User.is_deleted.is_(False)).first()
    if not admin:
        password_hash = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt()).decode()
        admin = User(
            username="admin",
            password_hash=password_hash,
            real_name="System Admin",
            status="active",
        )
        db.add(admin)
        db.commit()
        print("[OK] Admin user created: admin / admin123")
    else:
        print("[INFO] Admin user already exists")

except Exception as e:
    print(f"[ERROR] {e}")
    db.rollback()
finally:
    db.close()
