# 企业综合管理系统 OpenAPI 接口清单（按 FR 编号）

**版本：** v1.1  
**日期：** 2026-04-08  
**说明：** 本文为接口范围清单，便于后续生成正式 `openapi.yaml`。

---

## 1. 通用约定

- 基础路径：`/api/v1`
- 鉴权：`Authorization: Bearer <access_token>`（登录与刷新除外）
- 请求头：创建类接口支持 `Idempotency-Key`
- 响应结构：

```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "request_id": "req_xxx"
}
```

- 分页参数：`page`、`page_size`（默认 1/20，最大 100）

---

## 2. 认证与会话

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-USER-001 | POST | `/auth/feishu/login` | 飞书登录换取系统 token | 公开 |
| FR-USER-001 | POST | `/auth/password/login` | 账号密码登录（可关闭） | 公开 |
| FR-USER-001 | POST | `/auth/refresh` | 刷新 Access Token | 登录态 |
| FR-USER-001 | POST | `/auth/logout` | 注销登录 | 登录态 |
| FR-USER-005 | GET | `/auth/me` | 获取当前用户与权限点 | 登录态 |

---

## 3. 用户、组织与权限

### 3.1 用户管理

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-USER-002 | GET | `/users` | 用户列表（支持部门/状态筛选） | 系统管理员 |
| FR-USER-002 | POST | `/users` | 创建用户 | 系统管理员 |
| FR-USER-002 | GET | `/users/{id}` | 用户详情 | 系统管理员 |
| FR-USER-002 | PATCH | `/users/{id}` | 更新用户 | 系统管理员 |
| FR-USER-002 | PATCH | `/users/{id}/status` | 启用/禁用用户 | 系统管理员 |

### 3.2 部门管理

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-USER-003 | GET | `/departments/tree` | 部门树 | 系统管理员 |
| FR-USER-003 | POST | `/departments` | 创建部门 | 系统管理员 |
| FR-USER-003 | PATCH | `/departments/{id}` | 更新部门 | 系统管理员 |
| FR-USER-003 | DELETE | `/departments/{id}` | 删除部门 | 系统管理员 |

### 3.3 角色与权限

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-USER-004 | GET | `/roles` | 角色列表 | 系统管理员 |
| FR-USER-004 | POST | `/roles` | 创建角色 | 系统管理员 |
| FR-USER-004 | PATCH | `/roles/{id}` | 更新角色 | 系统管理员 |
| FR-USER-004 | GET | `/permissions` | 权限点列表 | 系统管理员 |
| FR-USER-004 | PUT | `/roles/{id}/permissions` | 角色绑定权限点 | 系统管理员 |
| FR-USER-004 | PUT | `/users/{id}/roles` | 用户绑定角色 | 系统管理员 |

---

## 4. 项目监控

### 4.1 项目基础信息

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-001 | GET | `/projects` | 项目列表（状态/负责人/时间筛选） | 数据权限内 |
| FR-PROJ-001 | POST | `/projects` | 创建项目 | 管理员/主管 |
| FR-PROJ-001 | GET | `/projects/{id}` | 项目详情 | 数据权限内 |
| FR-PROJ-001 | PATCH | `/projects/{id}` | 更新项目 | 数据权限内可编辑 |
| FR-PROJ-001 | DELETE | `/projects/{id}` | 删除项目（软删） | 管理员 |

### 4.2 项目成员

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-001 | GET | `/projects/{id}/members` | 成员列表 | 数据权限内 |
| FR-PROJ-001 | POST | `/projects/{id}/members` | 添加成员 | 数据权限内可编辑 |
| FR-PROJ-001 | DELETE | `/projects/{id}/members/{user_id}` | 移除成员 | 数据权限内可编辑 |

### 4.3 里程碑与进度

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-002 | GET | `/projects/{id}/milestones` | 里程碑列表 | 数据权限内 |
| FR-PROJ-002 | POST | `/projects/{id}/milestones` | 新增里程碑 | 数据权限内可编辑 |
| FR-PROJ-002 | PATCH | `/projects/{id}/milestones/{milestone_id}` | 更新里程碑进度 | 数据权限内可编辑 |
| FR-PROJ-002 | DELETE | `/projects/{id}/milestones/{milestone_id}` | 删除里程碑 | 数据权限内可编辑 |

### 4.4 日报/周报

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-003 | GET | `/projects/{id}/reports` | 日报周报列表 | 数据权限内 |
| FR-PROJ-003 | POST | `/projects/{id}/reports` | 新增日报/周报 | 数据权限内可编辑 |
| FR-PROJ-003 | GET | `/projects/{id}/reports/{report_id}` | 报告详情 | 数据权限内 |

### 4.5 项目费用

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-004 | GET | `/projects/{id}/costs` | 项目费用列表 | 数据权限内 |
| FR-PROJ-004 | POST | `/projects/{id}/costs` | 新增费用 | 数据权限内可编辑/财务 |
| FR-PROJ-004 | PATCH | `/projects/{id}/costs/{cost_id}` | 更新费用 | 数据权限内可编辑/财务 |
| FR-PROJ-004 | GET | `/projects/{id}/costs/summary` | 预算对比与超支统计 | 数据权限内 |

### 4.6 项目看板

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-PROJ-005 | GET | `/dashboard/projects/overview` | 项目总览指标 | 管理层/管理员/主管 |
| FR-PROJ-005 | GET | `/dashboard/projects/warnings` | 预警项目列表 | 管理层/管理员/主管 |

---

## 5. 报销审批

