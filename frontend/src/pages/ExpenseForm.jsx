import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Card, Form, Input, Select, Button, Table, Space, Typography, DatePicker, InputNumber, message, Divider } from 'antd'
import { PlusOutlined, DeleteOutlined, SendOutlined } from '@ant-design/icons'
import { expenseApi } from '../api/expense'
import { projectApi } from '../api/project'
import dayjs from 'dayjs'

const { Title } = Typography
const { TextArea } = Input

const EXPENSE_TYPES = [
  { value: 'travel', label: '差旅费' },
  { value: 'meal', label: '餐饮费' },
  { value: 'office', label: '办公费' },
  { value: 'communication', label: '通讯费' },
  { value: 'entertainment', label: '招待费' },
  { value: 'transport', label: '交通费' },
  { value: 'other', label: '其他' },
]

export default function ExpenseForm() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEdit = id && id !== 'new'
  const [form] = Form.useForm()
  const [items, setItems] = useState([])
  const [saving, setSaving] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [claim, setClaim] = useState(null)
  const [projects, setProjects] = useState([])

  useEffect(() => {
    projectApi.list({ page: 1, page_size: 100 }).then((res) => {
      setProjects(res.data?.items || [])
    })
    if (isEdit) {
      expenseApi.get(id).then((res) => {
        const d = res.data?.data
        setClaim(d)
        form.setFieldsValue({
          expense_type: d.expense_type,
          related_project_id: d.related_project_id,
          reason: d.reason,
        })
        setItems(d.items || [])
      })
    }
  }, [id])

  const totalAmount = items.reduce((sum, i) => sum + (parseFloat(i.amount) || 0), 0)

  const addItem = () => {
    setItems([...items, { id: Date.now(), expense_date: dayjs().format('YYYY-MM-DD'), amount: 0, description: '' }])
  }

  const removeItem = (idx) => {
    setItems(items.filter((_, i) => i !== idx))
  }

  const updateItem = (idx, field, value) => {
    const updated = [...items]
    updated[idx] = { ...updated[idx], [field]: value }
    setItems(updated)
  }

  const handleSave = async () => {
    try {
      await form.validateFields()
    } catch {
      return
    }
    const values = form.getFieldsValue()
    setSaving(true)
    try {
      if (isEdit) {
        await expenseApi.update(id, { ...values, items })
      } else {
        const res = await expenseApi.create({ ...values, items })
        message.success('保存成功')
        navigate(`/expense-claims/${res.data?.data?.id || res.data?.id}`)
        return
      }
      message.success('保存成功')
      navigate('/expense-claims')
    } catch (err) {
      message.error(err.response?.data?.detail || '保存失败')
    } finally {
      setSaving(false)
    }
  }

  const handleSubmit = async () => {
    try {
      await form.validateFields()
    } catch {
      return
    }
    const values = form.getFieldsValue()
    setSubmitting(true)
    try {
      let claimId = id
      if (isEdit) {
        await expenseApi.update(id, { ...values, items })
      } else {
        const res = await expenseApi.create({ ...values, items })
        claimId = res.data?.data?.id || res.data?.id
      }
      await expenseApi.submit(claimId)
      message.success('提交成功，已进入审批流程')
      navigate('/expense-claims')
    } catch (err) {
      message.error(err.response?.data?.detail || '提交失败')
    } finally {
      setSubmitting(false)
    }
  }

  const itemColumns = [
    { title: '日期', width: 160, render: (_, __, idx) => (
      <DatePicker
        value={items[idx]?.expense_date ? dayjs(items[idx].expense_date) : null}
        onChange={(d, ds) => updateItem(idx, 'expense_date', ds)}
        format="YYYY-MM-DD"
      />
    )},
    { title: '金额', width: 140, render: (_, __, idx) => (
      <InputNumber
        value={items[idx]?.amount}
        onChange={(v) => updateItem(idx, 'amount', v)}
        min={0}
        style={{ width: '100%' }}
        formatter={(v) => `¥ ${v}`}
      />
    )},
    { title: '说明', render: (_, __, idx) => (
      <Input
        value={items[idx]?.description}
        onChange={(e) => updateItem(idx, 'description', e.target.value)}
        placeholder="费用说明"
      />
    )},
    { title: '', width: 50, render: (_, __, idx) => (
      <Button type="text" danger icon={<DeleteOutlined />} onClick={() => removeItem(idx)} />
    )},
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>{isEdit ? '编辑报销单' : '新建报销单'}</Title>
        <Space>
          <Button onClick={() => navigate('/expense-claims')}>取消</Button>
          <Button onClick={handleSave} loading={saving}>保存草稿</Button>
          <Button type="primary" icon={<SendOutlined />} onClick={handleSubmit} loading={submitting}>
            提交审批
          </Button>
        </Space>
      </div>

      <Form form={form} layout="vertical">
        <Card title="报销信息" style={{ marginBottom: 16 }}>
          <Form.Item name="expense_type" label="费用类型" rules={[{ required: true }]}>
            <Select options={EXPENSE_TYPES} placeholder="请选择费用类型" />
          </Form.Item>
          <Form.Item name="related_project_id" label="关联项目">
            <Select allowClear placeholder="请选择项目（可选）" options={projects.map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` }))} />
          </Form.Item>
          <Form.Item name="reason" label="事由">
            <TextArea rows={2} placeholder="简要说明报销原因" />
          </Form.Item>
        </Card>

        <Card title="报销明细">
          <div style={{ marginBottom: 12, color: '#1890ff', fontWeight: 600 }}>
            合计金额：¥{totalAmount.toFixed(2)}
          </div>
          <Table
            dataSource={items}
            columns={itemColumns}
            rowKey="id"
            pagination={false}
            size="small"
            footer={() => (
              <Button icon={<PlusOutlined />} onClick={addItem}>添加明细</Button>
            )}
          />
        </Card>
      </Form>
    </div>
  )
}
