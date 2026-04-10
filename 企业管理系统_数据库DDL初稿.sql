-- 企业综合管理系统 - PostgreSQL DDL 初稿
-- 版本: v1.2
-- 日期: 2026-04-09

BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE user_status AS ENUM ('active', 'disabled');
CREATE TYPE project_status AS ENUM ('not_started', 'in_progress', 'paused', 'completed', 'accepted');
CREATE TYPE report_type AS ENUM ('daily', 'weekly');
CREATE TYPE cost_category AS ENUM ('labor', 'material', 'machinery', 'other');
CREATE TYPE expense_status AS ENUM (
  'draft',
  'submitted',
  'in_approval',
  'returned',
  'rejected',
  'approved_pending_payment',
  'paid',
  'cancelled'
);
CREATE TYPE approval_node_type AS ENUM ('fixed_user', 'role', 'countersign', 'orsign', 'condition');
CREATE TYPE approval_task_status AS ENUM ('pending', 'approved', 'rejected', 'returned', 'skipped', 'timeout');
CREATE TYPE notification_channel AS ENUM ('feishu', 'email', 'sms', 'inapp');
CREATE TYPE notification_status AS ENUM ('pending', 'sent', 'failed');

CREATE TABLE departments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(100) NOT NULL,
  code VARCHAR(64),
  parent_id UUID REFERENCES departments(id),
  manager_user_id UUID,
  sort_no INT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_departments_code UNIQUE (code)
);

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  username VARCHAR(64),
  password_hash TEXT,
  feishu_open_id VARCHAR(128),
  feishu_union_id VARCHAR(128),
  real_name VARCHAR(100) NOT NULL,
  email VARCHAR(128),
  phone VARCHAR(32),
  title VARCHAR(100),
  department_id UUID REFERENCES departments(id),
  status user_status NOT NULL DEFAULT 'active',
  last_login_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX uq_users_username_not_deleted
  ON users(username)
  WHERE username IS NOT NULL AND is_deleted = FALSE;

CREATE UNIQUE INDEX uq_users_feishu_open_id_not_deleted
  ON users(feishu_open_id)
  WHERE feishu_open_id IS NOT NULL AND is_deleted = FALSE;

CREATE TABLE roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code VARCHAR(64) NOT NULL,
  name VARCHAR(100) NOT NULL,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_roles_code UNIQUE (code)
);

CREATE TABLE permissions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  module VARCHAR(64) NOT NULL,
  action VARCHAR(64) NOT NULL,
  resource VARCHAR(128),
  name VARCHAR(128) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_permissions_module_action_resource UNIQUE (module, action, resource)
);

CREATE TABLE role_permissions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  role_id UUID NOT NULL REFERENCES roles(id),
  permission_id UUID NOT NULL REFERENCES permissions(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  CONSTRAINT uq_role_permissions UNIQUE (role_id, permission_id)
);

CREATE TABLE user_roles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id),
  role_id UUID NOT NULL REFERENCES roles(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  CONSTRAINT uq_user_roles UNIQUE (user_id, role_id)
);

ALTER TABLE departments
  ADD CONSTRAINT fk_departments_manager_user
  FOREIGN KEY (manager_user_id) REFERENCES users(id);

CREATE TABLE projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code VARCHAR(64) NOT NULL,
  name VARCHAR(200) NOT NULL,
  project_type VARCHAR(64) NOT NULL,
  location VARCHAR(255),
  plan_start_date DATE,
  plan_end_date DATE,
  actual_start_date DATE,
  actual_end_date DATE,
  contract_amount NUMERIC(14,2) NOT NULL DEFAULT 0,
  budget_amount NUMERIC(14,2) NOT NULL DEFAULT 0,
  status project_status NOT NULL DEFAULT 'not_started',
  owner_user_id UUID NOT NULL REFERENCES users(id),
  department_id UUID REFERENCES departments(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_projects_code UNIQUE (code),
  CONSTRAINT ck_projects_date CHECK (plan_end_date IS NULL OR plan_start_date IS NULL OR plan_end_date >= plan_start_date)
);

CREATE TABLE project_members (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id),
  user_id UUID NOT NULL REFERENCES users(id),
  member_role VARCHAR(64),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  CONSTRAINT uq_project_members UNIQUE (project_id, user_id)
);