### 5.1 报销申请

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-001 | GET | `/expense-claims` | 报销单列表 | 数据权限内 |
| FR-EXP-001 | POST | `/expense-claims` | 创建报销草稿 | 登录态 |
| FR-EXP-001 | GET | `/expense-claims/{id}` | 报销详情 | 数据权限内 |
| FR-EXP-001 | PATCH | `/expense-claims/{id}` | 编辑草稿/退回单据 | 申请人 |
| FR-EXP-001 | DELETE | `/expense-claims/{id}` | 作废报销单 | 申请人/管理员 |

### 5.2 报销明细与附件

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-001 | POST | `/expense-claims/{id}/items` | 新增报销明细 | 申请人 |
| FR-EXP-001 | PATCH | `/expense-claims/{id}/items/{item_id}` | 更新报销明细 | 申请人 |
| FR-EXP-001 | DELETE | `/expense-claims/{id}/items/{item_id}` | 删除报销明细 | 申请人 |
| FR-EXP-001 | POST | `/expense-claims/{id}/attachments` | 上传附件 | 申请人 |
| FR-EXP-001 | DELETE | `/expense-claims/{id}/attachments/{attachment_id}` | 删除附件 | 申请人 |

### 5.3 提交与审批

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-002 | POST | `/expense-claims/{id}/submit` | 提交报销并生成单号 | 申请人 |
| FR-EXP-004 | GET | `/approval/tasks/todo` | 我的待审批任务 | 审批人 |
| FR-EXP-004 | POST | `/approval/tasks/{task_id}/approve` | 审批通过 | 审批人 |
| FR-EXP-004 | POST | `/approval/tasks/{task_id}/reject` | 审批拒绝 | 审批人 |
| FR-EXP-004 | POST | `/approval/tasks/{task_id}/return` | 审批退回 | 审批人 |
| FR-EXP-004 | GET | `/expense-claims/{id}/approval-history` | 审批轨迹 | 数据权限内 |

### 5.4 审批模板

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-003 | GET | `/approval/templates` | 模板列表 | 系统管理员 |
| FR-EXP-003 | POST | `/approval/templates` | 创建模板 | 系统管理员 |
| FR-EXP-003 | PATCH | `/approval/templates/{id}` | 更新模板 | 系统管理员 |
| FR-EXP-003 | POST | `/approval/templates/{id}/publish` | 发布模板版本 | 系统管理员 |
| FR-EXP-003 | GET | `/approval/templates/{id}/nodes` | 模板节点详情 | 系统管理员 |

### 5.5 财务打款

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-005 | POST | `/expense-claims/{id}/pay` | 财务确认打款 | 财务 |
| FR-EXP-005 | GET | `/expense-claims/payment/pending` | 待打款列表 | 财务 |

### 5.6 报销统计

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-EXP-006 | GET | `/reports/expenses/summary` | 报销统计汇总 | 管理层/财务/主管 |
| FR-EXP-006 | GET | `/reports/expenses/export` | 导出 Excel/PDF | 管理层/财务/主管 |

---

## 6. 飞书集成

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-FS-001 | GET | `/integrations/feishu/oauth/url` | 获取飞书登录地址 | 公开 |
| FR-FS-001 | GET | `/integrations/feishu/oauth/callback` | 飞书登录回调 | 公开 |
| FR-FS-002 | POST | `/integrations/feishu/messages/send` | 发送飞书消息（内部服务） | 系统服务 |
| FR-FS-003 | POST | `/integrations/feishu/events/callback` | 飞书事件回调接收 | 公开（验签） |

---

## 7. 报表与看板

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-RPT-001 | GET | `/reports/projects/progress` | 项目进度汇总 | 管理层/主管 |
| FR-RPT-002 | GET | `/reports/projects/cost-analysis` | 项目费用分析 | 管理层/财务/主管 |
| FR-RPT-003 | GET | `/reports/expenses/by-dimension` | 报销多维统计 | 管理层/财务/主管 |
| FR-RPT-004 | GET | `/reports/{report_code}/export` | 通用导出接口 | 管理层/财务/主管 |

---

## 8. 系统管理与审计

| FR | 方法 | 路径 | 说明 | 权限 |
|----|------|------|------|------|
| FR-SYS-001 | GET | `/system/settings` | 系统参数查询 | 系统管理员 |
| FR-SYS-001 | PATCH | `/system/settings` | 系统参数更新 | 系统管理员 |
| FR-SYS-003 | GET | `/system/audit-logs` | 审计日志查询 | 系统管理员 |
| FR-SYS-004 | GET | `/system/backups` | 备份记录查询 | 系统管理员 |
| FR-SYS-004 | POST | `/system/backups/run` | 手动触发备份 | 系统管理员 |

---

## 9. 关键请求体示例

### 9.1 创建报销申请 `POST /expense-claims`

```json
{
  "expense_type": "travel",
  "related_project_id": "4d98fca4-d3ff-4749-88f8-a4fd0d6b1904",
  "reason": "外地项目巡检",
  "items": [
    {
      "expense_date": "2026-04-07",
      "amount": 1280.50,
      "description": "往返交通费用"
    }
  ]
}
```

### 9.2 审批通过 `POST /approval/tasks/{task_id}/approve`

```json
{
  "comment": "同意，符合制度"
}
```

### 9.3 财务打款 `POST /expense-claims/{id}/pay`

```json
{
  "payment_method": "bank_transfer",
  "payment_reference_no": "PS202604080001",
  "payment_remark": "已打款至员工工资卡"
}
```

---

## 10. 下一步落地

1. 基于本清单产出正式 `openapi.yaml`。
2. 按 FR 编号在代码中建立路由与权限点映射表。
3. 先实现 P0 接口：认证、项目、报销、审批、打款、飞书回调。
