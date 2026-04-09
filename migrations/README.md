# Flyway Migrations

- `V1__init_schema.sql`: 初始化结构（来自 DDL 初稿）
- `V2__seed_roles.sql`: 初始化角色种子

执行示例:
flyway -url=jdbc:postgresql://127.0.0.1:5432/ems -user=postgres -password=*** migrate
