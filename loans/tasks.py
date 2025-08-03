from celery import shared_task, chain
import pandas as pd
from .models import Customer, Loan
from decimal import Decimal

@shared_task
def ingest_customers_task():
    """Background task to ingest customers"""
    try:
        df = pd.read_excel('data/customer_data.xlsx')
        customers_created = 0
        
        for _, row in df.iterrows():
            try:
                customer, created = Customer.objects.get_or_create(
                    customer_id=row['Customer ID'],
                    defaults={
                        'first_name': row['First Name'],
                        'last_name': row['Last Name'],
                        'age': int(row['Age']),
                        'phone_number': str(row['Phone Number']),
                        'monthly_salary': Decimal(str(row['Monthly Salary'])),
                        'approved_limit': Decimal(str(row['Approved Limit'])),
                        'current_debt': Decimal('0')
                    }
                )
                if created:
                    customers_created += 1
            except Exception:
                continue
        
        return f"Created {customers_created} customers"
    except Exception as e:
        return f"Error: {str(e)}"

@shared_task  
def ingest_loans_task(previous_result=None):
    """Background task to ingest loans"""
    try:
        df = pd.read_excel('data/loan_data.xlsx')
        loans_created = 0
        
        for _, row in df.iterrows():
            try:
                customer_id = row['Customer ID'] if 'Customer ID' in row else row['Customer']
                customer = Customer.objects.get(customer_id=customer_id)
                
                start_date = pd.to_datetime(row['Date of Approval']).date()
                end_date = pd.to_datetime(row['End Date']).date()
                
                loan, created = Loan.objects.get_or_create(
                    loan_id=row['Loan ID'],
                    defaults={
                        'customer': customer,
                        'loan_amount': Decimal(str(row['Loan Amount'])),
                        'tenure': int(row['Tenure']),
                        'interest_rate': Decimal(str(row['Interest Rate'])),
                        'monthly_repayment': Decimal(str(row['Monthly payment'])),
                        'emis_paid_on_time': int(row['EMIs paid on Time']),
                        'start_date': start_date,
                        'end_date': end_date,
                    }
                )
                if created:
                    loans_created += 1
                    
            except Customer.DoesNotExist:
                continue
            except Exception:
                continue
        
        return f"Created {loans_created} loans"
    except Exception as e:
        return f"Error: {str(e)}"

@shared_task
def ingest_all_data():
    """Orchestrator task that chains customer and loan ingestion"""
    # This will run customers first, then loans
    workflow = chain(
        ingest_customers_task.s(),
        ingest_loans_task.s()
    )
    return workflow.apply_async()