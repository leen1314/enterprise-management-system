import { Routes, Route, Navigate } from 'react-router-dom'
import { Spin } from 'antd'
import { useAuth, AuthProvider } from './hooks/useAuth'
import MainLayout from './components/MainLayout'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import ProjectList from './pages/ProjectList'
import ProjectDetail from './pages/ProjectDetail'
import ExpenseList from './pages/ExpenseList'
import ExpenseForm from './pages/ExpenseForm'
import ExpenseDetail from './pages/ExpenseDetail'
import Approval from './pages/Approval'
import AdminUsers from './pages/AdminUsers'
import AdminDepartments from './pages/AdminDepartments'
import AdminRoles from './pages/AdminRoles'
import FinanceManage from './pages/FinanceManage'
import WarningManage from './pages/WarningManage'
import Reports from './pages/Reports'
import AdminApprovalTemplates from './pages/AdminApprovalTemplates'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <Spin style={{ marginTop: 100, display: 'block', textAlign: 'center' }} fullscreen />
  if (!user) return <Navigate to="/login" replace />
  return children
}

function AppRoutes() {
  const { user, loading } = useAuth()
  if (loading) return <Spin style={{ marginTop: 100, display: 'block', textAlign: 'center' }} fullscreen />

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : <Login />} />
      <Route path="/" element={<ProtectedRoute><MainLayout /></ProtectedRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="projects" element={<ProjectList />} />
        <Route path="projects/:id" element={<ProjectDetail />} />
        <Route path="expense-claims" element={<ExpenseList />} />
        <Route path="expense-claims/new" element={<ExpenseForm />} />
        <Route path="expense-claims/:id" element={<ExpenseDetail />} />
        <Route path="expense-claims/:id/edit" element={<ExpenseForm />} />
        <Route path="approval" element={<Approval />} />
        <Route path="admin/users" element={<AdminUsers />} />
        <Route path="admin/departments" element={<AdminDepartments />} />
        <Route path="admin/roles" element={<AdminRoles />} />
        <Route path="finance/manage" element={<FinanceManage />} />
        <Route path="system/warnings" element={<WarningManage />} />
        <Route path="reports" element={<Reports />} />
        <Route path="admin/approval-templates" element={<AdminApprovalTemplates />} />
      </Route>
      <Route path="/register" element={<Register />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  )
}
