import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Receipt,
  TrendingUp,
  CheckSquare,
  PiggyBank,
  Plus,
  ArrowRight,
} from 'lucide-react'
import { useAuth } from '@/hooks/useAuth'
import expenseService from '@/services/expenseService'
import approvalService from '@/services/approvalService'
import reportService from '@/services/reportService'
import budgetService from '@/services/budgetService'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { ExpenseByCategoryChart } from '@/components/charts/ExpenseByCategoryChart'
import { ExpenseByMonthChart } from '@/components/charts/ExpenseByMonthChart'
import { formatCurrency, formatDate } from '@/lib/utils'

function StatCard({ icon: Icon, label, value, sublabel, color = 'indigo', loading }) {
  const colorMap = {
    indigo: 'bg-indigo-50 text-indigo-600',
    green: 'bg-emerald-50 text-emerald-600',
    amber: 'bg-amber-50 text-amber-600',
    red: 'bg-red-50 text-red-600',
    purple: 'bg-purple-50 text-purple-600',
  }

  return (
    <Card>
      <CardBody className="flex items-center gap-4">
        <div className={`flex items-center justify-center w-12 h-12 rounded-xl ${colorMap[color]}`}>
          <Icon className="w-6 h-6" />
        </div>
        <div className="min-w-0">
          <p className="text-sm text-gray-500">{label}</p>
          {loading ? (
            <div className="h-7 w-24 bg-gray-200 rounded animate-pulse mt-1" />
          ) : (
            <p className="text-xl font-bold text-gray-900">{value}</p>
          )}
          {sublabel && <p className="text-xs text-gray-400 mt-0.5">{sublabel}</p>}
        </div>
      </CardBody>
    </Card>
  )
}

export default function DashboardPage() {
  const { isManager, isAdmin } = useAuth()
  const navigate = useNavigate()

  const [expenses, setExpenses] = useState([])
  const [approvals, setApprovals] = useState([])
  const [report, setReport] = useState(null)
  const [budgets, setBudgets] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchAll = async () => {
      setLoading(true)
      try {
        const [expData, budgetData] = await Promise.all([
          expenseService.getExpenses({ page: 1, page_size: 50 }),
          budgetService.getBudgets().catch(() => []),
        ])

        setExpenses(Array.isArray(expData) ? expData : expData?.items || expData?.expenses || [])
        setBudgets(Array.isArray(budgetData) ? budgetData : [])

        if (isManager()) {
          const [approvalData, reportData] = await Promise.all([
            approvalService.getPendingApprovals().catch(() => []),
            reportService.getReports().catch(() => null),
          ])
          setApprovals(Array.isArray(approvalData) ? approvalData : [])
          setReport(reportData)
        }
      } catch {
        // Errors handled by interceptor
      } finally {
        setLoading(false)
      }
    }

    fetchAll()
  }, [isManager])

  const totalAmount = expenses.reduce((sum, e) => sum + (e.amount || 0), 0)
  const pendingCount = approvals.filter((a) => a.status === 'PENDING').length
  const recentExpenses = expenses.slice(0, 5)

  // Budget usage
  const totalBudget = budgets.reduce((sum, b) => sum + (b.amount || b.limit || 0), 0)
  const budgetPercent = totalBudget > 0 ? Math.min(100, (totalAmount / totalBudget) * 100) : 0

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-0.5">Overview of your spending</p>
        </div>
        <Button
          variant="primary"
          size="sm"
          onClick={() => navigate('/expenses/add')}
        >
          <Plus className="w-4 h-4" />
          Add Expense
        </Button>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          icon={Receipt}
          label="Total Expenses"
          value={loading ? '–' : expenses.length}
          sublabel="All time"
          color="indigo"
          loading={loading}
        />
        <StatCard
          icon={TrendingUp}
          label="Total Amount"
          value={loading ? '–' : formatCurrency(totalAmount)}
          sublabel="All time"
          color="green"
          loading={loading}
        />
        {isManager() && (
          <StatCard
            icon={CheckSquare}
            label="Pending Approvals"
            value={loading ? '–' : pendingCount}
            sublabel="Awaiting review"
            color="amber"
            loading={loading}
          />
        )}
        <StatCard
          icon={PiggyBank}
          label="Budget Usage"
          value={loading ? '–' : `${budgetPercent.toFixed(0)}%`}
          sublabel={totalBudget > 0 ? `of ${formatCurrency(totalBudget)}` : 'No budget set'}
          color="purple"
          loading={loading}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader title="Expenses by Category" />
          <CardBody>
            {loading ? (
              <Spinner center />
            ) : (
              <ExpenseByCategoryChart
                data={
                  report?.by_category ||
                  Object.entries(
                    expenses.reduce((acc, e) => {
                      const name = e.category_name || e.category?.name || 'Uncategorized'
                      acc[name] = (acc[name] || 0) + (e.amount || 0)
                      return acc
                    }, {})
                  ).map(([name, amount]) => ({ category_name: name, total_amount: amount }))
                }
              />
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Monthly Expenses" />
          <CardBody>
            {loading ? (
              <Spinner center />
            ) : (
              <ExpenseByMonthChart data={report?.by_month || []} />
            )}
          </CardBody>
        </Card>
      </div>

      {/* Recent Expenses */}
      <Card>
        <CardHeader
          title="Recent Expenses"
          action={
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/expenses')}
            >
              View all <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Button>
          }
        />
        <CardBody className="p-0">
          {loading ? (
            <Spinner center />
          ) : recentExpenses.length === 0 ? (
            <EmptyState
              icon={<Receipt className="w-6 h-6" />}
              title="No expenses yet"
              description="Add your first expense to get started."
              actionLabel="Add Expense"
              onAction={() => navigate('/expenses/add')}
            />
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Title</Th>
                  <Th>Category</Th>
                  <Th>Date</Th>
                  <Th>Amount</Th>
                  <Th>Status</Th>
                </Tr>
              </Thead>
              <Tbody>
                {recentExpenses.map((expense) => (
                  <Tr key={expense.id}>
                    <Td className="font-medium text-gray-900">{expense.title}</Td>
                    <Td className="text-gray-500">
                      {expense.category_name || expense.category?.name || '–'}
                    </Td>
                    <Td className="text-gray-500">{formatDate(expense.expense_date || expense.date)}</Td>
                    <Td className="font-semibold text-gray-900">{formatCurrency(expense.amount)}</Td>
                    <Td>
                      <Badge type="expense-status" value={expense.status} />
                    </Td>
                  </Tr>
                ))}
              </Tbody>
            </Table>
          )}
        </CardBody>
      </Card>
    </div>
  )
}
