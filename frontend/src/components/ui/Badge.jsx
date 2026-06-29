import { cn } from '@/lib/utils'

// Expense status badge variants
const expenseStatusVariants = {
  COMPLETED: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  PENDING_APPROVAL: 'bg-amber-100 text-amber-700 border-amber-200',
  APPROVED: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  REJECTED: 'bg-red-100 text-red-700 border-red-200',
}

// Approval status badge variants
const approvalStatusVariants = {
  PENDING: 'bg-amber-100 text-amber-700 border-amber-200',
  APPROVED: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  REJECTED: 'bg-red-100 text-red-700 border-red-200',
}

// Role badge variants
const roleVariants = {
  USER: 'bg-blue-100 text-blue-700 border-blue-200',
  MANAGER: 'bg-purple-100 text-purple-700 border-purple-200',
  ADMIN: 'bg-red-100 text-red-700 border-red-200',
}

// Generic color variants
const colorVariants = {
  green: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  yellow: 'bg-amber-100 text-amber-700 border-amber-200',
  red: 'bg-red-100 text-red-700 border-red-200',
  blue: 'bg-blue-100 text-blue-700 border-blue-200',
  purple: 'bg-purple-100 text-purple-700 border-purple-200',
  gray: 'bg-gray-100 text-gray-700 border-gray-200',
  indigo: 'bg-indigo-100 text-indigo-700 border-indigo-200',
}

const sizeClasses = {
  sm: 'text-xs px-2 py-0.5',
  md: 'text-xs px-2.5 py-1',
  lg: 'text-sm px-3 py-1',
}

/**
 * Status/role badge component
 *
 * @param {'expense-status'|'approval-status'|'role'|'green'|'yellow'|'red'|'blue'|'purple'|'gray'|'indigo'} type
 * @param {string} value - The status/role value to display
 * @param {'sm'|'md'|'lg'} size
 */
export function Badge({ type = 'gray', value, size = 'md', className, children }) {
  let variantClass = colorVariants.gray

  if (type === 'expense-status' && value) {
    variantClass = expenseStatusVariants[value] || colorVariants.gray
  } else if (type === 'approval-status' && value) {
    variantClass = approvalStatusVariants[value] || colorVariants.gray
  } else if (type === 'role' && value) {
    variantClass = roleVariants[value] || colorVariants.gray
  } else if (colorVariants[type]) {
    variantClass = colorVariants[type]
  }

  const displayText = children || (value ? value.replace(/_/g, ' ') : '')

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border font-medium',
        variantClass,
        sizeClasses[size] || sizeClasses.md,
        className
      )}
    >
      {displayText}
    </span>
  )
}
