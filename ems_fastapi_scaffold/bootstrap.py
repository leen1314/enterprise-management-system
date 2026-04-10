# bootstrap.py — 在 ems_fastapi_scaffold/ 目录下运行一次即可
import bcrypt
from decimal import Decimal
from app.db.session import SessionLocal
from app.db.models import User, Role, ApprovalTemplate, ApprovalTemplateNode, UserRole

db = SessionLocal()

try:
    # --------------------------------------------------
    # 1. 角色
    # --------------------------------------------------
    roles_to_create = [
        ("system_admin", "系统管理员"),
        ("department_head", "部门主管"),
        ("finance", "财务"),
        ("management", "管理层"),
    ]
    role_map = {}
    for code, name in roles_to_create:
        role = db.query(Role).filter(Role.code == code, Role.is_deleted.is_(False)).first()
        if not role:
            role = Role(code=code, name=name)
            db.add(role)
            db.flush()
            print(f"[OK] Role created: {code}")
        else:
            print(f"[INFO] Role already exists: {code}")
        role_map[code] = role.id

    # --------------------------------------------------
    # 2. 系统管理员
    # --------------------------------------------------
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
        db.refresh(admin)
        # 分配 system_admin 角色
        admin_role = db.query(Role).filter(Role.code == "system_admin", Role.is_deleted.is_(False)).first()
        if admin_role:
            existing_ur = db.query(UserRole).filter(UserRole.user_id == admin.id, UserRole.role_id == admin_role.id).first()
            if not existing_ur:
                db.add(UserRole(user_id=admin.id, role_id=admin_role.id))
                db.commit()
                print("[OK] Admin role assigned: system_admin")
            else:
                print("[INFO] Admin role already assigned")
        print("[OK] Admin user created: admin / admin123")
    else:
        print("[INFO] Admin user already exists")
        # 确保已有 admin 也分配了 system_admin 角色
        db.refresh(admin)
        admin_role = db.query(Role).filter(Role.code == "system_admin", Role.is_deleted.is_(False)).first()
        if admin_role:
            existing_ur = db.query(UserRole).filter(UserRole.user_id == admin.id, UserRole.role_id == admin_role.id).first()
            if not existing_ur:
                db.add(UserRole(user_id=admin.id, role_id=admin_role.id))
                db.commit()
                print("[OK] Admin role assigned: system_admin")
            else:
                print("[INFO] Admin role already assigned")

    # --------------------------------------------------
    # 3. 报销三级审批模板（v1.2 冻结）
    # --------------------------------------------------
    # 模板1：0-499元  直属主管审批
    t1 = db.query(ApprovalTemplate).filter(
        ApprovalTemplate.code == "expense_level_1",
        ApprovalTemplate.is_deleted.is_(False),
    ).first()
    if not t1:
        t1 = ApprovalTemplate(
            name="报销审批-0至499元",
            code="expense_level_1",
            description="0～499元，直属主管审批",
            min_amount=0,
            max_amount=499.99,
            is_active=True,
        )
        db.add(t1)
        db.flush()
        db.add(ApprovalTemplateNode(
            template_id=t1.id,
            node_no=1,
            node_type="role",
            approver_role_id=role_map["department_head"],
            sort_no=1,
        ))
        print("[OK] Approval template created: expense_level_1 (0-499)")
    else:
        print("[INFO] Approval template already exists: expense_level_1")

    # 模板2：500-1999元  部门主管 + 财务
    t2 = db.query(ApprovalTemplate).filter(
        ApprovalTemplate.code == "expense_level_2",
        ApprovalTemplate.is_deleted.is_(False),
    ).first()
    if not t2:
        t2 = ApprovalTemplate(
            name="报销审批-500至1999元",
            code="expense_level_2",
            description="500～1999元，部门主管 + 财务",
            min_amount=500,
            max_amount=1999.99,
            is_active=True,
        )
        db.add(t2)
        db.flush()
        db.add(ApprovalTemplateNode(
            template_id=t2.id,
            node_no=1,
            node_type="role",
            approver_role_id=role_map["department_head"],
            sort_no=1,
        ))
        db.add(ApprovalTemplateNode(
            template_id=t2.id,
            node_no=2,
            node_type="role",
            approver_role_id=role_map["finance"],
            sort_no=2,
        ))
        print("[OK] Approval template created: expense_level_2 (500-1999)")
    else:
        print("[INFO] Approval template already exists: expense_level_2")

    # 模板3：2000元以上  部门主管 + 财务 + 管理层
    t3 = db.query(ApprovalTemplate).filter(
        ApprovalTemplate.code == "expense_level_3",
        ApprovalTemplate.is_deleted.is_(False),
    ).first()
    if not t3:
        t3 = ApprovalTemplate(
            name="报销审批-2000元以上",
            code="expense_level_3",
            description="2000元以上，部门主管 + 财务 + 管理层",
            min_amount=2000,
            max_amount=999999999.99,
            is_active=True,
        )
        db.add(t3)
        db.flush()
        db.add(ApprovalTemplateNode(
            template_id=t3.id,
            node_no=1,
            node_type="role",
            approver_role_id=role_map["department_head"],
            sort_no=1,
        ))
        db.add(ApprovalTemplateNode(
            template_id=t3.id,
            node_no=2,
            node_type="role",
            approver_role_id=role_map["finance"],
            sort_no=2,
        ))
        db.add(ApprovalTemplateNode(
            template_id=t3.id,
            node_no=3,
            node_type="role",
            approver_role_id=role_map["management"],
            sort_no=3,
        ))
        print("[OK] Approval template created: expense_level_3 (2000+)")
    else:
        print("[INFO] Approval template already exists: expense_level_3")

    db.commit()
    print("\n[ALL DONE] Bootstrap completed successfully.")

except Exception as e:
    print(f"[ERROR] {e}")
    db.rollback()
finally:
    db.close()
