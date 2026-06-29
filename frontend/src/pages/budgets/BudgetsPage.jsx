import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { PlusCircle, TrendingUp } from 'lucide-react'
import { useAuth } from '@/hooks/useAuth'
import budgetService from '@/services/budgetService'
import userService from '@/services/userService'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { formatCurrency } from '@/lib/utils'

export default function BudgetsPage() {
  const { user, isAdmin } = useAuth()
  const [budgets, setBudgets] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({
    category_id: '',
    monthly_limit: '',
    month: new Date().getMonth() + 1,
    year: new Date().getFullYear(),
    is_combined: false,
    target_user_id: '',
  })

  const loadData = async () => {
    setLoading(true)
    try {
      const [budgetData, userData] = await Promise.all([
        budgetService.getBudgets().catch(() => []),
        isAdmin() ? userService.listUsers().catch(() => []) : Promise.resolve([]),
      ])
      setBudgets(Array.isArray(budgetData) ? budgetData : [])
      setUsers(Array.isArray(userData) ? userData : [])
    } catch {
      toast.error('Unable to load budgets right now.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [isAdmin])

  const handleCreateBudget = async (e) => {
    e.preventDefault()
    try {
      if (isAdmin() && form.target_user_id) {
        await budgetService.createBudgetForUser({
          user_id: form.target_user_id,
          category_id: form.category_id,
          monthly_limit: Number(form.monthly_limit),
          month: Number(form.month),
          year: Number(form.year),
          is_combined: form.is_combined,
        })
      } else {
        await budgetService.createBudget({
          category_id: form.category_id,
          monthly_limit: Number(form.monthly_limit),
          month: Number(form.month),
          year: Number(form.year),
        })
      }
      toast.success('Budget saved successfully.')
      setForm((prev) => ({ ...prev, monthly_limit: '', category_id: '' }))
      await loadData()
    } catch {
      toast.error('Unable to save the budget.')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Budgets</h1>
          <p className="text-sm text-gray-500">Set monthly limits and monitor remaining balance.</p>
        </div>
      </div>

      <Card>
        <CardHeader title={isAdmin() ? 'Assign a budget' : 'Create a budget'} />
        <CardBody>
          <form onSubmit={handleCreateBudget} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {isAdmin() && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target user</label>
                <select
                  value={form.target_user_id}
                  onChange={(e) => setForm({ ...form, target_user_id: e.target.value })}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2"
                >
                  <option value="">Select a user</option>
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>{u.full_name || u.username}</option>
                  ))}
                </select>
              </div>
            )}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Category ID</label>
              <input
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                placeholder="UUID of a category"
                className="w-full rounded-lg border border-gray-300 px-3 py-2"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Monthly limit</label>
              <input
                type="number"
                min="0"
                step="0.01"
                value={form.monthly_limit}
                onChange={(e) => setForm({ ...form, monthly_limit: e.target.value })}
                className="w-full rounded-lg border border-gray-300 px-3 py-2"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Month</label>
              <input
                type="number"
                min="1"
                max="12"
                value={form.month}
                onChange={(e) => setForm({ ...form, month: e.target.value })}
                className="w-full rounded-lg border border-gray-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Year</label>
              <input
                type="number"
                value={form.year}
                onChange={(e) => setForm({ ...form, year: e.target.value })}
                className="w-full rounded-lg border border-gray-300 px-3 py-2"
              />
            </div>
            {isAdmin() && (
              <div className="flex items-center gap-2 pt-8">
                <input
                  id="is_combined"
                  type="checkbox"
                  checked={form.is_combined}
                  onChange={(e) => setForm({ ...form, is_combined: e.target.checked })}
                />
                <label htmlFor="is_combined" className="text-sm text-gray-700">Combined/shared budget</label>
              </div>
            )}
            <div className="md:col-span-2">
              <Button type="submit" variant="primary">
                <PlusCircle className="w-4 h-4 mr-2" />
                Save budget
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Current budgets" />
        <CardBody>
          {loading ? (
            <Spinner center />
          ) : budgets.length === 0 ? (
            <div className="text-sm text-gray-500">No budgets created yet.</div>
          ) : (
            <div className="space-y-3">
              {budgets.map((budget) => (
                <div key={budget.id} className="rounded-xl border border-gray-200 p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-gray-900">{budget.category_name || 'Category'}</p>
                      <p className="text-sm text-gray-500">{budget.month}/{budget.year}</p>
                    </div>
                    <div className="flex items-center gap-2 text-amber-600">
                      <TrendingUp className="w-4 h-4" />
                      <span className="font-semibold">{formatCurrency(budget.remaining_amount || budget.monthly_limit)}</span>
                    </div>
                  </div>
                  <div className="mt-3 h-2 rounded-full bg-gray-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-primary-600"
                      style={{ width: `${Math.min(100, ((budget.spent_amount || 0) / (budget.monthly_limit || 1)) * 100)}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-2">
                    Limit {formatCurrency(budget.monthly_limit)} • Spent {formatCurrency(budget.spent_amount || 0)}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  )
}
