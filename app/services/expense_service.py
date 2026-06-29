"""
app/services/expense_service.py

Expense service for SpendWise.

Orchestrates all expense business logic:
  1. Budget validation (BudgetExceededException if over limit)
  2. Approval rule  (amount > 5000 → PENDING_APPROVAL + approval record)
  3. Recurring schedule creation (if is_recurring=True)
  4. Budget spent_amount update after successful persistence

Business rules (from mind.md / design.md):
  - amount > 5000  → status=PENDING_APPROVAL, create Approval record
  - amount ≤ 5000  → status=COMPLETED
  - Budget: spent_amount + amount > monthly_limit → raise BudgetExceededException
  - Recurring: create RecurringExpense with next_run_date computed by date_utils

Architecture: Delegates all DB operations to expense_repository, budget_service,
              approval_service, and (for recurring) the DB session directly via
              a RecurringExpense model instance via expense_repository.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.expenses.schemas import ExpenseCreate, ExpenseFilters, ExpenseUpdate
from app.exceptions.exceptions import ForbiddenException, NotFoundException
from app.models.expense import Expense, ExpenseStatus
from app.models.recurring_expense import RecurringExpense
from app.models.user import User, UserRole
from app.repositories.approval_repository import approval_repository
from app.repositories.expense_repository import expense_repository
from app.schemas.common import PaginatedResponse
from app.services.approval_service import approval_service
from app.services.budget_service import budget_service
from app.utils.date_utils import compute_next_run_date
from app.utils.pagination import paginate


class ExpenseService:
    """Service for expense management and orchestration.

    Coordinates budget validation, approval rules, and recurring schedules.
    All DB operations are delegated to repository layer.
    """

    async def create_expense(
        self,
        db: AsyncSession,
        user: User,
        data: ExpenseCreate,
    ) -> Expense:
        """Create a new expense with full business rule processing.

        Flow:
          1. Validate budget (raises BudgetExceededException if exceeded).
          2. Determine status: PENDING_APPROVAL if amount > 5000, else COMPLETED.
          3. Persist the expense.
          4. If PENDING_APPROVAL: create an Approval record.
          5. If COMPLETED and budget exists: increment spent_amount.
          6. If is_recurring: create RecurringExpense schedule.

        Args:
            db:   The active async database session.
            user: The authenticated user creating the expense.
            data: The validated ExpenseCreate payload.

        Returns:
            The newly created Expense ORM instance.

        Raises:
            BudgetExceededException: If the expense would exceed the monthly budget.
        """
        # Step 1: Budget validation (raises BudgetExceededException if over limit)
        month = data.expense_date.month
        year = data.expense_date.year
        await budget_service.validate_budget(
            db,
            user_id=user.id,
            category_id=data.category_id,
            month=month,
            year=year,
            amount=data.amount,
        )

        # Step 2: Determine approval status
        threshold = Decimal("5000.00")
        status = (
            ExpenseStatus.PENDING_APPROVAL
            if data.amount > threshold
            else ExpenseStatus.COMPLETED
        )

        # Step 3: Persist expense
        expense = await expense_repository.create(
            db,
            user_id=user.id,
            category_id=data.category_id,
            title=data.title,
            description=data.description,
            amount=data.amount,
            expense_date=data.expense_date,
            payment_method=data.payment_method,
            status=status,
            tag=data.tag,
            is_recurring=data.is_recurring,
        )

        # Step 4: Create approval record if needed
        if status == ExpenseStatus.PENDING_APPROVAL:
            await approval_service.create_approval(db, expense.id)

        # Step 5: Update budget if COMPLETED
        if status == ExpenseStatus.COMPLETED:
            await budget_service.increment_spent(
                db,
                user_id=user.id,
                category_id=data.category_id,
                month=month,
                year=year,
                amount=data.amount,
            )

        # Step 6: Create recurring schedule if requested
        if data.is_recurring and data.frequency:
            next_run = compute_next_run_date(data.expense_date, data.frequency)
            recurring = RecurringExpense(
                expense_id=expense.id,
                frequency=data.frequency,
                next_run_date=next_run,
            )
            db.add(recurring)
            await db.flush()

        return expense

    async def get_expenses(
        self,
        db: AsyncSession,
        user: User,
        filters: ExpenseFilters,
    ) -> PaginatedResponse:
        """Retrieve a paginated, filtered list of expenses.

        USER role: sees only their own expenses.
        MANAGER/ADMIN role: sees all users' expenses.

        Args:
            db:      The active async database session.
            user:    The authenticated user.
            filters: Filter/pagination/sort parameters.

        Returns:
            A PaginatedResponse containing the matching expenses.
        """
        user_id = None if user.role in (UserRole.MANAGER, UserRole.ADMIN) else user.id
        expenses, total = await expense_repository.list_with_filters(
            db, filters, user_id=user_id
        )
        return PaginatedResponse(
            items=expenses,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
        )

    async def get_expense(
        self,
        db: AsyncSession,
        user: User,
        expense_id: uuid.UUID,
    ) -> Expense:
        """Retrieve a single expense with access control.

        USER role: can only access their own expenses.
        MANAGER/ADMIN role: can access any expense.

        Args:
            db:         The active async database session.
            user:       The authenticated user.
            expense_id: The UUID of the expense to retrieve.

        Returns:
            The Expense ORM instance.

        Raises:
            NotFoundException: If the expense doesn't exist or is inaccessible.
        """
        expense = await expense_repository.get_by_id(db, expense_id)
        if expense is None:
            raise NotFoundException(f"Expense '{expense_id}' not found.")
        if user.role == UserRole.USER and expense.user_id != user.id:
            raise NotFoundException(f"Expense '{expense_id}' not found.")
        return expense

    async def update_expense(
        self,
        db: AsyncSession,
        user: User,
        expense_id: uuid.UUID,
        data: ExpenseUpdate,
    ) -> Expense:
        """Update an expense, re-running budget and approval rules if amount changes.

        Args:
            db:         The active async database session.
            user:       The authenticated user (must be owner).
            expense_id: The UUID of the expense to update.
            data:       The validated ExpenseUpdate payload.

        Returns:
            The updated Expense ORM instance.

        Raises:
            NotFoundException: If expense not found or not owned by user.
            BudgetExceededException: If updated amount exceeds budget.
        """
        expense = await expense_repository.get_by_id(db, expense_id)
        if expense is None or expense.user_id != user.id:
            raise NotFoundException(f"Expense '{expense_id}' not found.")

        updates = data.model_dump(exclude_none=True)

        # Re-run budget + approval logic if amount is being changed
        new_amount = updates.get("amount")
        if new_amount is not None and new_amount != expense.amount:
            expense_date = updates.get("expense_date", expense.expense_date)
            month = expense_date.month
            year = expense_date.year

            # Re-validate budget with the new amount
            await budget_service.validate_budget(
                db,
                user_id=user.id,
                category_id=expense.category_id,
                month=month,
                year=year,
                amount=new_amount,
            )

            # Re-apply approval rule
            threshold = Decimal("5000.00")
            new_status = (
                ExpenseStatus.PENDING_APPROVAL
                if new_amount > threshold
                else ExpenseStatus.COMPLETED
            )
            updates["status"] = new_status

            # Create approval if newly crossing threshold and no existing approval
            if new_status == ExpenseStatus.PENDING_APPROVAL:
                existing_approval = await approval_repository.get_by_expense_id(
                    db, expense.id
                )
                if existing_approval is None:
                    await approval_service.create_approval(db, expense.id)

        if updates:
            expense = await expense_repository.update(db, expense, **updates)
        return expense

    async def delete_expense(
        self,
        db: AsyncSession,
        user: User,
        expense_id: uuid.UUID,
    ) -> None:
        """Permanently delete an expense (owner or ADMIN only).

        Args:
            db:         The active async database session.
            user:       The authenticated user.
            expense_id: The UUID of the expense to delete.

        Raises:
            NotFoundException: If expense not found.
            ForbiddenException: If user is not the owner and not ADMIN.
        """
        expense = await expense_repository.get_by_id(db, expense_id)
        if expense is None:
            raise NotFoundException(f"Expense '{expense_id}' not found.")
        if user.role != UserRole.ADMIN and expense.user_id != user.id:
            raise ForbiddenException("You do not have permission to delete this expense.")
        await expense_repository.delete(db, expense)


# Module-level singleton
expense_service = ExpenseService()
