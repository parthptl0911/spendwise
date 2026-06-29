import { useState, useEffect, useCallback } from 'react'
import { Download, BarChart3, Filter } from 'lucide-react'
import reportService from '@/services/reportService'
import categoryService from '@/services/categoryService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { ExpenseByCategoryChart } from '@/components/charts/ExpenseByCategoryChart'
import { ExpenseByMonthChart } from '@/components/charts/ExpenseByMonthChart'
import { UserWiseExpenseChart } from '@/components/charts/UserWiseExpenseChart'
import { formatCurrency } from '@/lib/utils'
import { useDebounce } from '@/hooks/useDebounce'
import toast from 'react-hot-toast'

function SummaryCard({ label, value, sublabel, loading }) {
  return (
    <Card>
      <CardBody>
        <p className="text-sm text-gray-500">{label}</p>
        {loading ? (
          <div className="h-7 w-24 bg-gray-200 rounded animate-pulse mt-1" />
        ) : (
          <p className="text-xl font-bold text-gray-900 mt-1">{value || '–'}</p>
        )}
        {sublabel && <p className="text-xs text-gray-400 mt-0.5">{sublabel}</p>}
      </CardBody>
    </Card>
  )
}

export default function ReportsPage() {
  const [report, setReport] = useState(null)
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)

  const [usernameFilter, setUsernameFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const debouncedUsername = useDebounce(usernameFilter, 500)

  const categoryOptions = [
    { value: '', label: 'All Categories' },
    ...categories.map((c) => ({ value: c.id, label: c.name })),
  ]

  const fetchReport = useCallback(async () => {
    setLoading(true)
    try {
      const params = {
        ...(debouncedUsername && { username: debouncedUsername }),
        ...(categoryFilter && { category_id: categoryFilter }),
        ...(startDate && { start_date: startDate }),
        ...(endDate && { end_date: endDate }),
      }
      const data = await reportService.getReports(params)
      setReport(data)
    } catch {
      // handled
    } finally {
      setLoading(false)
    }
  }, [debouncedUsername, categoryFilter, startDate, endDate])

  useEffect(() => {
    fetchReport()
  }, [fetchReport])

  useEffect(() => {
    categoryService.getCategories().then(setCategories).catch(() => {})
  }, [])

  const handleExport = async () => {
    setExporting(true)
    try {
      await reportService.exportCSV({
        ...(debouncedUsername && { username: debouncedUsername }),
        ...(categoryFilter && { category_id: categoryFilter }),
        ...(startDate && { start_date: startDate }),
        ...(endDate && { end_date: endDate }),
      })
      toast.success('Report exported successfully.')
    } catch {
      // handled
    } finally {
      setExporting(false)
    }
  }

  const topCategory =
    report?.by_category?.length > 0
      ? [...report.by_category].sort((a, b) => (b.total_amount || 0) - (a.total_amount || 0))[0]
          ?.category_name
      : null

  const topUser =
    report?.by_user?.length > 0
      ? [...report.by_user].sort((a, b) => (b.total_amount || 0) - (a.total_amount || 0))[0]
          ?.username
      : null

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Reports</h1>
          <p className="text-sm text-gray-500 mt-0.5">Analyze and export expense data</p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          loading={exporting}
          onClick={handleExport}
        >
          <Download className="w-4 h-4" />
          Export CSV
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader title="Filters" />
        <CardBody>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <Input
              placeholder="Filter by username..."
              value={usernameFilter}
              onChange={(e) => setUsernameFilter(e.target.value)}
            />
            <Select
              options={categoryOptions}
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              placeholder="All Categories"
            />
            <Input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              placeholder="Start date"
            />
            <Input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              placeholder="End date"
            />
          </div>
        </CardBody>
      </Card>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <SummaryCard
          label="Total Amount"
          value={report ? formatCurrency(report.total_amount || 0) : null}
          loading={loading}
        />
        <SummaryCard
          label="Total Transactions"
          value={report?.total_count ?? null}
          sublabel="expenses"
          loading={loading}
        />
        <SummaryCard
          label="Top Category"
          value={topCategory}
          loading={loading}
        />
        <SummaryCard
          label="Top Spender"
          value={topUser}
          loading={loading}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader title="By Category" />
          <CardBody>
            {loading ? <Spinner center /> : <ExpenseByCategoryChart data={report?.by_category || []} />}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="By Month" />
          <CardBody>
            {loading ? <Spinner center /> : <ExpenseByMonthChart data={report?.by_month || []} />}
          </CardBody>
        </Card>
      </div>

      {/* User Wise Chart */}
      {report?.by_user && report.by_user.length > 0 && (
        <Card>
          <CardHeader title="By User" />
          <CardBody>
            {loading ? <Spinner center /> : <UserWiseExpenseChart data={report.by_user} />}
          </CardBody>
        </Card>
      )}

      {/* Category Breakdown Table */}
      <Card>
        <CardHeader title="Category Breakdown" />
        <CardBody className="p-0">
          {loading ? (
            <Spinner center />
          ) : !report?.by_category?.length ? (
            <EmptyState
              icon={<BarChart3 className="w-6 h-6" />}
              title="No data available"
              description="Adjust filters to see report data."
            />
          ) : (
            <Table>
              <Thead>
                <Tr>
                  <Th>Category</Th>
                  <Th>Transactions</Th>
                  <Th>Total Amount</Th>
                  <Th>% of Total</Th>
                </Tr>
              </Thead>
              <Tbody>
                {report.by_category.map((row, i) => {
                  const percent =
                    report.total_amount > 0
                      ? ((row.total_amount / report.total_amount) * 100).toFixed(1)
                      : 0
                  return (
                    <Tr key={i}>
                      <Td className="font-medium text-gray-900">
                        {row.category_name || 'Uncategorized'}
                      </Td>
                      <Td className="text-gray-600">{row.count || row.total_count || '–'}</Td>
                      <Td className="font-semibold text-gray-900">
                        {formatCurrency(row.total_amount)}
                      </Td>
                      <Td>
                        <div className="flex items-center gap-2">
                          <div className="flex-1 bg-gray-100 rounded-full h-1.5 max-w-[80px]">
                            <div
                              className="bg-primary-600 h-1.5 rounded-full"
                              style={{ width: `${percent}%` }}
                            />
                          </div>
                          <span className="text-sm text-gray-600">{percent}%</span>
                        </div>
                      </Td>
                    </Tr>
                  )
                })}
              </Tbody>
            </Table>
          )}
        </CardBody>
      </Card>
    </div>
  )
}
