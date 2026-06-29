# SPENDWISE ARCHITECTURE

Client
    ↓
API Router
    ↓
Service Layer
    ↓
Repository Layer
    ↓
Database

---

Router

- receives request
- validates data
- calls service

---

Service

- business rules
- approval logic
- analytics
- calculations

---

Repository

- ORM queries
- CRUD
- filtering

---

Database

PostgreSQL

---

Benefits:

- maintainable
- scalable
- testable
- clean