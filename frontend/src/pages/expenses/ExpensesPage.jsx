import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, Search, Pencil, Trash2, Receipt, Filter, X } from 'lucide-react'
import expenseService from '@/services/expenseService'
import categoryService from '@/services/categoryService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Badge } from '@/components/ui/Badge'
import { Card, CardHeader, CardBody } from '@/components/ui/Card'
import { Table, Thead, Tbody, Tr, Th, Td } from '@/components/ui/Table'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { Pagination } from '@/components/ui/Pagination'
import { formatCurrency, formatDate } from '@/lib/utils'
import { useDebounce } from '@/hooks/useDebounce'
import toast from 'react-hot-toast'

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'COMPLETED', label: 'Completed' },
  { value: 'PENDING_APPROVAL', label: 'Pending Approval' },
  { value: 'APPROVED', label: 'Approved' },
  { value: 'REJECTED', label: 'Rejected' },
]

const PAGE_SIZE = 10

export default function ExpensesPage() {
  const navigate = useNavigate()

  const [expenses, setExpenses] = useState([])
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [totalItems, setTotalItems] = useState(0)
  const [currentPage, setCurrentPage] = useState(1)

  // Filters
  const [tagFilter, setTagFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const debouncedTag = useDebounce(tagFilter, 400)

  // Delete modal
  const [deleteModal, setDeleteModal] = useState({ open: false, expense: null })
  const [deleting, setDeleting] = useState(false)

  const categoryOptions = [
    { value: '', label: 'All Categories' },
    ...categories.map((c) => ({ value: c.id, label: c.name })),
  ]

  const fetchExpenses = useCallback(async () => {
    setLoading(true)
    try {
      const params = {
        page: currentPage,
        page_size: PAGE_SIZE,
        ...(debouncedTag && { tag: debouncedTag }),
        ...(categoryFilter && { category_id: categoryFilter }),
        ...(statusFilter && { status: statusFilter }),
        ...(startDate && { start_date: startDate }),
        ...(endDate && { end_date: endDate }),
      }
      const data = await expenseService.getExpenses(params)
      if (Array.isArray(data)) {
        setExpenses(data)
        setTotalItems(data.length)
      } else {
        setExpenses(data.items || data.expenses || [])
        setTotalItems(data.total || data.total_count || data.count || 0)
      }
    } catch {
      // handled by interceptor
    } finally {
      setLoading(false)
    }
  }, [currentPage, debouncedTag, categoryFilter, statusFilter, startDate, endDate])

  useEffect(() => {
    fetchExpenses()
  }, [fetchExpenses])

  useEffect(() => {
    categoryService.getCategories().then(setCategories).catch(() => {})
  }, [])

  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1)
  }, [debouncedTag, categoryFilter, statusFilter, startDate, endDate])

  const handleDelete = async () => {
    if (!deleteModal.expense) return
    setDeleting(true)
    try {
      await expenseService.deleteExpense(deleteModal.expense.id)
      toast.success('Expense deleted.')
      setDeleteModal({ open: false, expense: null })
      fetchExpenses()
    } catch {
      // handled
    } finally {
      setDeleting(false)
    }
  }

  const clearFilters = () => {
    setTagFilter('')
    setCategoryFilter('')
    setStatusFilter('')
    setStartDate('')
    setEndDate('')
  }

  const hasFilters = tagFilter || categoryFilter || statusFilter || startDate || endDate
  const totalPages = Math.ceil(totalItems / PAGE_SIZE)

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Expenses</h1>
          <p className="text-sm text-gray-500 mt-0.5">Manage and track your expenses</p>
        </div>
        <Button variant="primary" size="sm" onClick={() => navigate('/expenses/add')}>
          <Plus className="w-4 h-4" />
          Add Expense
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardBody>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-3">
            <Input
              placeholder="Search by tag..."
              leftIcon={<Search className="w-4 h-4" />}
              value={tagFilter}
              onChange={(e) => setTagFilter(e.target.value)}
            />
            <Select
              options={categoryOptions}
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              placeholder="All Categories"
            />
            <Select
              options={STATUS_OPTIONS}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              placeholder="All Statuses"
            />
            <Input
              type="date"
              placeholder="Start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
            <Input
              type="date"
              placeholder="End date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>
          {hasFilters && (
            <div className="mt-2 flex items-center gap-2">
              <span className="text-xs text-gray-500">Active filters</span>
              <button
                onClick={clearFilters}
                className="inline-flex items-center gap-1 text-xs text-primary-600 hover:underline"
              >
                <X className="w-3 h-3" />
                Clear all
              </button>
            </div>
          )}
        </CardBody>
      </Card>

      {/* Table */}
      <Card>
        <CardHeader
          title={`Expenses ${totalItems > 0 ? `(${totalItems})` : ''}`}
        />
        <CardBody className="p-0">
          {loading ? (
            <Spinner center />
          ) : expenses.length === 0 ? (
            <EmptyState
              icon={<Receipt className="w-6 h-6" />}
              title={hasFilters ? 'No matching expenses' : 'No expenses yet'}
              description={
                hasFilters
                  ? 'Try adjusting your filters.'
                  : 'Add your first expense to get started.'
              }
              actionLabel={hasFilters ? undefined : 'Add Expense'}
              onAction={hasFilters ? undefined : () => navigate('/expenses/add')}
            />
          ) : (
            <>
              <Table>
                <Thead>
                  <Tr>
                    <Th>Title</Th>
                    <Th>Category</Th>
                    <Th>Date</Th>
                    <Th>Amount</Th>
                    <Th>Status</Th>
                    <Th>Tag</Th>
                    <Th className="text-right">Actions</Th>
                  </Tr>
                </Thead>
                <Tbody>
                  {expenses.map((expense) => (
                    <Tr key={expense.id}>
                      <Td>
                        <div>
                          <p className="font-medium text-gray-900">{expense.title}</p>
                          {expense.description && (
                            <p className="text-xs text-gray-400 truncate max-w-xs">
                              {expense.description}
                            </p>
                          )}
                        </div>
                      </Td>
                      <Td className="text-gray-500">
                        {expense.category_name || expense.category?.name || '–'}
                      </Td>
                      <Td className="text-gray-500">
                        {formatDate(expense.expense_date || expense.date)}
                      </Td>
                      <Td className="font-semibold text-gray-900">
                        {formatCurrency(expense.amount)}
                      </Td>
                      <Td>
                        <Badge type="expense-status" value={expense.status} />
                      </Td>
                      <Td className="text-gray-400 text-xs">{expense.tag || '–'}</Td>
                      <Td>
                        <div className="flex items-center gap-2 justify-end">
                          <button
                            onClick={() => navigate(`/expenses/${expense.id}/edit`)}
                            className="p-1.5 rounded-lg text-gray-400 hover:text-primary-600 hover:bg-primary-50 transition-colors"
                            title="Edit"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() =>
                              setDeleteModal({ open: true, expense })
                            }
                            className="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </Td>
                    </Tr>
                  ))}
                </Tbody>
              </Table>

              {totalPages > 1 && (
                <Pagination
                  currentPage={currentPage}
                  totalPages={totalPages}
                  totalItems={totalItems}
                  pageSize={PAGE_SIZE}
                  onPageChange={setCurrentPage}
                  className="px-4"
                />
              )}
            </>
          )}
        </CardBody>
      </Card>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={deleteModal.open}
        onClose={() => setDeleteModal({ open: false, expense: null })}
        title="Delete Expense"
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            Are you sure you want to delete{' '}
            <span className="font-semibold text-gray-900">
              "{deleteModal.expense?.title}"
            </span>
            ? This action cannot be undone.
          </p>
          <div className="flex items-center gap-3 justify-end">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setDeleteModal({ open: false, expense: null })}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              size="sm"
              loading={deleting}
              onClick={handleDelete}
            >
              Delete
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
