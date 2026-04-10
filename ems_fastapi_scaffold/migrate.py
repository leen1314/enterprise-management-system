# migrate.py — 在 ems_fastapi_scaffold/ 目录下运行一次即可
# 用途：将 v1.1 数据库结构升级到 v1.2
# 如有多环境差异，可分别在 dev/test/prod 环境执行
from sqlalchemy import text
from app.db.session import engine

MIGRATIONS = [
    # v1.2 新增字段
    {
        "desc": "approval_tasks: 新增 feishu_instance_id 字段（飞书审批实例ID）",
        "sql": """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'approval_tasks' AND column_name = 'feishu_instance_id'
                ) THEN
                    ALTER TABLE approval_tasks ADD COLUMN feishu_instance_id VARCHAR(128);
                END IF;
            END $$;
        """,
    },
    # v1.2 审批模板新节点类型
    {
        "desc": "approval_template_nodes: 确保 node_type 支持 role 类型（已有，无需变更）",
        "sql": None,
    },
]


def run_migrations():
    with engine.connect() as conn:
        for m in MIGRATIONS:
            if m["sql"] is None:
                print(f"[SKIP] {m['desc']}")
                continue
            try:
                conn.execute(text(m["sql"]))
                conn.commit()
                print(f"[OK]   {m['desc']}")
            except Exception as e:
                # 重复执行不报错（如已执行过）
                print(f"[WARN] {m['desc']}: {e}")
    print("\n[ALL DONE] Migration completed.")


if __name__ == "__main__":
    print("Running v1.2 migrations...\n")
    run_migrations()
