"""
app/utils/csv_utils.py

CSV generation utilities for SpendWise report export.

Generates a streaming CSV response from a list of Expense records.
Uses stdlib csv module to avoid heavy dependencies at generation time.
"""
from __future__ import annotations

import csv
import io
from typing import Generator

from app.models.expense import Expense


def generate_csv_stream(expenses: list[Expense]) -> Generator[str, None, None]:
    """Generate CSV content from a list of Expense records as a streaming generator.

    Each call yields one chunk of CSV text: first the header row, then one
    data row per expense. Designed for use with FastAPI's StreamingResponse.

    Fields exported:
      id, title, amount, expense_date, category_id, user_id,
      payment_method, status, tag, is_recurring, created_at

    Args:
        expenses: List of Expense ORM instances to export.

    Yields:
        String chunks of CSV content (header row + data rows).
    """
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "id",
            "title",
            "amount",
            "expense_date",
            "category_id",
            "user_id",
            "payment_method",
            "status",
            "tag",
            "is_recurring",
            "created_at",
        ],
        lineterminator="\n",
    )

    # Write header
    writer.writeheader()
    yield output.getvalue()
    output.seek(0)
    output.truncate()

    # Write one row per expense
    for expense in expenses:
        writer.writerow(
            {
                "id": str(expense.id),
                "title": expense.title,
                "amount": str(expense.amount),
                "expense_date": expense.expense_date.isoformat(),
                "category_id": str(expense.category_id),
                "user_id": str(expense.user_id),
                "payment_method": expense.payment_method or "",
                "status": expense.status.value,
                "tag": expense.tag or "",
                "is_recurring": expense.is_recurring,
                "created_at": expense.created_at.isoformat(),
            }
        )
        yield output.getvalue()
        output.seek(0)
        output.truncate()
