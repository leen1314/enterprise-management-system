import { useEffect, useState } from 'react'
import { Row, Col, Card, Statistic, List, Tag, Typography, Alert, Spin } from 'antd'
import {
  ProjectOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  WarningOutlined,
  MoneyCollectOutlined,
  AlertFilled,
} from '@ant-design/icons'
import { reportApi } from '../api/report'

const { Title, Text } = Typography

const STATUS_MAP = {
  not_started: { color: 'default', text: '未启动' },
  in_progress: { color: 'processing', text: '进行中' },
  completed: { color: 'success', text: '已完成' },
  accepted: { color: 'success', text: '已验收' },
}

export default function Dashboard() {
  const [overview, setOverview] = useState(null)
  const [warnings, setWarnings] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      reportApi.dashboardOverview(),
      reportApi.dashboardWarnings(),
    ]).then(([ov, wr]) => {
      setOverview(ov.data)
      setWarnings(wr.data)
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return <Spin style={{ marginTop: 100, display: 'block', textAlign: 'center' }} />

  return (
    <div>
      <Title level={4}>总览看板</Title>

      {/* 预警提示 */}
      {(warnings?.overdue?.length > 0 || warnings?.over_budget?.length > 0) && (
        <Alert
          type="warning"
          icon={<WarningOutlined />}
          message={`当前有 ${warnings.overdue.length + warnings.over_budget.length} 个预警项目待处理`}
          style={{ marginBottom: 16 }}
          showIcon
        />
      )}

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="项目总数"
              value={overview?.total_projects || 0}
              prefix={<ProjectOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="进行中"
              value={overview?.in_progress_projects || 0}
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="已完成"
              value={overview?.completed_projects || 0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="逾期项目"
              value={overview?.overdue_projects || 0}
              prefix={<AlertFilled />}
              valueStyle={{ color: overview?.overdue_projects > 0 ? '#ff4d4f' : '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="逾期项目" style={{ marginBottom: 16 }}>
            {warnings?.overdue?.length === 0 ? (
              <Text type="secondary">暂无逾期项目</Text>
            ) : (
              <List
                dataSource={warnings?.overdue || []}
                renderItem={(item) => (
                  <List.Item>
                    <List.Item.Meta
                      title={<Text strong>{item.project_name}</Text>}
                      description={`逾期 ${item.days_overdue} 天（计划结束：${item.plan_end_date}）`}
                    />
                    <Tag color="red">逾期</Tag>
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="超支项目" style={{ marginBottom: 16 }}>
            {warnings?.over_budget?.length === 0 ? (
              <Text type="secondary">暂无超支项目</Text>
            ) : (
              <List
                dataSource={warnings?.over_budget || []}
                renderItem={(item) => (
                  <List.Item>
                    <List.Item.Meta
                      title={<Text strong>{item.project_name}</Text>}
                      description={`超支 ¥${item.overrun}（预算 ¥${item.budget_amount}，已发生 ¥${item.total_cost}）`}
                    />
                    <Tag color="orange">超支</Tag>
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card>
            <Statistic
              title="总预算"
              value={overview?.total_budget || '0'}
              prefix={<MoneyCollectOutlined />}
              suffix="元"
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card>
            <Statistic
              title="总支出"
              value={overview?.total_spent || '0'}
              prefix={<MoneyCollectOutlined />}
              suffix="元"
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
