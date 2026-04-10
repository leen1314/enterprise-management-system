# 企业综合管理系统

**版本：** v1.2 | **技术栈：** FastAPI + PostgreSQL + React 18 + Ant Design 5

工程建设类项目管理系统，支持项目进度阶段管理、材料采购流程、预算成本控制、应收应付账款管理。

---

## 快速启动（Docker）

**前提：安装 Docker Desktop（Windows/Mac）或 Docker Engine（Linux）**

```bash
# 克隆项目后，在项目根目录执行
docker compose up -d

# 访问
# 前端：http://localhost:3000
# 后端 API：http://localhost:8000
# API 文档：http://localhost:8000/docs

# 初始化管理员账号
docker exec ems_backend python bootstrap.py
# 默认账号：admin / admin123
```

---

## 快速启动（本地开发）

### 1. 后端

```bash
cd ems_fastapi_scaffold

# 安装依赖（Python 3.12）
pip install -r requirements.txt

# 初始化数据库（全新环境只需运行一次，已有表则跳过）
python create_tables.py

# 升级数据库结构（v1.1 -> v1.2）
python migrate.py

# 初始化管理员账号 + 角色 + 审批模板
python bootstrap.py

# 启动服务
uvicorn app.main:app --reload --port 8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev
# 访问 http://localhost:3000
```

**环境变量（ems_fastapi_scaffold/.env）：**
```env
DATABASE_URL=postgresql+psycopg://postgres:123@127.0.0.1:5432/ems
JWT_SECRET_KEY=your-super-secret-key-change-in-production
FEISHU_APP_ID=your_feishu_app_id
FEISHU_APP_SECRET=your_feishu_app_secret
FEISHU_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/integrations/feishu/oauth/callback
FEISHU_CARD_URL_PREFIX=http://localhost:3000/approval
```

---

## 功能模块

| 模块 | 路径 | 说明 |
|------|------|------|
| 登录 | `/login` | 账号密码登录 |
| 总览看板 | `/dashboard` | 项目指标、预警概览 |
| 项目管理 | `/projects` | 项目列表、详情（含阶段/材料/预算/应收应付） |
| 报销管理 | `/expense-claims` | 报销申请、提交、查看 |
| 待我审批 | `/approval` | 审批通过/拒绝/退回 |
| 用户管理 | `/admin/users` | 用户增删改、启用禁用 |
| 预警管理 | `/admin/warnings` | 逾期/超支预警 |
| 系统管理 | `/admin/system` | 部门、角色、权限配置 |

### 项目详情页功能（工程建设扩展）

- **项目信息** — 基本信息 + 成本统计面板
- **阶段** — 项目进度阶段管理（添加/编辑/排序）
- **材料采购** — 材料分类 → 材料库 → 采购申请 → 采购单 → 入库记录
- **预算控制** — 预算总额、实际支出、待支付、偏差率
- **应收应付** — 应收账款/应付账款登记、收付款更新

---

## 核心接口

```
POST /api/v1/auth/password/login        # 账号密码登录
POST /api/v1/auth/register              # 用户注册
GET  /api/v1/auth/me                    # 当前用户信息
GET  /api/v1/projects                   # 项目列表
GET  /api/v1/projects/{id}              # 项目详情
GET  /api/v1/project-ext/projects/{id}/phases           # 项目阶段
POST /api/v1/project-ext/projects/{id}/phases           # 创建阶段
GET  /api/v1/project-ext/material-requests             # 材料采购申请
POST /api/v1/project-ext/material-requests             # 创建采购申请
GET  /api/v1/project-ext/purchase-orders                # 采购单
POST /api/v1/project-ext/purchase-orders                # 创建采购单
POST /api/v1/project-ext/purchase-orders/{id}/confirm  # 确认采购单
GET  /api/v1/project-ext/material-stocks                # 入库记录
POST /api/v1/project-ext/material-stocks                # 创建入库记录
GET  /api/v1/project-ext/project-receivables            # 应收账款
POST /api/v1/project-ext/project-receivables            # 创建应收
GET  /api/v1/project-ext/project-payables               # 应付账款
POST /api/v1/project-ext/project-payables               # 创建应付
POST /api/v1/expense-claims              # 新建报销
POST /api/v1/expense-claims/{id}/submit # 提交报销
POST /api/v1/approval/tasks/{id}/approve # 审批通过
```

完整 API 文档见 `/docs`（Swagger UI）。

---

## 目录结构

```
企业管理系统/
├── docker-compose.yml          # Docker 一键启动配置
├── .env.example                # 环境变量示例
├── README.md
├── 企业管理系统需求文档.md
│
├── ems_fastapi_scaffold/        # 后端（FastAPI）
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── bootstrap.py            # 创建管理员账号
│   ├── create_tables.py        # 初始化数据库表
│   ├── .env                    # 本地环境变量
│   └── app/
│       ├── main.py
│       ├── api/v1/endpoints/   # API 路由
│       ├── db/models.py         # 数据库模型
│       └── schemas/            # Pydantic schemas
│
└── frontend/                   # 前端（React + Vite）
    ├── Dockerfile
    ├── nginx.conf              # 生产环境 Nginx 配置
    ├── package.json
    └── src/
        ├── api/               # API 调用封装
        ├── pages/             # 页面组件
        └── components/        # 通用组件
```

---

## 数据库

- **PostgreSQL 16**（Docker 内置，或本地安装）
- 默认端口：`5432`
- 默认账号：`postgres / 123`
- 默认数据库：`ems`

---

*本项目用于学习与内部使用。生产环境部署请更换所有默认密钥和密码。*
