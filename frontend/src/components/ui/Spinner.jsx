import { cn } from '@/lib/utils'

/**
 * Loading spinner component
 *
 * @param {'sm'|'md'|'lg'|'xl'} size
 * @param {boolean} center - centers it in container
 * @param {string} label - accessible label
 */
export function Spinner({ size = 'md', center = false, label = 'Loading...', className }) {
  const sizeClasses = {
    xs: 'w-3 h-3 border',
    sm: 'w-4 h-4 border-2',
    md: 'w-6 h-6 border-2',
    lg: 'w-8 h-8 border-2',
    xl: 'w-12 h-12 border-4',
  }

  const spinner = (
    <div
      role="status"
      aria-label={label}
      className={cn(
        'rounded-full border-primary-200 border-t-primary-600 animate-spin',
        sizeClasses[size] || sizeClasses.md,
        className
      )}
    />
  )

  if (center) {
    return (
      <div className="flex items-center justify-center w-full py-8">
        {spinner}
      </div>
    )
  }

  return spinner
}

/**
 * Full-page loading overlay
 */
export function PageSpinner({ label = 'Loading...' }) {
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-white/80 backdrop-blur-sm">
      <Spinner size="xl" label={label} />
      <p className="mt-3 text-sm text-gray-500">{label}</p>
    </div>
  )
}
