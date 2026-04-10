import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Card, Descriptions, Tag, Button, Table, Space, Typography, message, Spin, Divider, Upload, Modal } from 'antd'
import { SendOutlined, PaperClipOutlined, DeleteOutlined, DownloadOutlined } from '@ant-design/icons'
import { expenseApi } from '../api/expense'
import { approvalApi } from '../api/approval'
import dayjs from 'dayjs'

const { Title } = Typography

const STATUS_MAP = {
  draft: { color: 'default', text: '草稿' },
  in_approval: { color: 'processing', text: '审批中' },
  approved_pending_payment: { color: 'warning', text: '待打款' },
  paid: { color: 'success', text: '已打款' },
  rejected: { color: 'error', text: '已拒绝' },
  returned: { color: 'warning', text: '已退回' },
  cancelled: { color: 'default', text: '已作废' },
}

const EXPENSE_TYPES = {
  travel: '差旅费', meal: '餐饮费', office: '办公费',
  communication: '通讯费', entertainment: '招待费', transport: '交通费', other: '其他',
}

export default function ExpenseDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [claim, setClaim] = useState(null)
  const [history, setHistory] = useState([])
  const [attachments, setAttachments] = useState([])
  const [loading, setLoading] = useState(true)

  const currentUserId = () => {
    // 从 JWT payload 简单解析（不做验签，前端只用于判断是否本人）
    const token = localStorage.getItem('access_token')
    if (!token) return null
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      return payload.sub
    } catch { return null }
  }

  const fetchAttachments = async () => {
    try {
      const res = await expenseApi.attachments(id)
      setAttachments(res.data || [])
    } catch { setAttachments([]) }
  }

  useEffect(() => {
    Promise.all([
      expenseApi.get(id),
      approvalApi.history(id),
    ]).then(([c, h]) => {
      setClaim(c.data?.data || c.data || {})
      setHistory(h.data?.data || [])
    }).finally(() => setLoading(false))
    fetchAttachments()
  }, [id])

  const handleUpload = async (file) => {
    try {
      await expenseApi.uploadAttachment(id, file)
      message.success('附件上传成功')
      fetchAttachments()
    } catch (e) {
      message.error(e.response?.data?.detail || '上传失败')
    }
    return false  // 阻止默认上传行为
  }

  const handleDeleteAttachment = async (attachmentId) => {
    try {
      await expenseApi.deleteAttachment(id, attachmentId)
      message.success('附件已删除')
      fetchAttachments()
    } catch (e) {
      message.error(e.response?.data?.detail || '删除失败')
    }
  }

  const isApplicant = claim?.applicant_user_id === currentUserId()
  const canUpload = (claim?.status === 'draft' || claim?.status === 'returned') && isApplicant

  if (loading) return <Spin style={{ marginTop: 100, display: 'block', textAlign: 'center' }} />

  const st = STATUS_MAP[claim?.status] || { color: 'default', text: claim?.status }

  return (
    <div>
      <Button onClick={() => navigate('/expense-claims')} style={{ marginBottom: 16 }}>返回列表</Button>

      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Space>
          <Title level={4} style={{ margin: 0 }}>{claim?.claim_no}</Title>
          <Tag color={st.color} style={{ fontSize: 14 }}>{st.text}</Tag>
        </Space>
        <Space>
          {(claim?.status === 'draft' || claim?.status === 'returned') && (
            <Button type="primary" icon={<SendOutlined />} onClick={() => {
              expenseApi.submit(id).then(() => {
                message.success('提交成功')
                navigate('/expense-claims')
              }).catch((e) => message.error(e.response?.data?.detail || '提交失败'))
            }}>提交审批</Button>
          )}
        </Space>
      </div>

      <Card title="报销信息" style={{ marginBottom: 16 }}>
        <Descriptions column={2} bordered>
          <Descriptions.Item label="单号">{claim?.claim_no}</Descriptions.Item>
          <Descriptions.Item label="费用类型">{EXPENSE_TYPES[claim?.expense_type] || claim?.expense_type}</Descriptions.Item>
          <Descriptions.Item label="关联项目">{claim?.related_project_id || '-'}</Descriptions.Item>
          <Descriptions.Item label="总金额">
            <span style={{ color: '#ff4d4f', fontWeight: 600, fontSize: 16 }}>¥{claim?.total_amount}</span>
          </Descriptions.Item>
          <Descriptions.Item label="事由" span={2}>{claim?.reason || '-'}</Descriptions.Item>
          <Descriptions.Item label="支付方式">{claim?.payment_method || '-'}</Descriptions.Item>
          <Descriptions.Item label="支付流水号">{claim?.payment_reference_no || '-'}</Descriptions.Item>
          <Descriptions.Item label="申请时间">{claim?.created_at ? dayjs(claim.created_at).format('YYYY-MM-DD HH:mm') : '-'}</Descriptions.Item>
        </Descriptions>
      </Card>

      <Card title="报销明细" style={{ marginBottom: 16 }}>
        <Table
          dataSource={claim?.items || []}
          rowKey="id"
          pagination={false}
          size="small"
          columns={[
            { title: '日期', dataIndex: 'expense_date', width: 120 },
            { title: '金额', dataIndex: 'amount', width: 120, render: (v) => `¥${v}` },
            { title: '说明', dataIndex: 'description' },
          ]}
        />
      </Card>

      <Card title="附件" style={{ marginBottom: 16 }} extra={
        canUpload && (
          <Upload beforeUpload={handleUpload} showUploadList={false} accept=".jpg,.jpeg,.png,.pdf,.xlsx,.xls,.docx,.doc">
            <Button size="small" icon={<PaperClipOutlined />}>上传附件</Button>
          </Upload>
        )
      }>
        {attachments.length === 0 ? (
          <div style={{ color: '#999', textAlign: 'center', padding: 16 }}>暂无附件</div>
        ) : (
          <Table
            dataSource={attachments}
            rowKey="id"
            pagination={false}
            size="small"
            columns={[
              { title: '文件名', dataIndex: 'file_name', ellipsis: true },
              { title: '大小', dataIndex: 'file_size', width: 100, render: (v) => v ? `${(v / 1024).toFixed(1)} KB` : '-' },
              { title: '上传时间', dataIndex: 'created_at', width: 160, render: (v) => v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '-' },
              {
                title: '操作',
                width: 80,
                render: (_, record) => canUpload && (
                  <Button type="text" danger size="small" icon={<DeleteOutlined />} onClick={() => handleDeleteAttachment(record.id)} />
                ),
              },
            ]}
          />
        )}
      </Card>

      {history.length > 0 && (
        <Card title="审批轨迹">
          <Timeline items={history} />
        </Card>
      )}
    </div>
  )
}

