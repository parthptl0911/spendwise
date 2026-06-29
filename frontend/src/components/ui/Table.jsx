import { cn } from '@/lib/utils'

/**
 * Responsive table wrapper
 */
export function Table({ className, children, ...props }) {
  return (
    <div className="w-full overflow-x-auto rounded-lg border border-gray-200">
      <table
        className={cn('w-full text-sm text-left text-gray-700', className)}
        {...props}
      >
        {children}
      </table>
    </div>
  )
}

/**
 * Table head
 */
export function Thead({ className, children, ...props }) {
  return (
    <thead
      className={cn('text-xs text-gray-500 uppercase bg-gray-50 border-b border-gray-200', className)}
      {...props}
    >
      {children}
    </thead>
  )
}

/**
 * Table body
 */
export function Tbody({ className, children, ...props }) {
  return (
    <tbody
      className={cn('divide-y divide-gray-100', className)}
      {...props}
    >
      {children}
    </tbody>
  )
}

/**
 * Table row
 */
export function Tr({ className, hover = true, striped = false, index, children, ...props }) {
  return (
    <tr
      className={cn(
        'transition-colors',
        hover && 'hover:bg-gray-50',
        striped && index % 2 === 0 && 'bg-gray-50/50',
        className
      )}
      {...props}
    >
      {children}
    </tr>
  )
}

/**
 * Table header cell
 */
export function Th({ className, children, ...props }) {
  return (
    <th
      className={cn('px-4 py-3 font-semibold tracking-wide whitespace-nowrap', className)}
      {...props}
    >
      {children}
    </th>
  )
}

/**
 * Table data cell
 */
export function Td({ className, children, ...props }) {
  return (
    <td
      className={cn('px-4 py-3 whitespace-nowrap', className)}
      {...props}
    >
      {children}
    </td>
  )
}
