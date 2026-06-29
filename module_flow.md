# AUTH FLOW

Register
↓
Hash password
↓
Store user
↓
Return token

--------------------------------

Login
↓
Validate password
↓
Generate JWT
↓
Store login history
↓
Return tokens

--------------------------------

# EXPENSE FLOW

Create expense
↓
Validate budget
↓
Validate amount
↓
If amount > 5000
↓
Create approval
↓
Save expense

--------------------------------

# APPROVAL FLOW

Manager approves
↓
Update approval
↓
Update expense status

--------------------------------

# REPORT FLOW

Request report
↓
Apply filters
↓
Calculate totals
↓
Generate analytics
↓
Return response

--------------------------------

# CSV FLOW

Request export
↓
Apply filters
↓
Generate CSV
↓
StreamingResponse
↓
Download file