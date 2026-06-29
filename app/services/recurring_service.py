"""
app/services/recurring_service.py

Recurring expense service for SpendWise.

Business logic for:
  - Creating, reading, updating, deleting recurring schedules
  - Enabling / disabling schedules
  - Processing due recurring expenses (background-safe, no Celery)

Business rules:
  - One expense can have only one recurring configuration.
  - start_date required; end_date must be after start_date.
  - next_run_date defaults to start_date on creation.
  - Inactive schedules generate nothing.
  - Expired schedules (end_date < today) stop automatically.
  - After each execution: update last_run_date and compute new next_run_date.

Architecture: delegates all DB to recurring_repository and expense_repository.
"""
from __future__ import annotations

import uuid
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.recurring.schemas import (
    RecurringExpenseCreate,
    RecurringExpenseUpdate,
)
from app.exceptions.exceptions import (
    DuplicateRecurringException,
    NotFoundException,
    RecurringExpenseException,
)
from app.models.recurring_expense import RecurringExpense, RecurringFrequency
from app.repositories.expense_repository import expense_repository
from app.repositories.recurring_repository import recurring_repository


def _compute_next_run(from_date: date, frequency: RecurringFrequency) -> date:
    """Compute the next run date from a base date and frequency.

    Args:
        from_date:  Reference date.
        frequency:  DAILY, WEEKLY, MONTHLY, or YEARLY.

    Returns:
        Next run date.

    Raises:
        RecurringExpenseException: For unsupported frequency values.
    """
    if frequency == RecurringFrequency.DAILY:
        return from_date + timedelta(days=1)
    elif frequency == RecurringFrequency.WEEKLY:
        return from_date + timedelta(weeks=1)
    elif frequency == RecurringFrequency.MONTHLY:
        return from_date + relativedelta(months=1)
    elif frequency == RecurringFrequency.YEARLY:
        return from_date + relativedelta(years=1)
    else:
        raise RecurringExpenseException(
            message=f"Unsupported frequency: {frequency!r}",
            error_code="RECURRING_EXPENSE_ERROR",
        )


