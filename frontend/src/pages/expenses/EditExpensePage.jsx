import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Info } from 'lucide-react'
import expenseService from '@/services/expenseService'
import categoryService from '@/services/categoryService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card, CardHeader, CardBody, CardFooter } from '@/components/ui/Card'
import { Spinner } from '@/components/ui/Spinner'
import toast from 'react-hot-toast'

const expenseSchema = z.object({
  title: z
    .string()
    .min(1, 'Title is required')
    .max(255, 'Title must be at most 255 characters'),
  description: z.string().optional(),
  amount: z
    .string()
    .min(1, 'Amount is required')
    .refine((v) => !isNaN(parseFloat(v)) && parseFloat(v) > 0, {
      message: 'Amount must be a positive number',
    }),
  expense_date: z.string().min(1, 'Date is required'),
  category_id: z.string().min(1, 'Category is required'),
  payment_method: z.string().optional(),
  tag: z.string().optional(),
  is_recurring: z.boolean().optional(),
  frequency: z.string().optional(),
})

const PAYMENT_METHODS = [
  { value: '', label: 'Select payment method' },
  { value: 'CASH', label: 'Cash' },
  { value: 'CARD', label: 'Card' },
  { value: 'UPI', label: 'UPI' },
  { value: 'BANK_TRANSFER', label: 'Bank Transfer' },
  { value: 'OTHER', label: 'Other' },
]

const FREQUENCY_OPTIONS = [
  { value: '', label: 'Select frequency' },
  { value: 'DAILY', label: 'Daily' },
  { value: 'WEEKLY', label: 'Weekly' },
  { value: 'MONTHLY', label: 'Monthly' },
  { value: 'YEARLY', label: 'Yearly' },
]

export default function EditExpensePage() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [categories, setCategories] = useState([])
  const [loadingExpense, setLoadingExpense] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [notFound, setNotFound] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(expenseSchema),
    defaultValues: {
      title: '',
      description: '',
      amount: '',
      expense_date: '',
      category_id: '',
      payment_method: '',
      tag: '',
      is_recurring: false,
      frequency: '',
    },
  })

  const watchAmount = watch('amount')
  const watchIsRecurring = watch('is_recurring')
  const willRequireApproval = parseFloat(watchAmount) > 5000

  useEffect(() => {
    const fetchData = async () => {
      setLoadingExpense(true)
      try {
        const [expense, cats] = await Promise.all([
          expenseService.getExpense(id),
          categoryService.getCategories(),
        ])
        setCategories(cats)

        // Populate form
        reset({
          title: expense.title || '',
          description: expense.description || '',
          amount: String(expense.amount || ''),
          expense_date: expense.expense_date
            ? expense.expense_date.split('T')[0]
            : '',
          category_id: String(expense.category_id || expense.category?.id || ''),
          payment_method: expense.payment_method || '',
          tag: expense.tag || '',
          is_recurring: expense.is_recurring || false,
          frequency: expense.frequency || '',
        })
      } catch (err) {
        if (err?.response?.status === 404) setNotFound(true)
      } finally {
        setLoadingExpense(false)
      }
    }

    fetchData()
  }, [id, reset])

  const categoryOptions = categories.map((c) => ({ value: String(c.id), label: c.name }))

  const onSubmit = async (values) => {
    setIsSubmitting(true)
    try {
      const payload = {
        ...values,
        amount: parseFloat(values.amount),
        category_id: parseInt(values.category_id, 10),
        is_recurring: values.is_recurring || false,
      }
      if (!payload.description) delete payload.description
      if (!payload.payment_method) delete payload.payment_method
      if (!payload.tag) delete payload.tag
      if (!payload.frequency) delete payload.frequency

      await expenseService.updateExpense(id, payload)
      toast.success('Expense updated successfully.')
      navigate('/expenses')
    } catch {
      // handled
    } finally {
      setIsSubmitting(false)
    }
  }

  if (loadingExpense) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size="lg" />
      </div>
    )
  }

  if (notFound) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <p className="text-gray-500">Expense not found.</p>
        <Button variant="secondary" onClick={() => navigate('/expenses')}>
          Back to Expenses
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-5 animate-fade-in max-w-2xl">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate('/expenses')}
          className="p-2 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Edit Expense</h1>
          <p className="text-sm text-gray-500 mt-0.5">Update expense details</p>
        </div>
      </div>

      {/* Approval notice */}
      {willRequireApproval && (
        <div className="flex items-start gap-3 px-4 py-3 rounded-lg bg-amber-50 border border-amber-200">
          <Info className="w-5 h-5 text-amber-500 flex-shrink-0 mt-0.5" />
          <p className="text-sm text-amber-700">
            Expenses over <strong>₹5,000</strong> are automatically submitted for manager approval.
          </p>
        </div>
      )}

      <Card>
        <CardHeader title="Expense Details" />
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <CardBody className="space-y-5">
            <Input
              label="Title"
              placeholder="e.g., Team lunch, Office supplies"
              error={errors.title?.message}
              required
              {...register('title')}
            />

            <div className="flex flex-col gap-1">
              <label className="block text-sm font-medium text-gray-700">Description</label>
              <textarea
                placeholder="Optional notes or description..."
                className="block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 shadow-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 placeholder:text-gray-400"
                rows={3}
                {...register('description')}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Amount (₹)"
                type="number"
                placeholder="0.00"
                step="0.01"
                min="0.01"
                error={errors.amount?.message}
                required
                {...register('amount')}
              />
              <Input
                label="Date"
                type="date"
                error={errors.expense_date?.message}
                required
                {...register('expense_date')}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Select
                label="Category"
                options={categoryOptions}
                placeholder="Select category"
                error={errors.category_id?.message}
                required
                {...register('category_id')}
              />
              <Select
                label="Payment Method"
                options={PAYMENT_METHODS}
                {...register('payment_method')}
              />
            </div>

            <Input
              label="Tag"
              placeholder="e.g., travel, office, personal"
              helperText="Optional label for filtering"
              {...register('tag')}
            />

            <div className="space-y-3">
              <label className="flex items-center gap-3 cursor-pointer select-none">
                <input
                  type="checkbox"
                  className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                  {...register('is_recurring')}
                />
                <span className="text-sm font-medium text-gray-700">Recurring expense</span>
              </label>
              {watchIsRecurring && (
                <div className="pl-7">
                  <Select
                    label="Frequency"
                    options={FREQUENCY_OPTIONS}
                    {...register('frequency')}
                  />
                </div>
              )}
            </div>
          </CardBody>

          <CardFooter className="flex items-center justify-end gap-3">
            <Button
              type="button"
              variant="secondary"
              size="md"
              onClick={() => navigate('/expenses')}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={isSubmitting}>
              {isSubmitting ? 'Saving...' : 'Update Expense'}
            </Button>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}
