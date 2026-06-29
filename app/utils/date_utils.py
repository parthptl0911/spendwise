"""
app/utils/date_utils.py

Date utility functions for SpendWise.

Provides helpers for computing recurring expense next-run dates
following WEEKLY (every 7 days) or MONTHLY (same date, next month) rules.
"""
from __future__ import annotations

from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from app.models.recurring_expense import RecurringFrequency


def compute_next_run_date(from_date: date, frequency: RecurringFrequency) -> date:
    """Compute the next occurrence date for a recurring expense.

    Business rules:
      - WEEKLY:  next_run_date = from_date + 7 days
      - MONTHLY: next_run_date = from_date + 1 calendar month
                 (uses dateutil.relativedelta to handle month-end edge cases,
                  e.g., Jan 31 → Feb 28/29)

    Args:
        from_date:  The reference date to compute from.
                    On initial creation: the expense_date.
                    On subsequent runs: the previous next_run_date.
        frequency:  RecurringFrequency.WEEKLY or RecurringFrequency.MONTHLY.

    Returns:
        The next date on which a new occurrence should be generated.

    Examples:
        compute_next_run_date(date(2024, 1, 15), RecurringFrequency.WEEKLY)
        → date(2024, 1, 22)

        compute_next_run_date(date(2024, 1, 31), RecurringFrequency.MONTHLY)
        → date(2024, 2, 29)  (2024 is a leap year)
    """
    if frequency == RecurringFrequency.WEEKLY:
        return from_date + timedelta(days=7)
    elif frequency == RecurringFrequency.MONTHLY:
        return from_date + relativedelta(months=1)
    else:
        # Defensive fallback — should never be reached with valid enum values
        raise ValueError(f"Unsupported recurrence frequency: {frequency!r}")
