# REQUEST FLOW

User sends:

POST /expenses

↓

Expense Router

↓

Expense Service

↓

Budget Validation

↓

Approval Validation

↓

Expense Repository

↓

Database

↓

Service calculates response

↓

Router returns response

↓

User receives JSON.

------------------------------------------------

Example:

Expense amount = 7000

↓

Service detects amount > 5000

↓

Create expense.

↓

Create approval record.

↓

Expense status:

PENDING_APPROVAL

↓

Return:

{
    "message": "Expense submitted for approval."
}