class RecurringExpenseService:
    """Service for recurring expense schedule management.

    Delegates all database operations to recurring_repository.
    """

    async def create(
        self,
        db: AsyncSession,
        data: RecurringExpenseCreate,
    ) -> RecurringExpense:
        """Create a new recurring schedule for an expense.

        Args:
            db:   Active async session.
            data: Validated RecurringExpenseCreate payload.

        Returns:
            The newly created RecurringExpense instance.

        Raises:
            NotFoundException:          If the expense does not exist.
            DuplicateRecurringException: If the expense already has a schedule.
        """
        # Verify expense exists
        expense = await expense_repository.get_by_id(db, data.expense_id)
        if expense is None:
            raise NotFoundException(f"Expense '{data.expense_id}' not found.")

        # Check for duplicate
        existing = await recurring_repository.get_by_expense_id(db, data.expense_id)
        if existing is not None:
            raise DuplicateRecurringException()

        rec = await recurring_repository.create(
            db,
            expense_id=data.expense_id,
            frequency=data.frequency,
            start_date=data.start_date,
            end_date=data.end_date,
            next_run_date=data.start_date,  # default next_run = start_date
            last_run_date=None,
            is_active=True,
        )
        logger.info(
            f"Recurring schedule created for expense {data.expense_id} "
            f"(frequency={data.frequency.value}, start={data.start_date})"
        )
        return rec

    async def get_by_id(
        self,
        db: AsyncSession,
        rec_id: uuid.UUID,
    ) -> RecurringExpense:
        """Retrieve a recurring schedule by UUID.

        Args:
            db:     Active async session.
            rec_id: UUID of the schedule.

        Returns:
            The RecurringExpense instance.

        Raises:
            NotFoundException: If not found.
        """
        rec = await recurring_repository.get_by_id(db, rec_id)
        if rec is None:
            raise NotFoundException(f"Recurring schedule '{rec_id}' not found.")
        return rec

    async def list_all(self, db: AsyncSession) -> list[RecurringExpense]:
        """Retrieve all recurring schedules.

        Args:
            db: Active async session.

        Returns:
            List of RecurringExpense records.
        """
        return await recurring_repository.list_all(db)

    async def update(
        self,
        db: AsyncSession,
        rec_id: uuid.UUID,
        data: RecurringExpenseUpdate,
    ) -> RecurringExpense:
        """Update a recurring schedule's fields.

        Args:
            db:     Active async session.
            rec_id: UUID of the schedule.
            data:   Validated RecurringExpenseUpdate payload.

        Returns:
            The updated RecurringExpense instance.

        Raises:
            NotFoundException: If not found.
        """
        rec = await self.get_by_id(db, rec_id)
        updates = data.model_dump(exclude_none=True)

        # If start_date changes and end_date is set, validate
        new_start = updates.get("start_date", rec.start_date)
        new_end = updates.get("end_date", rec.end_date)
        if new_end is not None and new_end <= new_start:
            raise RecurringExpenseException(
                message="end_date must be after start_date.",
                error_code="RECURRING_EXPENSE_ERROR",
            )

        if updates:
            rec = await recurring_repository.update(db, rec, **updates)
        return rec

    async def delete(
        self,
        db: AsyncSession,
        rec_id: uuid.UUID,
    ) -> None:
        """Delete a recurring schedule.

        Args:
            db:     Active async session.
            rec_id: UUID of the schedule.

        Raises:
            NotFoundException: If not found.
        """
        rec = await self.get_by_id(db, rec_id)
        await recurring_repository.delete(db, rec)

    async def enable(
        self,
        db: AsyncSession,
        rec_id: uuid.UUID,
    ) -> RecurringExpense:
        """Enable a paused recurring schedule.

        Args:
            db:     Active async session.
            rec_id: UUID of the schedule.

        Returns:
            The updated RecurringExpense.
        """
        rec = await self.get_by_id(db, rec_id)
        if rec.is_active:
            return rec  # already active — no-op
        return await recurring_repository.update(db, rec, is_active=True)

    async def disable(
        self,
        db: AsyncSession,
        rec_id: uuid.UUID,
    ) -> RecurringExpense:
        """Disable (pause) an active recurring schedule.

        Args:
            db:     Active async session.
            rec_id: UUID of the schedule.

        Returns:
            The updated RecurringExpense.
        """
        rec = await self.get_by_id(db, rec_id)
        if not rec.is_active:
            return rec  # already inactive — no-op
        return await recurring_repository.update(db, rec, is_active=False)

    async def process_due_recurring_expenses(
        self,
        db: AsyncSession,
        as_of: date | None = None,
    ) -> dict:
        """Process all recurring expenses that are due for execution.

        This method is scheduler-agnostic — it can be called by a cron job,
        a background task, a management endpoint, or a test.

        Flow for each due schedule:
          1. Load the template expense.
          2. Create a new expense by copying all fields.
          3. Apply budget + approval rules (delegates to expense_service).
          4. Update last_run_date and compute next_run_date.
          5. If end_date reached, disable the schedule.

        Args:
            db:    Active async session.
            as_of: Reference date (defaults to today).

        Returns:
            Dict with keys: processed (int), failed (int), skipped (int).
        """
        from datetime import date as date_type
        from app.models.expense import ExpenseStatus
        from app.services.budget_service import budget_service
        from app.services.approval_service import approval_service
        from decimal import Decimal

        today = as_of or date_type.today()
        due = await recurring_repository.get_due(db, today)

        processed = 0
        failed = 0
        skipped = 0

        for rec in due:
            try:
                template = await expense_repository.get_by_id(db, rec.expense_id)
                if template is None:
                    logger.warning(
                        f"Recurring {rec.id}: parent expense {rec.expense_id} not found — skipping"
                    )
                    skipped += 1
                    continue

                # Budget validation
                month = today.month
                year = today.year
                try:
                    await budget_service.validate_budget(
                        db,
                        user_id=template.user_id,
                        category_id=template.category_id,
                        month=month,
                        year=year,
                        amount=template.amount,
                    )
                except Exception as budget_err:
                    logger.warning(
                        f"Recurring {rec.id}: budget exceeded — {budget_err}; skipping"
                    )
                    skipped += 1
                    continue

                # Approval rule
                threshold = Decimal("5000.00")
                status = (
                    ExpenseStatus.PENDING_APPROVAL
                    if template.amount > threshold
                    else ExpenseStatus.COMPLETED
                )

                new_expense = await expense_repository.create(
                    db,
                    user_id=template.user_id,
                    category_id=template.category_id,
                    title=template.title,
                    description=template.description,
                    amount=template.amount,
                    expense_date=today,
                    payment_method=template.payment_method,
                    status=status,
                    tag=template.tag,
                    is_recurring=False,  # generated occurrence is not itself recurring
                )

                if status == ExpenseStatus.PENDING_APPROVAL:
                    await approval_service.create_approval(db, new_expense.id)
                else:
                    await budget_service.increment_spent(
                        db,
                        user_id=template.user_id,
                        category_id=template.category_id,
                        month=month,
                        year=year,
                        amount=template.amount,
                    )

                # Advance schedule
                next_run = _compute_next_run(rec.next_run_date, rec.frequency)
                update_kwargs: dict = {
                    "last_run_date": rec.next_run_date,
                    "next_run_date": next_run,
                }

                # Deactivate if end_date reached
                if rec.end_date is not None and next_run > rec.end_date:
                    update_kwargs["is_active"] = False
                    logger.info(f"Recurring {rec.id}: end_date reached — deactivating")

                await recurring_repository.update(db, rec, **update_kwargs)

                logger.info(
                    f"Recurring {rec.id}: generated expense {new_expense.id} "
                    f"for {today} (next_run={next_run})"
                )
                processed += 1

            except Exception as exc:
                logger.error(
                    f"Recurring {rec.id}: failed to process — {exc}",
                    exc_info=True,
                )
                failed += 1

        return {"processed": processed, "failed": failed, "skipped": skipped}


# Module-level singleton
recurring_service = RecurringExpenseService()
