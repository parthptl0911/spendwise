import { cn } from '@/lib/utils'
import { Loader2 } from 'lucide-react'

const variantClasses = {
  primary:
    'bg-primary-600 hover:bg-primary-700 text-white border-transparent focus:ring-primary-500',
  secondary:
    'bg-white hover:bg-gray-50 text-gray-700 border-gray-300 focus:ring-primary-500',
  danger:
    'bg-red-600 hover:bg-red-700 text-white border-transparent focus:ring-red-500',
  ghost:
    'bg-transparent hover:bg-gray-100 text-gray-700 border-transparent focus:ring-gray-400',
  success:
    'bg-emerald-600 hover:bg-emerald-700 text-white border-transparent focus:ring-emerald-500',
  warning:
    'bg-amber-500 hover:bg-amber-600 text-white border-transparent focus:ring-amber-400',
}

const sizeClasses = {
  xs: 'px-2.5 py-1.5 text-xs',
  sm: 'px-3 py-1.5 text-sm',
  md: 'px-4 py-2 text-sm',
  lg: 'px-6 py-3 text-base',
}

/**
 * Reusable Button component
 *
 * @param {'primary'|'secondary'|'danger'|'ghost'|'success'|'warning'} variant
 * @param {'xs'|'sm'|'md'|'lg'} size
 * @param {boolean} loading - shows spinner and disables
 * @param {boolean} fullWidth - w-full
 * @param {boolean} disabled
 * @param {React.ReactNode} children
 */
export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  fullWidth = false,
  disabled = false,
  className,
  children,
  type = 'button',
  ...props
}) {
  const isDisabled = disabled || loading

  return (
    <button
      type={type}
      disabled={isDisabled}
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-lg border font-medium',
        'transition-colors duration-150',
        'focus:outline-none focus:ring-2 focus:ring-offset-2',
        variantClasses[variant] || variantClasses.primary,
        sizeClasses[size] || sizeClasses.md,
        fullWidth && 'w-full',
        isDisabled && 'opacity-60 cursor-not-allowed pointer-events-none',
        className
      )}
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" />}
      {children}
    </button>
  )
}
