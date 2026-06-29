import { cn } from '@/lib/utils'

/**
 * Card container component
 */
export function Card({ className, children, ...props }) {
  return (
    <div
      className={cn(
        'bg-white rounded-xl border border-gray-200 shadow-sm',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

/**
 * Card header with optional title and action
 */
export function CardHeader({ className, title, action, children, ...props }) {
  return (
    <div
      className={cn(
        'flex items-center justify-between px-5 py-4 border-b border-gray-100',
        className
      )}
      {...props}
    >
      {title ? (
        <>
          <h3 className="text-base font-semibold text-gray-900">{title}</h3>
          {action && <div>{action}</div>}
        </>
      ) : (
        children
      )}
    </div>
  )
}

/**
 * Card body/content area
 */
export function CardBody({ className, children, ...props }) {
  return (
    <div className={cn('px-5 py-4', className)} {...props}>
      {children}
    </div>
  )
}

/**
 * Card footer area
 */
export function CardFooter({ className, children, ...props }) {
  return (
    <div
      className={cn(
        'px-5 py-3 border-t border-gray-100 bg-gray-50 rounded-b-xl',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}
