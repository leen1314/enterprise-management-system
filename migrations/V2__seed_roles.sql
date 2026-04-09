-- V2 seed roles
INSERT INTO roles (code, name, description)
VALUES
('sys_admin', '系统管理员', '系统全量权限'),
('management', '公司管理层', '全量只读与指定审批权限'),
('dept_manager', '部门主管', '本部门管理权限'),
('project_owner', '项目负责人', '负责项目录入与维护权限'),
('employee', '普通员工', '报销申请与个人数据查看'),
('finance', '财务', '报销打款与财务统计')
ON CONFLICT (code) DO NOTHING;
