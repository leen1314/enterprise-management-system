# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

企业综合管理系统 (EMS) — 工程建设类项目管理系统，支持项目进度阶段管理、材料采购流程、预算成本控制、应收应付账款管理。

**版本：** v1.2 | **技术栈：** FastAPI + PostgreSQL + React 18 + Ant Design 5 + Vite

---

## 开发命令

### Docker 一键启动
```bash
docker compose up -d
# 前端: http://localhost:3000
# 后端 API: http://localhost:8000
# API 文档: http://localhost:8000/docs
```

### 本地开发

**后端 (ems_fastapi_scaffold/)**
```bash
cd ems_fastapi_scaffold
pip install -r requirements.txt
python create_tables.py      # 初始化数据库（新环境只需一次）
python bootstrap.py           # 创建管理员账号（默认 admin/admin123）
uvicorn app.main:app --reload --port 8000
```

**前端 (frontend/)**
```bash
cd frontend
npm install
npm run dev    # 访问 http://localhost:3000
```

---

## 架构概览

### 后端 (FastAPI + SQLAlchemy)

```
ems_fastapi_scaffold/app/
├── main.py              # FastAPI 应用入口，lifespan 管理调度器
├── api/router.py        # 路由汇总（/api/v1 前缀）
├── db/
│   ├── models.py         # 所有 SQLAlchemy 模型
│   ├── session.py        # 数据库会话
│   └── base.py           # Base 类
├── schemas/              # Pydantic schemas（请求/响应模型）
├── core/
│   ├── config.py         # 配置管理
│   ├── scheduler.py      # APScheduler 预警调度器
│   └── file_storage.py   # 本地文件存储
└── api/v1/endpoints/     # API 路由（auth, project, expense, approval, feishu 等）
```

### 前端 (React + Vite + Ant Design)

```
frontend/src/
├── api/          # Axios API 封装（auth, project, expense, approval, report, system）
├── pages/        # 页面组件（Login, Dashboard, ProjectList, ProjectDetail, ExpenseClaim, Approval 等）
├── components/   # 通用组件（MainLayout）
└── hooks/        # React Hooks（useAuth）
```

### 数据库 Migration
使用 Flyway，迁移文件位于 `migrations/` 目录：
- `V1__init_schema.sql` — 初始化表结构
- `V2__seed_roles.sql` — 角色种子数据

## 数据库

- **PostgreSQL 16** — 默认端口 5432，账号 postgres/123，数据库 ems
- **DDL 文件：** `企业管理系统_数据库DDL初稿.sql`
- **业务规则：** `业务规则.txt`

---

## 核心业务模型

| 模型 | 说明 |
|------|------|
| `Project` | 项目（合同金额、预算、状态、负责人） |
| `ProjectPhase` | 项目阶段（进度百分比、起止日期） |
| `MaterialRequest` → `PurchaseOrder` → `MaterialStock` | 材料采购流程 |
| `ProjectReceivable` / `ProjectPayable` | 应收/应付账款 |
| `ExpenseClaim` | 报销申请（含状态机） |
| `ApprovalTemplate` / `ApprovalTask` | 多级审批模板与任务 |
| `Warning` | 逾期/超支预警 |

---

## 项目类型字典
`新建` | `改造` | `运维` | `拆除`

## 报销分级审批规则
| 金额范围 | 审批流程 |
|---------|---------|
| 0~500 元 | 直属主管审批 |
| 500~2000 元 | 部门主管 → 财务 |
| 2000 元以上 | 部门主管 → 财务 → 管理层 |

## 飞书集成

可选功能，需配置 `.env` 中的 `FEISHU_APP_ID` 和 `FEISHU_APP_SECRET`：
- 扫码登录
- 审批卡片推送
- 审批回调处理
