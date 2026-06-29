import { useState, useEffect } from 'react'

/**
 * Debounce a value by the given delay in milliseconds.
 * @param {*} value - The value to debounce
 * @param {number} delay - Delay in ms (default 400)
 * @returns debounced value
 */
export function useDebounce(value, delay = 400) {
  const [debouncedValue, setDebouncedValue] = useState(value)

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedValue(value)
    }, delay)

    return () => {
      clearTimeout(timer)
    }
  }, [value, delay])

  return debouncedValue
}