CREATE TABLE project_milestones (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id),
  name VARCHAR(200) NOT NULL,
  sort_no INT NOT NULL DEFAULT 0,
  plan_finish_date DATE,
  actual_finish_date DATE,
  progress_percent NUMERIC(5,2) NOT NULL DEFAULT 0,
  is_warning BOOLEAN NOT NULL DEFAULT FALSE,
  warning_reason VARCHAR(255),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT ck_milestone_progress CHECK (progress_percent >= 0 AND progress_percent <= 100)
);

CREATE TABLE project_reports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id),
  report_type report_type NOT NULL,
  report_date DATE NOT NULL,
  content TEXT NOT NULL,
  reporter_user_id UUID NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ
);

CREATE TABLE project_costs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id),
  cost_date DATE NOT NULL,
  category cost_category NOT NULL,
  amount NUMERIC(14,2) NOT NULL,
  description VARCHAR(500),
  creator_user_id UUID NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT ck_project_costs_amount CHECK (amount >= 0)
);

CREATE TABLE approval_templates (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(100) NOT NULL,
  expense_type VARCHAR(64) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  version_no INT NOT NULL DEFAULT 1,
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_approval_templates_name_version UNIQUE (name, version_no)
);

CREATE TABLE approval_template_nodes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  template_id UUID NOT NULL REFERENCES approval_templates(id),
  node_no INT NOT NULL,
  node_name VARCHAR(100) NOT NULL,
  node_type approval_node_type NOT NULL,
  approver_user_id UUID REFERENCES users(id),
  approver_role_id UUID REFERENCES roles(id),
  condition_expr VARCHAR(500),
  timeout_hours INT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_approval_template_nodes UNIQUE (template_id, node_no)
);

CREATE TABLE expense_claims (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  claim_no VARCHAR(32) NOT NULL,
  applicant_user_id UUID NOT NULL REFERENCES users(id),
  department_id UUID REFERENCES departments(id),
  expense_type VARCHAR(64) NOT NULL,
  related_project_id UUID REFERENCES projects(id),
  total_amount NUMERIC(14,2) NOT NULL DEFAULT 0,
  status expense_status NOT NULL DEFAULT 'draft',
  current_node_no INT,
  submit_time TIMESTAMPTZ,
  approved_time TIMESTAMPTZ,
  paid_time TIMESTAMPTZ,
  payment_method VARCHAR(64),
  payment_reference_no VARCHAR(128),
  payment_remark VARCHAR(500),
  reason VARCHAR(500),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT uq_expense_claims_claim_no UNIQUE (claim_no),
  CONSTRAINT ck_expense_claims_total_amount CHECK (total_amount >= 0)
);

CREATE TABLE expense_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  claim_id UUID NOT NULL REFERENCES expense_claims(id),
  expense_date DATE NOT NULL,
  amount NUMERIC(14,2) NOT NULL,
  description VARCHAR(500),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT ck_expense_items_amount CHECK (amount >= 0)
);

CREATE TABLE expense_attachments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  claim_id UUID NOT NULL REFERENCES expense_claims(id),
  item_id UUID REFERENCES expense_items(id),
  file_name VARCHAR(255) NOT NULL,
  file_path VARCHAR(500) NOT NULL,
  file_size BIGINT NOT NULL,
  file_mime VARCHAR(128),
  uploader_user_id UUID NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  CONSTRAINT ck_expense_attachments_file_size CHECK (file_size >= 0)
);

CREATE TABLE approval_instances (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  business_type VARCHAR(32) NOT NULL,
  business_id UUID NOT NULL,
  template_id UUID NOT NULL REFERENCES approval_templates(id),
  status expense_status NOT NULL DEFAULT 'submitted',
  current_node_no INT,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ended_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ
);

CREATE TABLE approval_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  instance_id UUID NOT NULL REFERENCES approval_instances(id),
  node_id UUID NOT NULL REFERENCES approval_template_nodes(id),
  node_no INT NOT NULL,
  approver_user_id UUID NOT NULL REFERENCES users(id),
  status approval_task_status NOT NULL DEFAULT 'pending',
  comment VARCHAR(1000),
  acted_at TIMESTAMPTZ,
  timeout_at TIMESTAMPTZ,
  feishu_instance_id VARCHAR(128),  -- 飞书审批实例ID，回调时匹配
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by UUID,
  updated_by UUID,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ
);

CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  channel notification_channel NOT NULL,
  receiver_user_id UUID NOT NULL REFERENCES users(id),
  biz_type VARCHAR(32),
  biz_id UUID,
  title VARCHAR(200) NOT NULL,
  content TEXT,
  payload JSONB,
  status notification_status NOT NULL DEFAULT 'pending',
  retry_count INT NOT NULL DEFAULT 0,
  last_error TEXT,
  sent_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id VARCHAR(64),
  user_id UUID REFERENCES users(id),
  action VARCHAR(128) NOT NULL,
  module VARCHAR(64) NOT NULL,
  resource_id UUID,
  method VARCHAR(16),
  path VARCHAR(255),
  ip VARCHAR(64),
  user_agent VARCHAR(512),
  before_data JSONB,
  after_data JSONB,
  result VARCHAR(32),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE idempotency_keys (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  idempotency_key VARCHAR(128) NOT NULL,
  scope VARCHAR(64) NOT NULL,
  request_hash VARCHAR(128) NOT NULL,
  response_snapshot JSONB,
  expired_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_idempotency_keys UNIQUE (idempotency_key, scope)
);

CREATE INDEX idx_users_department_id ON users(department_id);
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_projects_owner_user_id ON projects(owner_user_id);
CREATE INDEX idx_projects_status ON projects(status);
CREATE INDEX idx_projects_department_id ON projects(department_id);
CREATE INDEX idx_project_milestones_project_id ON project_milestones(project_id);
CREATE INDEX idx_project_reports_project_id_report_date ON project_reports(project_id, report_date DESC);
CREATE INDEX idx_project_costs_project_id_cost_date ON project_costs(project_id, cost_date DESC);
CREATE INDEX idx_expense_claims_applicant_user_id ON expense_claims(applicant_user_id);
CREATE INDEX idx_expense_claims_status ON expense_claims(status);
CREATE INDEX idx_expense_claims_related_project_id ON expense_claims(related_project_id);
CREATE INDEX idx_expense_items_claim_id ON expense_items(claim_id);
CREATE INDEX idx_approval_instances_business ON approval_instances(business_type, business_id);
CREATE INDEX idx_approval_tasks_instance_id ON approval_tasks(instance_id);
CREATE INDEX idx_approval_tasks_approver_user_id_status ON approval_tasks(approver_user_id, status);
CREATE INDEX idx_notifications_receiver_status ON notifications(receiver_user_id, status);
CREATE INDEX idx_audit_logs_user_id_created_at ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_module_action_created_at ON audit_logs(module, action, created_at DESC);

-- 更新时间触发器
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_departments_updated_at BEFORE UPDATE ON departments FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_roles_updated_at BEFORE UPDATE ON roles FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_permissions_updated_at BEFORE UPDATE ON permissions FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_projects_updated_at BEFORE UPDATE ON projects FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_project_milestones_updated_at BEFORE UPDATE ON project_milestones FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_project_reports_updated_at BEFORE UPDATE ON project_reports FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_project_costs_updated_at BEFORE UPDATE ON project_costs FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_approval_templates_updated_at BEFORE UPDATE ON approval_templates FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_approval_template_nodes_updated_at BEFORE UPDATE ON approval_template_nodes FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_expense_claims_updated_at BEFORE UPDATE ON expense_claims FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_expense_items_updated_at BEFORE UPDATE ON expense_items FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_approval_instances_updated_at BEFORE UPDATE ON approval_instances FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_approval_tasks_updated_at BEFORE UPDATE ON approval_tasks FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_notifications_updated_at BEFORE UPDATE ON notifications FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 种子角色（可按需调整）
INSERT INTO roles (code, name, description)
VALUES
('sys_admin', '系统管理员', '系统全量权限'),
('management', '公司管理层', '全量只读与指定审批权限'),
('dept_manager', '部门主管', '本部门管理权限'),
('project_owner', '项目负责人', '负责项目录入与维护权限'),
('employee', '普通员工', '报销申请与个人数据查看'),
('finance', '财务', '报销打款与财务统计')
ON CONFLICT (code) DO NOTHING;

COMMIT;
