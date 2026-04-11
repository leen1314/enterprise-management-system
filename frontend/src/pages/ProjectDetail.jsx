import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Tabs, Card, Descriptions, Tag, Button, Table, Progress, Space, Typography, Modal, message, Form, Input, DatePicker, InputNumber, Select, Divider, Statistic, Row, Col, Upload } from 'antd'
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons'
import { projectApi } from '../api/project'
import { projectExtApi } from '../api/projectExt'
import dayjs from 'dayjs'

const { Title, Text } = Typography

const STATUS_MAP = {
  not_started: { color: 'default', text: '未启动' },
  in_progress: { color: 'processing', text: '进行中' },
  completed: { color: 'success', text: '已完成' },
  accepted: { color: 'success', text: '已验收' },
}

export default function ProjectDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [project, setProject] = useState(null)
  const [milestones, setMilestones] = useState([])
  const [reports, setReports] = useState([])
  const [costs, setCosts] = useState([])
  const [summary, setSummary] = useState(null)
  const [members, setMembers] = useState([])
  const [phases, setPhases] = useState([])
  const [stocks, setStocks] = useState([])
  const [receivables, setReceivables] = useState([])
  const [payables, setPayables] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchAll = async () => {
    setLoading(true)
    try {
      const [proj, ms, rp, ct, sm, mb, ph, st, rc, py] = await Promise.all([
        projectApi.get(id).catch(() => ({})),
        projectApi.milestones(id).catch(() => []),
        projectApi.reports(id).catch(() => []),
        projectApi.costs(id).catch(() => []),
        projectApi.costSummary(id).catch(() => ({})),
        projectApi.members(id).catch(() => []),
        projectExtApi.phases(id).catch(() => []),
        projectExtApi.stocks({ project_id: id }).catch(() => []),
        projectExtApi.receivables({ project_id: id }).catch(() => []),
        projectExtApi.payables({ project_id: id }).catch(() => []),
      ])
      setProject(proj?.data || {})
      setMilestones(ms?.data?.items || ms?.data || [])
      setReports(rp?.data?.items || rp?.data || [])
      setCosts(ct?.data?.items || ct?.data || [])
      setSummary(sm?.data || {})
      setMembers(mb?.data?.items || mb?.data || [])
      setPhases(ph?.data || [])
      setStocks(st?.data?.items || st?.data || [])
      setReceivables(rc?.data?.items || rc?.data || [])
      setPayables(py?.data?.items || py?.data || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchAll() }, [id])

  const statusTag = STATUS_MAP[project?.status] || { color: 'default', text: project?.status }

  return (
    <div>
      <Button onClick={() => navigate('/projects')}>返回列表</Button>
      <div style={{ margin: '16px 0' }}>
        <Space>
          <Title level={4} style={{ margin: 0 }}>{project?.name}</Title>
          <Tag color={statusTag.color}>{statusTag.text}</Tag>
        </Space>
        <div style={{ color: '#888', marginTop: 4 }}>编号：{project?.code}</div>
      </div>

      <Tabs
        items={[
          {
            key: 'info',
            label: '基本信息',
            children: <InfoTab project={project} summary={summary} />,
          },
          {
            key: 'phases',
            label: '项目阶段',
            children: <PhaseTab projectId={id} phases={phases} onUpdate={fetchAll} />,
          },
          {
            key: 'milestones',
            label: '里程碑',
            children: <MilestoneTab projectId={id} milestones={milestones} onUpdate={fetchAll} />,
          },
          {
            key: 'reports',
            label: '日报/周报',
            children: <ReportTab projectId={id} reports={reports} onUpdate={fetchAll} />,
          },
          {
            key: 'costs',
            label: '费用明细',
            children: <CostTab projectId={id} costs={costs} summary={summary} onUpdate={fetchAll} />,
          },
          {
            key: 'materials',
            label: '材料采购',
            children: <MaterialTab projectId={id} stocks={stocks} onUpdate={fetchAll} />,
          },
          {
            key: 'finance',
            label: '预算控制',
            children: <FinanceTab projectId={id} costs={costs} summary={summary} receivables={receivables} payables={payables} onUpdate={fetchAll} />,
          },
        ]}
      />
    </div>
  )
}

