import { cn } from '@/lib/utils'
import { Button } from './Button'

/**
 * Empty state component shown when a list is empty
 *
 * @param {React.ReactNode} icon - Icon to display
 * @param {string} title - Main message
 * @param {string} description - Sub-message
 * @param {string} actionLabel - Button label
 * @param {Function} onAction - Button click handler
 */
export function EmptyState({
  icon,
  title = 'No items found',
  description,
  actionLabel,
  onAction,
  className,
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center py-12 px-6 text-center',
        className
      )}
    >
      {icon && (
        <div className="flex items-center justify-center w-14 h-14 rounded-full bg-gray-100 text-gray-400 mb-4">
          {icon}
        </div>
      )}
      <h3 className="text-sm font-semibold text-gray-900 mb-1">{title}</h3>
      {description && (
        <p className="text-sm text-gray-500 max-w-xs mb-4">{description}</p>
      )}
      {actionLabel && onAction && (
        <Button variant="primary" size="sm" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  )
}