function Timeline({ items }) {
  return (
    <div style={{ paddingLeft: 16 }}>
      {items.map((item, idx) => (
        <div key={item.task_id} style={{ position: 'relative', paddingLeft: 24, paddingBottom: idx === items.length - 1 ? 0 : 16 }}>
          <div style={{
            position: 'absolute', left: 0, top: 0, width: 12, height: 12,
            borderRadius: '50%', background: item.action === 'approved' ? '#52c41a' : item.action === 'rejected' ? '#ff4d4f' : '#1890ff',
          }} />
          {idx < items.length - 1 && (
            <div style={{ position: 'absolute', left: 5, top: 14, bottom: 0, width: 2, background: '#f0f0f0' }} />
          )}
          <div>
            <span style={{ fontWeight: 600 }}>
              {item.action === 'approved' ? '✅ 审批通过' : item.action === 'rejected' ? '❌ 拒绝' : item.action === 'returned' ? '↩️ 退回' : '⏳ 待审批'}
            </span>
            <div style={{ color: '#888', fontSize: 12, marginTop: 2 }}>
              审批人：{item.approver_name || item.approver_user_id} {item.handled_at ? dayjs(item.handled_at).format('YYYY-MM-DD HH:mm') : ''}
            </div>
            {item.comment && <div style={{ marginTop: 4 }}>意见：{item.comment}</div>}
          </div>
        </div>
      ))}
    </div>
  )
}
