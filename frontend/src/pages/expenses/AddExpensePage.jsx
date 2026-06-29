import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Info } from 'lucide-react'
import expenseService from '@/services/expenseService'
import categoryService from '@/services/categoryService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card, CardHeader, CardBody, CardFooter } from '@/components/ui/Card'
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

export default function AddExpensePage() {
  const navigate = useNavigate()
  const [categories, setCategories] = useState([])
  const [isSubmitting, setIsSubmitting] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(expenseSchema),
    defaultValues: {
      title: '',
      description: '',
      amount: '',
      expense_date: new Date().toISOString().split('T')[0],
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
    categoryService.getCategories().then(setCategories).catch(() => {})
  }, [])

  const categoryOptions = categories.map((c) => ({ value: String(c.id), label: c.name }))

  const onSubmit = async (values) => {
    setIsSubmitting(true)
    try {
      // Normalize date to YYYY-MM-DD (backend expects ISO date)
      let expense_date = values.expense_date
      // If user-facing date is in DD-MM-YYYY, convert it
      if (/^\d{2}-\d{2}-\d{4}$/.test(expense_date)) {
        const [d, m, y] = expense_date.split('-')
        expense_date = `${y}-${m.padStart(2, '0')}-${d.padStart(2, '0')}`
      } else {
        // ensure ISO date (handles Date objects or other formats)
        try {
          expense_date = new Date(expense_date).toISOString().split('T')[0]
        } catch {
          // leave as-is; backend will return validation error if still invalid
        }
      }

      const payload = {
        ...values,
        amount: parseFloat(values.amount),
        expense_date,
        // category_id is a UUID string in the API; do not convert to integer
        category_id: values.category_id,
        is_recurring: values.is_recurring || false,
      }
      // Remove empty optional fields
      if (!payload.description) delete payload.description
      if (!payload.payment_method) delete payload.payment_method
      if (!payload.tag) delete payload.tag
      if (!payload.frequency) delete payload.frequency

      await expenseService.createExpense(payload)
      toast.success(
        willRequireApproval
          ? 'Expense submitted for approval (amount > ₹5000).'
          : 'Expense added successfully.'
      )
      navigate('/expenses')
    } catch (err) {
      // Prefer backend validation message when available
      const msg = err?.response?.data?.message || err?.response?.data || null
      if (msg) toast.error(String(msg))
      else toast.error('Validation error. Please check your input.')
    } finally {
      setIsSubmitting(false)
    }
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
          <h1 className="text-2xl font-bold text-gray-900">Add Expense</h1>
          <p className="text-sm text-gray-500 mt-0.5">Record a new expense</p>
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
            {/* Title */}
            <Input
              label="Title"
              placeholder="e.g., Team lunch, Office supplies"
              error={errors.title?.message}
              required
              {...register('title')}
            />

            {/* Description */}
            <div className="flex flex-col gap-1">
              <label className="block text-sm font-medium text-gray-700">
                Description
              </label>
              <textarea
                placeholder="Optional notes or description..."
                className="block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 shadow-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 placeholder:text-gray-400"
                rows={3}
                {...register('description')}
              />
            </div>

            {/* Amount + Date */}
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

            {/* Category + Payment Method */}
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

            {/* Tag */}
            <Input
              label="Tag"
              placeholder="e.g., travel, office, personal"
              helperText="Optional label for filtering"
              {...register('tag')}
            />

            {/* Recurring */}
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
              {isSubmitting ? 'Saving...' : 'Add Expense'}
            </Button>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}
