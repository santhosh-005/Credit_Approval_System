# Credit Approval System

This project is a backend system built with Django and Django Rest Framework for managing and processing credit approvals based on customer financial data and loan history.

The system supports:
- Customer registration with approved credit limits
- Loan eligibility checks based on credit score and existing liabilities
- Loan creation and tracking
- Viewing customer and loan details
- Background data ingestion using workers (Celery)

Data is ingested from Excel files and stored in a PostgreSQL database. The entire application is containerized using Docker and designed to run using Docker Compose.

---

> More details, setup instructions, and API docs will be added soon.