function InfoTab({ project, summary }) {
  return (
    <Card>
      <Descriptions column={2} bordered>
        <Descriptions.Item label="项目类型">{project?.project_type}</Descriptions.Item>
        <Descriptions.Item label="项目地点">{project?.location}</Descriptions.Item>
        <Descriptions.Item label="计划开始">{project?.plan_start_date}</Descriptions.Item>
        <Descriptions.Item label="计划结束">{project?.plan_end_date}</Descriptions.Item>
        <Descriptions.Item label="合同金额">¥{project?.contract_amount}</Descriptions.Item>
        <Descriptions.Item label="预算金额">¥{project?.budget_amount}</Descriptions.Item>
      </Descriptions>

      {summary && (
        <div style={{ marginTop: 24 }}>
          <Title level={5}>费用汇总</Title>
          <Row gutter={16}>
            <Col span={8}><Card><Statistic title="预算" value={parseFloat(summary.budget_amount) || 0} prefix="¥" /></Card></Col>
            <Col span={8}><Card><Statistic title="已发生" value={parseFloat(summary.total_cost) || 0} prefix="¥" valueStyle={{ color: '#ff4d4f' }} /></Card></Col>
            <Col span={8}>
              <Card>
                <Statistic
                  title="剩余"
                  value={Math.max(0, (parseFloat(summary.budget_amount) || 0) - (parseFloat(summary.total_cost) || 0))}
                  prefix="¥"
                  valueStyle={{ color: summary.over_budget ? '#ff4d4f' : '#52c41a' }}
                />
              </Card>
            </Col>
          </Row>
        </div>
      )}
    </Card>
  )
}

