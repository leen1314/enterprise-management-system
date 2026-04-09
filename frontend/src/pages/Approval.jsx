import { useEffect, useState } from 'react'
import { Table, Button, Space, Tag, Typography, Card, Modal, Input, message, Form, Descriptions, Spin } from 'antd'
import { CheckOutlined, CloseOutlined, UndoOutlined, EyeOutlined } from '@ant-design/icons'
import { approvalApi } from '../api/approval'
import { useNavigate } from 'react-router-dom'
import dayjs from 'dayjs'

const { Title } = Typography
const { TextArea } = Input

export default function Approval() {
  const [data, setData] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [loading, setLoading] = useState(false)
  const [actionModal, setActionModal] = useState(null)  // { taskId, action }
  const [form] = Form.useForm()
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()

  const fetchData = async () => {
    setLoading(true)
    try {
      const res = await approvalApi.todoTasks({ page, page_size: pageSize })
      setData(res.data?.data?.items || [])
      setTotal(res.data?.data?.total || 0)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [page, pageSize])

  const handleAction = async (taskId, action) => {
    setActionModal({ taskId, action })
    form.setFieldsValue({ comment: '' })
  }

  const confirmAction = async () => {
    const { taskId, action } = actionModal
    const comment = form.getFieldValue('comment')
    setSubmitting(true)
    try {
      const apiFn = action === 'approve' ? approvalApi.approve :
                    action === 'reject' ? approvalApi.reject : approvalApi.return
      await apiFn(taskId, comment)
      message.success(action === 'approve' ? '审批通过' : action === 'reject' ? '已拒绝' : '已退回')
      setActionModal(null)
      fetchData()
    } catch (err) {
      message.error(err.response?.data?.detail || '操作失败')
    } finally {
      setSubmitting(false)
    }
  }

  const columns = [
    { title: '任务ID', dataIndex: 'id', width: 280, ellipsis: true },
    { title: '报销单ID', dataIndex: 'claim_id', width: 280, ellipsis: true },
    { title: '节点号', dataIndex: 'node_no', width: 80 },
    {
      title: '状态',
      dataIndex: 'status',
      width: 90,
      render: (s) => <Tag color={s === 'pending' ? 'processing' : 'default'}>{s}</Tag>,
    },
    { title: '时间', dataIndex: 'created_at', width: 170, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '' },
    {
      title: '操作',
      width: 200,
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => navigate(`/expense-claims/${record.claim_id}`)}
          >
            查看
          </Button>
          {record.status === 'pending' && (
            <>
              <Button type="link" icon={<CheckOutlined />} onClick={() => handleAction(record.id, 'approve')} />
              <Button type="link" danger icon={<CloseOutlined />} onClick={() => handleAction(record.id, 'reject')} />
              <Button type="link" icon={<UndoOutlined />} onClick={() => handleAction(record.id, 'return')} />
            </>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Title level={4} style={{ marginBottom: 16 }}>待我审批</Title>

      <Table
        dataSource={data}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          showTotal: (t) => `共 ${t} 条`,
          onChange: (p, ps) => { setPage(p); setPageSize(ps) },
        }}
      />

      <Modal
        open={!!actionModal}
        title={actionModal?.action === 'approve' ? '审批通过' : actionModal?.action === 'reject' ? '审批拒绝' : '审批退回'}
        onOk={confirmAction}
        onCancel={() => setActionModal(null)}
        confirmLoading={submitting}
      >
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="comment" label="审批意见">
            <TextArea rows={3} placeholder="可选" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
