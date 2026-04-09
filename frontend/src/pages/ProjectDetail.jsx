import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Tabs, Card, Descriptions, Tag, Button, Table, Progress, Space, Typography, Modal, message, Form, Input, DatePicker, InputNumber, Select, Divider, Statistic, Row, Col } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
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
      setProject(proj?.data?.data || proj?.data || {})
      setMilestones(ms?.data?.data || [])
      setReports(rp?.data?.data || [])
      setCosts(ct?.data?.data || [])
      setSummary(sm?.data?.data || {})
      setMembers(mb?.data?.data || [])
      setPhases(ph?.data?.data || [])
      setStocks(st?.data?.data || [])
      setReceivables(rc?.data?.data || [])
      setPayables(py?.data?.data || [])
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
  const [open, setOpen] = useState(false)

  const columns = [
    { title: '序号', dataIndex: 'sort_no', width: 60 },
    { title: '阶段名称', dataIndex: 'name' },
    { title: '计划开始', dataIndex: 'plan_start_date', width: 120 },
    { title: '计划结束', dataIndex: 'plan_end_date', width: 120 },
    { title: '实际开始', dataIndex: 'actual_start_date', width: 120 },
    { title: '实际结束', dataIndex: 'actual_end_date', width: 120 },
    { title: '进度', dataIndex: 'progress_percent', width: 200,
      render: (v) => <Progress percent={parseFloat(v) || 0} size="small" />
    },
    { title: '状态', dataIndex: 'status', width: 90,
      render: (v) => {
        const m = { pending: '待开始', in_progress: '进行中', completed: '已完成' }
        return <Tag color={v === 'completed' ? 'success' : v === 'in_progress' ? 'processing' : 'default'}>{m[v] || v}</Tag>
      }
    },
  ]

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增阶段
      </Button>
      <Table dataSource={phases} columns={columns} rowKey="id" pagination={false} size="small" />
      <Modal open={open} title="新增阶段" onOk={() => {
        form.validateFields().then(async (values) => {
          await projectExtApi.createPhase(projectId, { ...values, progress_percent: values.progress_percent || 0 })
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="阶段名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="sort_no" label="排序号"><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="plan_start_date" label="计划开始日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="plan_end_date" label="计划结束日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="progress_percent" label="完成进度(%)"><InputNumber min={0} max={100} style={{ width: '100%' }} /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function MilestoneTab({ projectId, milestones, onUpdate }) {
  const [form] = Form.useForm()
  const [open, setOpen] = useState(false)

  const columns = [
    { title: '序号', dataIndex: 'sort_no', width: 60 },
    { title: '里程碑名称', dataIndex: 'name' },
    { title: '计划完成', dataIndex: 'plan_finish_date', width: 120 },
    { title: '实际完成', dataIndex: 'actual_finish_date', width: 120 },
    { title: '进度', dataIndex: 'progress_percent', width: 200,
      render: (v) => <Progress percent={parseFloat(v) || 0} size="small" />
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
          await projectApi.createMilestone(projectId, { ...values, progress_percent: values.progress_percent || 0 })
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="里程碑名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="plan_finish_date" label="计划完成日期"><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item name="progress_percent" label="完成进度(%)"><InputNumber min={0} max={100} /></Form.Item>
        </Form>
      </Modal>
    </>
  )
}

function ReportTab({ projectId, reports, onUpdate }) {
  const [form] = Form.useForm()
  const [open, setOpen] = useState(false)

  const columns = [
    { title: '日期', dataIndex: 'report_date', width: 120 },
    { title: '类型', dataIndex: 'report_type', width: 80, render: (v) => v === 'daily' ? '日报' : '周报' },
    { title: '内容', dataIndex: 'content', ellipsis: true },
  ]

  return (
    <>
      <Button icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom: 16 }}>
        新增报告
      </Button>
      <Table dataSource={reports} columns={columns} rowKey="id" pagination={false} size="small" />
      <Modal open={open} title="新增报告" onOk={() => {
        form.validateFields().then(async (values) => {
          await projectApi.createReport(projectId, { ...values, report_date: values.report_date.format('YYYY-MM-DD') })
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
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="content" label="内容" rules={[{ required: true }]}>
            <Input.TextArea rows={4} />
          </Form.Item>
        </Form>
      </Modal>
    </>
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
          await projectApi.createCost(projectId, {
            ...values,
            cost_date: values.cost_date.format('YYYY-MM-DD'),
            creator_user_id: '',
          })
          message.success('创建成功')
          setOpen(false)
          form.resetFields()
          onUpdate()
        })
      }} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="cost_date" label="费用日期" rules={[{ required: true }]}>
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="category" label="类别" rules={[{ required: true }]}>
            <Input />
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
  const [requests, setRequests] = useState([])
  const [orders, setOrders] = useState([])

  useEffect(() => {
    projectExtApi.suppliers({ page_size: 100 }).then(r => setSuppliers(r?.data?.data || []))
    projectExtApi.materials({ page_size: 100 }).then(r => setMaterials(r?.data?.data || []))
    projectExtApi.materialRequests({ project_id: projectId }).then(r => setRequests(r?.data?.data || []))
    projectExtApi.purchaseOrders({ project_id: projectId }).then(r => setOrders(r?.data?.data || []))
  }, [projectId])

  const stockColumns = [
    { title: '日期', dataIndex: 'in_date', width: 110 },
    { title: '材料名称', dataIndex: 'material_name' },
    { title: '入库数量', dataIndex: 'in_quantity', width: 100 },
    { title: '单价', dataIndex: 'unit_price', width: 100, render: (v) => `¥${v}` },
    { title: '金额', dataIndex: 'total_amount', width: 120, render: (v) => `¥${v}` },
    { title: '来源', dataIndex: 'source_type', width: 90, render: (v) => v === 'purchase' ? '采购' : '退回' },
  ]

  const requestColumns = [
    { title: '单号', dataIndex: 'request_no', width: 160 },
    { title: '状态', dataIndex: 'status', width: 90,
      render: (v) => <Tag>{v}</Tag>
    },
    { title: '申请时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '' },
  ]

  const orderColumns = [
    { title: '单号', dataIndex: 'order_no', width: 160 },
    { title: '状态', dataIndex: 'status', width: 90, render: (v) => <Tag>{v}</Tag> },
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

      {/* 入库登记弹窗 */}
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
          <Form.Item name="in_date" label="入库日期" rules={[{ required: true }]}><DatePicker style={{ width: '100%' }} /></Form.Item>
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
  const totalReceivable = receivables.reduce((s, r) => s + parseFloat(r.amount || 0), 0)
  const receivedReceivable = receivables.reduce((s, r) => s + parseFloat(r.received_amount || 0), 0)
  const totalPayable = payables.reduce((s, p) => s + parseFloat(p.amount || 0), 0)
  const paidPayable = payables.reduce((s, p) => s + parseFloat(p.paid_amount || 0), 0)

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
        <Col span={6}><Card>
          <Statistic title="项目预算" value={budget} prefix="¥" />
        </Card></Col>
        <Col span={6}><Card>
          <Statistic title="实际支出" value={totalCost} prefix="¥" valueStyle={{ color: totalCost > budget ? '#ff4d4f' : undefined }} />
        </Card></Col>
        <Col span={6}><Card>
          <Statistic title="应收账款" value={totalReceivable} prefix="¥" suffix={`/ 已收 ¥${receivedReceivable}`} />
        </Card></Col>
        <Col span={6}><Card>
          <Statistic title="应付账款" value={totalPayable} prefix="¥" suffix={`/ 已付 ¥${paidPayable}`} />
        </Card></Col>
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