function PhaseTab({ projectId, phases, onUpdate }) {
  const [form] = Form.useForm()
  const [editForm] = Form.useForm()
  const [open, setOpen] = useState(false)
  const [editOpen, setEditOpen] = useState(false)
  const [editingPhase, setEditingPhase] = useState(null)
  const [updating, setUpdating] = useState(false)

  const isOverdue = (phase) => {
    if (phase.status === 'completed' || !phase.plan_end_date) return false
    return dayjs(phase.plan_end_date).isBefore(dayjs(), 'day')
  }

  const getStatus = (phase) => {
    if (phase.progress_percent >= 100) return 'completed'
    if (phase.progress_percent > 0) return 'in_progress'
    return 'pending'
  }

  const columns = [
    { title: '序号', dataIndex: 'sort_no', width: 60 },
    { title: '阶段名称', dataIndex: 'name' },
    { title: '计划开始', dataIndex: 'plan_start_date', width: 120 },
    { title: '计划结束', dataIndex: 'plan_end_date', width: 120, render: (v, r) => {
      const overdue = isOverdue(r)
      return <Text type={overdue ? 'danger' : undefined}>{v || '-'}</Text>
    }},
    { title: '实际开始', dataIndex: 'actual_start_date', width: 120, render: (v) => v || '-' },
    { title: '实际结束', dataIndex: 'actual_end_date', width: 120, render: (v) => v || '-' },
    {
      title: '进度(%)',
      dataIndex: 'progress_percent',
      width: 200,
      render: (v, r) => {
        const overdue = isOverdue(r)
        return <Progress percent={parseFloat(v) || 0} size="small" strokeColor={overdue ? '#ff4d4f' : undefined} />
      }
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 90,
      render: (v, r) => {
        const status = getStatus(r)
        const m = { pending: '待开始', in_progress: '进行中', completed: '已完成' }
        const overdue = isOverdue(r)
        return <Tag color={overdue ? 'error' : status === 'completed' ? 'success' : status === 'in_progress' ? 'processing' : 'default'}>{m[status] || status}</Tag>
      }
    },
    {
      title: '操作',
      width: 80,
      render: (_, record) => (
        <Button type="link" size="small" onClick={() => {
          setEditingPhase(record)
          editForm.setFieldsValue({
            name: record.name,
            sort_no: record.sort_no,
            plan_start_date: record.plan_start_date ? dayjs(record.plan_start_date) : null,
            plan_end_date: record.plan_end_date ? dayjs(record.plan_end_date) : null,
            actual_start_date: record.actual_start_date ? dayjs(record.actual_start_date) : null,
            actual_end_date: record.actual_end_date ? dayjs(record.actual_end_date) : null,
            progress_percent: record.progress_percent,
            status: getStatus(record),
          })
          setEditOpen(true)
        }}>
          更新进度
        </Button>
      )
    },
  ]

  const handleUpdatePhase = async () => {
    setUpdating(true)
    try {
      const values = await editForm.validateFields()
      const progress = values.progress_percent || 0
      const today = dayjs().format('YYYY-MM-DD')
      const data = {
        name: values.name,
        sort_no: values.sort_no,
        plan_start_date: values.plan_start_date ? dayjs(values.plan_start_date).format('YYYY-MM-DD') : undefined,
        plan_end_date: values.plan_end_date ? dayjs(values.plan_end_date).format('YYYY-MM-DD') : undefined,
        actual_start_date: values.actual_start_date ? dayjs(values.actual_start_date).format('YYYY-MM-DD') : (progress > 0 && !editingPhase.actual_start_date ? today : undefined),
        actual_end_date: values.actual_end_date ? dayjs(values.actual_end_date).format('YYYY-MM-DD') : (progress >= 100 ? today : undefined),
        progress_percent: progress,
        status: getStatus({ progress_percent: progress }),
      }
      await projectExtApi.updatePhase(editingPhase.id, data)
      message.success('阶段进度已更新')
      setEditOpen(false)
      setEditingPhase(null)
      onUpdate()
    } catch (err) {
      message.error(err.response?.data?.detail || '更新失败')
    } finally {
      setUpdating(false)
    }
  }

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增阶段
      </Button>
      <Table dataSource={phases} columns={columns} rowKey="id" pagination={false} size="small" />
      
      {/* 新增阶段 */}
      <Modal open={open} title="新增阶段" onOk={() => {
        form.validateFields().then(async (values) => {
          const data = {
            name: values.name,
            sort_no: values.sort_no || 0,
            progress_percent: values.progress_percent || 0,
            plan_start_date: values.plan_start_date ? dayjs(values.plan_start_date).format('YYYY-MM-DD') : undefined,
            plan_end_date: values.plan_end_date ? dayjs(values.plan_end_date).format('YYYY-MM-DD') : undefined,
          }
          await projectExtApi.createPhase(projectId, data)
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="阶段名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="sort_no" label="排序号"><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="plan_start_date" label="计划开始日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="plan_end_date" label="计划结束日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="progress_percent" label="完成进度(%)"><InputNumber min={0} max={100} style={{ width: '100%' }} /></Form.Item>
        </Form>
      </Modal>
      
      {/* 更新阶段进度 */}
      <Modal open={editOpen} title="更新阶段进度" onOk={handleUpdatePhase} confirmLoading={updating} onCancel={() => { setEditOpen(false); setEditingPhase(null) }}>
        <Form form={editForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="name" label="阶段名称"><Input disabled /></Form.Item>
          <Form.Item name="progress_percent" label="完成进度(%)" rules={[{ required: true }]}>
            <InputNumber min={0} max={100} style={{ width: '100%' }} />
          </Form.Item>
          <div style={{ color: '#888', fontSize: 12, marginBottom: 8 }}>
            提示：设置进度大于0时，实际开始日期将自动更新为今天；进度=100%时，实际结束日期自动更新为今天。
          </div>
          <Form.Item name="actual_start_date" label="实际开始日期">
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
          <Form.Item name="actual_end_date" label="实际结束日期">
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function MilestoneTab({ projectId, milestones, onUpdate }) {
  const [form] = Form.useForm()
  const [open, setOpen] = useState(false)

  const isOverdue = (m) => {
    if (m.progress_percent >= 100 || !m.plan_finish_date) return false
    return dayjs(m.plan_finish_date).isBefore(dayjs(), 'day')
  }

  const columns = [
    { title: '序号', dataIndex: 'sort_no', width: 60 },
    { title: '里程碑名称', dataIndex: 'name' },
    { title: '计划完成', dataIndex: 'plan_finish_date', width: 120, render: (v, r) => {
      const overdue = isOverdue(r)
      return <Text type={overdue ? 'danger' : undefined}>{v || '-'}</Text>
    }},
    { title: '实际完成', dataIndex: 'actual_finish_date', width: 120 },
    { title: '进度', dataIndex: 'progress_percent', width: 200,
      render: (v, r) => {
        const overdue = isOverdue(r)
        return <Progress percent={parseFloat(v) || 0} size="small" strokeColor={overdue ? '#ff4d4f' : undefined} />
      }
    },
  ]

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增里程碑
      </Button>
      <Table dataSource={milestones} columns={columns} rowKey="id" pagination={false} size="small" />
      <Modal open={open} title="新增里程碑" onOk={() => {
        form.validateFields().then(async (values) => {
          const data = {
            name: values.name,
            progress_percent: values.progress_percent || 0,
            plan_finish_date: values.plan_finish_date ? dayjs(values.plan_finish_date).format('YYYY-MM-DD') : undefined,
          }
          await projectApi.createMilestone(projectId, data)
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="里程碑名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="plan_finish_date" label="计划完成日期"><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="progress_percent" label="完成进度(%)"><InputNumber min={0} max={100} /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function ReportTab({ projectId, reports, onUpdate }) {
  const [form] = Form.useForm()
  const [open, setOpen] = useState(false)
  const [uploading, setUploading] = useState(false)

  const columns = [
    { title: '日期', dataIndex: 'report_date', width: 120 },
    { title: '类型', dataIndex: 'report_type', width: 80, render: (v) => v === 'daily' ? '日报' : '周报' },
    { title: '内容', dataIndex: 'content', ellipsis: true },
  ]

  const handleUpload = async (reportId, file) => {
    try {
      await projectApi.uploadReportAttachment(projectId, reportId, file)
      message.success('图片上传成功')
      onUpdate()
    } catch {
      message.error('上传失败')
    }
  }

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增报告
      </Button>
      <Table 
        dataSource={reports} 
        columns={columns} 
        rowKey="id" 
        pagination={false} 
        size="small"
        expandable={{
          expandedRowRender: (record) => <ReportDetail projectId={projectId} report={record} onUpdate={onUpdate} />,
        }}
      />
      <Modal open={open} title="新增报告" onOk={() => {
        form.validateFields().then(async (values) => {
          const data = {
            report_type: values.report_type,
            report_date: values.report_date ? dayjs(values.report_date).format('YYYY-MM-DD') : undefined,
            content: values.content,
          }
          await projectApi.createReport(projectId, data)
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="report_type" label="报告类型" rules={[{ required: true }]}>
            <Select options={[{ value: 'daily', label: '日报' }, { value: 'weekly', label: '周报' }]} />
          </Form.Item>
          <Form.Item name="report_date" label="报告日期" rules={[{ required: true }]}>
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
          <Form.Item name="content" label="内容" rules={[{ required: true }]}>
            <Input.TextArea rows={4} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function ReportDetail({ projectId, report, onUpdate }) {
  const [attachments, setAttachments] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    projectApi.reportAttachments(projectId, report.id).then((res) => {
      setAttachments(res.data || [])
    })
  }, [projectId, report.id])

  const handleUpload = async (file) => {
    try {
      await projectApi.uploadReportAttachment(projectId, report.id, file)
      message.success('上传成功')
      const res = await projectApi.reportAttachments(projectId, report.id)
      setAttachments(res.data || [])
    } catch (err) {
      message.error(err.response?.data?.detail || '上传失败')
    }
    return false
  }

  const handleDelete = async (attachmentId) => {
    try {
      await projectApi.deleteReportAttachment(projectId, report.id, attachmentId)
      message.success('删除成功')
      const res = await projectApi.reportAttachments(projectId, report.id)
      setAttachments(res.data || [])
    } catch (err) {
      message.error(err.response?.data?.detail || '删除失败')
    }
  }

  return (
    <div style={{ padding: '12px 0' }}>
      <div style={{ marginBottom: 8, color: '#888' }}>
        报告内容：{report.content}
      </div>
      <div style={{ marginBottom: 12 }}>
        <Upload
          beforeUpload={handleUpload}
          showUploadList={false}
          accept="image/*"
          multiple
        >
          <Button icon={<PlusOutlined />} size="small">上传照片（至少5张）</Button>
        </Upload>
        <span style={{ marginLeft: 12, color: attachments.length < 5 ? '#ff4d4f' : '#52c41a' }}>
          已上传 {attachments.length}/5 张
        </span>
      </div>
      {attachments.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {attachments.map((att) => (
            <div key={att.id} style={{ position: 'relative', width: 100, height: 100 }}>
              <img 
                src={`/api/v1/attachments/${att.id}/download`} 
                alt={att.file_name}
                style={{ width: '100%', height: '100%', objectFit: 'cover', borderRadius: 4 }}
                onError={(e) => { e.target.style.display = 'none' }}
              />
              <Button
                type="text"
                danger
                size="small"
                icon={<DeleteOutlined />}
                onClick={() => handleDelete(att.id)}
                style={{ position: 'absolute', top: 2, right: 2, background: 'rgba(255,255,255,0.8)' }}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function CostTab({ projectId, costs, summary, onUpdate }) {
  const [form] = Form.useForm()
  const [open, setOpen] = useState(false)

  const columns = [
    { title: '日期', dataIndex: 'cost_date', width: 120 },
    { title: '类别', dataIndex: 'category', width: 120 },
    { title: '金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
    { title: '说明', dataIndex: 'description', ellipsis: true },
  ]

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增费用
      </Button>
      {summary?.over_budget && (
        <div style={{ color: '#ff4d4f', marginBottom: 12 }}>
          ⚠️ 项目已超支，超支金额 ¥{((parseFloat(summary.total_cost) || 0) - (parseFloat(summary.budget_amount) || 0)).toFixed(2)}
        </div>
      )}
      <Table dataSource={costs} columns={columns} rowKey="id" pagination={false} size="small" />
      <Modal open={open} title="新增费用" onOk={() => {
        form.validateFields().then(async (values) => {
          const data = {
            cost_date: values.cost_date ? dayjs(values.cost_date).format('YYYY-MM-DD') : undefined,
            category: values.category,
            amount: values.amount,
            description: values.description,
          }
          await projectApi.createCost(projectId, data)
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="cost_date" label="费用日期" rules={[{ required: true }]}>
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
          <Form.Item name="category" label="类别" rules={[{ required: true }]}>
            <Select options={[
              { value: '人工费', label: '人工费' },
              { value: '材料费', label: '材料费' },
              { value: '机械费', label: '机械费' },
              { value: '管理费', label: '管理费' },
              { value: '其他', label: '其他' },
            ]} />
          </Form.Item>
          <Form.Item name="amount" label="金额" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="description" label="说明">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function MaterialTab({ projectId, stocks, onUpdate }) {
  const [reqForm] = Form.useForm()
  const [poForm] = Form.useForm()
  const [stockForm] = Form.useForm()
  const [reqOpen, setReqOpen] = useState(false)
  const [poOpen, setPoOpen] = useState(false)
  const [stockOpen, setStockOpen] = useState(false)
  const [suppliers, setSuppliers] = useState([])
  const [materials, setMaterials] = useState([])
  const [categories, setCategories] = useState([])
  const [requests, setRequests] = useState([])
  const [orders, setOrders] = useState([])

  useEffect(() => {
    projectExtApi.suppliers({ page_size: 100 }).then(r => setSuppliers(r?.data?.items || r?.data?.data || []))
    projectExtApi.materials({ page_size: 100 }).then(r => setMaterials(r?.data?.items || r?.data?.data || []))
    projectExtApi.categories().then(r => setCategories(r?.data || r?.data?.data || []))
    projectExtApi.materialRequests({ project_id: projectId }).then(r => setRequests(r?.data?.items || r?.data?.data || []))
    projectExtApi.purchaseOrders({ project_id: projectId }).then(r => setOrders(r?.data?.items || r?.data?.data || []))
  }, [projectId])

  const stockColumns = [
    { title: '日期', dataIndex: 'in_date', width: 110 },
    { title: '材料名称', dataIndex: 'material_name' },
    { title: '入库数量', dataIndex: 'in_quantity', width: 100 },
    { title: '单价', dataIndex: 'unit_price', width: 100, render: (v) => `¥${v}` },
    { title: '金额', dataIndex: 'total_amount', width: 120, render: (v) => `¥${v}` },
    { title: '来源', dataIndex: 'source_type', width: 90, render: (v) => v === 'purchase' ? '采购' : '退回' },
    { title: '批号', dataIndex: 'batch_no', width: 120 },
  ]

  const requestColumns = [
    { title: '单号', dataIndex: 'request_no', width: 180 },
    { title: '金额', dataIndex: 'total_amount', width: 100, render: (v) => `¥${v || 0}` },
    { title: '状态', dataIndex: 'status', width: 120,
      render: (v) => {
        const m = { 
          draft: { text: '草稿', color: 'default' }, 
          pending_approval: { text: '待审批', color: 'processing' },
          approved: { text: '已审批', color: 'success' },
          approved_pending_payment: { text: '待财务付款', color: 'warning' },
          purchased: { text: '已采购', color: 'success' },
          rejected: { text: '已拒绝', color: 'error' },
        }
        const s = m[v] || { text: v, color: 'default' }
        return <Tag color={s.color}>{s.text}</Tag>
      }
    },
    { title: '申请时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '' },
    {
      title: '操作',
      width: 80,
      render: (_, record) => record.status === 'draft' && (
        <Button type="link" size="small" onClick={async () => {
          try {
            await projectExtApi.submitMaterialRequest(record.id)
            message.success('提交成功')
            onUpdate()
          } catch (err) {
            message.error(err.response?.data?.detail || '提交失败')
          }
        }}>
          提交
        </Button>
      ),
    },
  ]

  const orderColumns = [
    { title: '单号', dataIndex: 'order_no', width: 180 },
    { title: '供应商', dataIndex: 'supplier_id', width: 140, render: (v) => suppliers.find(s => s.id === v)?.name || v },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => {
      const m = { draft: '草稿', confirmed: '已确认', received: '已入库' }
      return <Tag color={v === 'confirmed' ? 'processing' : v === 'received' ? 'success' : 'default'}>{m[v] || v}</Tag>
    }},
    { title: '金额', dataIndex: 'total_amount', width: 120, render: (v) => `¥${v}` },
    { title: '订单日期', dataIndex: 'order_date', width: 110 },
  ]

  return (
    <>
      <Space style={{ marginBottom: 12 }}>
        <Button size="small" onClick={() => setReqOpen(true)}>新建采购申请</Button>
        <Button size="small" onClick={() => setPoOpen(true)}>新建采购单</Button>
        <Button size="small" onClick={() => setStockOpen(true)}>入库登记</Button>
      </Space>

      <Divider orientation="left">入库记录</Divider>
      <Table dataSource={stocks} columns={stockColumns} rowKey="id" pagination={false} size="small" />

      <Divider orientation="left">采购申请单</Divider>
      <Table dataSource={requests} columns={requestColumns} rowKey="id" pagination={false} size="small" />

      <Divider orientation="left">采购单</Divider>
      <Table dataSource={orders} columns={orderColumns} rowKey="id" pagination={false} size="small" />

      {/* 新建采购申请 */}
      <Modal open={reqOpen} title="新建采购申请" width={500}
        onOk={() => {
          reqForm.validateFields().then(async (values) => {
            const qty = parseFloat(values.quantity) || 0
            const price = parseFloat(values.unit_price) || 0
            const estimated = qty * price
            await projectExtApi.createMaterialRequest({
              project_id: projectId,
              reason: values.reason,
              expected_date: values.expected_date?.format('YYYY-MM-DD'),
              items: values.material_name ? [{
                material_name: values.material_name,
                quantity: qty,
                unit_price: price,
                estimated_amount: estimated,
              }] : [],
            })
            message.success('采购申请创建成功')
            setReqOpen(false)
            reqForm.resetFields()
            onUpdate()
          })
        }}
        onCancel={() => setReqOpen(false)}
      >
        <Form form={reqForm} layout="vertical">
          <Form.Item name="reason" label="申请原因" rules={[{ required: true }]}>
            <Input.TextArea rows={2} placeholder="请输入采购原因" />
          </Form.Item>
          <Form.Item name="material_name" label="材料名称" rules={[{ required: true }]}>
            <Input placeholder="请输入材料名称" />
          </Form.Item>
          <Form.Item name="quantity" label="数量" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} placeholder="数量" />
          </Form.Item>
          <Form.Item name="unit_price" label="单价（元）" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} placeholder="单价" />
          </Form.Item>
          <Form.Item name="expected_date" label="期望日期">
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
          <div style={{ color: '#888', fontSize: 12 }}>
            提示：金额 &lt;500元直接提交财务；500-3000元需主管审批；&gt;3000元不予提交
          </div>
        </Form>
      </Modal>

      {/* 新建采购单 */}
      <Modal open={poOpen} title="新建采购单" width={500}
        onOk={() => {
          poForm.validateFields().then(async (values) => {
            await projectExtApi.createPurchaseOrder({
              project_id: projectId,
              supplier_id: values.supplier_id,
              order_date: values.order_date?.format('YYYY-MM-DD'),
              expected_date: values.expected_date?.format('YYYY-MM-DD'),
              items: [{
                material_id: values.material_id,
                material_name: materials.find(m => m.id === values.material_id)?.name || '',
                quantity: values.quantity,
                unit_price: values.unit_price,
                amount: (parseFloat(values.quantity) || 0) * (parseFloat(values.unit_price) || 0),
              }],
            })
            message.success('采购单创建成功')
            setPoOpen(false)
            poForm.resetFields()
            onUpdate()
          })
        }}
        onCancel={() => setPoOpen(false)}
      >
        <Form form={poForm} layout="vertical">
          <Form.Item name="supplier_id" label="供应商" rules={[{ required: true }]}>
            <Select placeholder="请选择供应商" options={suppliers.map(s => ({ value: s.id, label: s.name }))} />
          </Form.Item>
          <Form.Item name="material_id" label="材料" rules={[{ required: true }]}>
            <Select placeholder="请选择材料" options={materials.map(m => ({ value: m.id, label: `${m.name}（${m.spec || m.unit || '-'})` }))} />
          </Form.Item>
          <Form.Item name="quantity" label="数量" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} placeholder="采购数量" />
          </Form.Item>
          <Form.Item name="unit_price" label="单价" rules={[{ required: true }]}>
            <InputNumber min={0} style={{ width: '100%' }} placeholder="单价（元）" />
          </Form.Item>
          <Form.Item name="order_date" label="订单日期" rules={[{ required: true }]}>
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
          <Form.Item name="expected_date" label="期望交货日期">
            <DatePicker style={{ width: '100%' }} showTime={false} />
          </Form.Item>
        </Form>
      </Modal>

      {/* 入库登记 */}
      <Modal open={stockOpen} title="入库登记" onOk={() => {
        stockForm.validateFields().then(async (values) => {
          await projectExtApi.createStock({
            ...values,
            project_id: projectId,
            in_date: values.in_date.format('YYYY-MM-DD'),
            source_type: 'purchase',
            total_amount: (parseFloat(values.in_quantity) || 0) * (parseFloat(values.unit_price) || 0),
          })
          message.success('入库成功')
          setStockOpen(false)
          stockForm.resetFields()
          onUpdate()
        })
      }} onCancel={() => setStockOpen(false)}>
        <Form form={stockForm} layout="vertical">
          <Form.Item name="material_name" label="材料名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="in_quantity" label="入库数量" rules={[{ required: true }]}><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="unit_price" label="单价" rules={[{ required: true }]}><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="in_date" label="入库日期" rules={[{ required: true }]}><DatePicker style={{ width: '100%' }} showTime={false} /></Form.Item>
          <Form.Item name="batch_no" label="批号"><Input /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function FinanceTab({ projectId, costs, summary, receivables, payables, onUpdate }) {
  const [recForm] = Form.useForm()
  const [payForm] = Form.useForm()
  const [recOpen, setRecOpen] = useState(false)
  const [payOpen, setPayOpen] = useState(false)

  const totalCost = parseFloat(summary?.total_cost) || 0
  const budget = parseFloat(summary?.budget_amount) || 0
  const pendingPayment = parseFloat(summary?.pending_payment) || 0
  const deviationRate = budget > 0 ? (((totalCost + pendingPayment) - budget) / budget * 100).toFixed(1) : '0.0'
  const isOverBudget = totalCost + pendingPayment > budget

  const totalReceivable = receivables.reduce((s, r) => s + parseFloat(r.amount || 0), 0)
  const receivedReceivable = receivables.reduce((s, r) => s + parseFloat(r.received_amount || 0), 0)
  const totalPayable = payables.reduce((s, p) => s + parseFloat(p.amount || 0), 0)
  const paidPayable = payables.reduce((s, p) => s + parseFloat(p.paid_amount || 0), 0)

  // 成本分类统计
  const costByCategory = {}
  const CATEGORY_MAP = { labor: '人工费', material: '材料费', machinery: '机械费', management: '管理费', other: '其他' }
  costs.forEach(c => {
    const cat = CATEGORY_MAP[c.category] || c.category || '其他'
    costByCategory[cat] = (costByCategory[cat] || 0) + parseFloat(c.amount || 0)
  })

  const receivableColumns = [
    { title: '客户', dataIndex: 'customer_name' },
    { title: '发票号', dataIndex: 'invoice_no', width: 150 },
    { title: '应收金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
    { title: '已收金额', dataIndex: 'received_amount', width: 120, render: (v) => `¥${v}` },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => {
      const m = { unpaid: '未收款', partial: '部分收款', received: '已收齐', written_off: '已核销' }
      return <Tag color={v === 'received' ? 'success' : v === 'partial' ? 'warning' : 'default'}>{m[v] || v}</Tag>
    }},
  ]

  const payableColumns = [
    { title: '供应商', dataIndex: 'supplier_name' },
    { title: '发票号', dataIndex: 'invoice_no', width: 150 },
    { title: '应付金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
    { title: '已付金额', dataIndex: 'paid_amount', width: 120, render: (v) => `¥${v}` },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => {
      const m = { unpaid: '未付款', partial: '部分付款', paid: '已付清' }
      return <Tag color={v === 'paid' ? 'success' : v === 'partial' ? 'warning' : 'default'}>{m[v] || v}</Tag>
    }},
  ]

  return (
    <>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={4}><Card size="small">
          <Statistic title="预算总额" value={budget} prefix="¥" />
        </Card></Col>
        <Col span={4}><Card size="small">
          <Statistic title="实际支出" value={totalCost} prefix="¥" valueStyle={{ color: isOverBudget ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={4}><Card size="small">
          <Statistic title="待支付" value={pendingPayment} prefix="¥" />
        </Card></Col>
        <Col span={4}><Card size="small">
          <Statistic
            title="预算偏差"
            value={deviationRate}
            suffix="%"
            valueStyle={{ color: isOverBudget ? '#ff4d4f' : '#52c41a' }}
          />
        </Card></Col>
        <Col span={4}><Card size="small">
          <Statistic title="应收账款" value={totalReceivable} prefix="¥" />
        </Card></Col>
        <Col span={4}><Card size="small">
          <Statistic title="应付账款" value={totalPayable} prefix="¥" />
        </Card></Col>
      </Row>

      {/* 成本分类统计 */}
      <Divider orientation="left">成本分类</Divider>
      <Row gutter={12} style={{ marginBottom: 24 }}>
        {Object.entries(costByCategory).map(([cat, amount]) => (
          <Col key={cat} span={4}>
            <Card size="small" title={cat}>
              <Statistic value={amount} prefix="¥" valueStyle={{ fontSize: 16 }} />
            </Card>
          </Col>
        ))}
        {Object.keys(costByCategory).length === 0 && (
          <div style={{ color: '#999', padding: '8px 0' }}>暂无费用数据</div>
        )}
      </Row>

      <Divider orientation="left">应收账款</Divider>
      <Space style={{ marginBottom: 12 }}>
        <Button size="small" type="primary" onClick={() => setRecOpen(true)}>新增应收</Button>
      </Space>
      <Table dataSource={receivables} columns={receivableColumns} rowKey="id" pagination={false} size="small" />

      <Divider orientation="left">应付账款</Divider>
      <Space style={{ marginBottom: 12 }}>
        <Button size="small" type="primary" onClick={() => setPayOpen(true)}>新增应付</Button>
      </Space>
      <Table dataSource={payables} columns={payableColumns} rowKey="id" pagination={false} size="small" />

      <Modal open={recOpen} title="新增应收账款" onOk={() => {
        recForm.validateFields().then(async (values) => {
          await projectExtApi.createReceivable({ ...values, project_id: projectId })
          message.success('创建成功')
          setRecOpen(false)
          recForm.resetFields()
          onUpdate()
        })
      }} onCancel={() => setRecOpen(false)}>
        <Form form={recForm} layout="vertical">
          <Form.Item name="customer_name" label="客户名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="invoice_no" label="发票号"><Input /></Form.Item>
          <Form.Item name="amount" label="应收金额" rules={[{ required: true }]}><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="invoice_date" label="发票日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="due_date" label="到期日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="remark" label="备注"><Input.TextArea rows={2} /></Form.Item>
        </Form>
      </Modal>

      <Modal open={payOpen} title="新增应付账款" onOk={() => {
        payForm.validateFields().then(async (values) => {
          await projectExtApi.createPayable({ ...values, project_id: projectId })
          message.success('创建成功')
          setPayOpen(false)
          payForm.resetFields()
          onUpdate()
        })
      }} onCancel={() => setPayOpen(false)}>
        <Form form={payForm} layout="vertical">
          <Form.Item name="supplier_name" label="供应商名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="invoice_no" label="发票号"><Input /></Form.Item>
          <Form.Item name="amount" label="应付金额" rules={[{ required: true }]}><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="invoice_date" label="发票日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="due_date" label="到期日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="remark" label="备注"><Input.TextArea rows={2} /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}
