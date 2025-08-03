from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from decimal import Decimal
from datetime import datetime, timedelta
from .models import Customer, Loan
from .serializers import *
import math

def calculate_credit_score(customer):
    loans = Loan.objects.filter(customer=customer)
    
    if not loans.exists():
        return 50  # Default score for new customers
    
    # Check if current loans exceed approved limit
    current_loans_sum = sum(loan.loan_amount for loan in loans)
    if current_loans_sum > customer.approved_limit:
        return 0
    
    # Calculate components
    total_loans = loans.count()
    loans_paid_on_time = sum(1 for loan in loans if loan.emis_paid_on_time >= loan.tenure)
    current_year_loans = loans.filter(start_date__year=datetime.now().year).count()
    
    # Simple scoring logic
    score = 50
    if total_loans > 0:
        score += (loans_paid_on_time / total_loans) * 30  # 30 points for payment history
    score -= min(total_loans * 5, 20)  # Reduce for too many loans
    score -= min(current_year_loans * 10, 20)  # Reduce for current year activity
    
    return max(0, min(100, score))

def calculate_monthly_installment(loan_amount, interest_rate, tenure):
    monthly_rate = interest_rate / (12 * 100)
    if monthly_rate == 0:
        return loan_amount / tenure
    
    emi = (loan_amount * monthly_rate * (1 + monthly_rate)**tenure) / ((1 + monthly_rate)**tenure - 1)
    return round(emi, 2)

@api_view(['POST'])
def register_customer(request):
    serializer = CustomerRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        
        # Calculate approved limit
        approved_limit = round(36 * data['monthly_salary'] / 100000) * 100000
        
        customer = Customer.objects.create(
            customer_id=data['customer_id'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            age=data['age'],
            phone_number=data['phone_number'],
            monthly_salary=data['monthly_salary'],
            approved_limit=approved_limit
        )
        
        response_serializer = CustomerResponseSerializer(customer)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def check_eligibility(request):
    serializer = LoanEligibilitySerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        customer = get_object_or_404(Customer, customer_id=data['customer_id'])
        
        credit_score = calculate_credit_score(customer)
        
        # Check EMI constraint
        current_emis = sum(loan.monthly_repayment for loan in customer.loans.all())
        monthly_installment = calculate_monthly_installment(
            data['loan_amount'], data['interest_rate'], data['tenure']
        )
        
        if (current_emis + monthly_installment) > (customer.monthly_salary * Decimal('0.5')):
            approval = False
            corrected_interest_rate = data['interest_rate']
        else:
            # Determine approval and interest rate
            if credit_score > 50:
                approval = True
                corrected_interest_rate = data['interest_rate']
            elif credit_score > 30:
                approval = True
                corrected_interest_rate = max(data['interest_rate'], Decimal('12'))
            elif credit_score > 10:
                approval = True
                corrected_interest_rate = max(data['interest_rate'], Decimal('16'))
            else:
                approval = False
                corrected_interest_rate = data['interest_rate']
        
        # Recalculate installment with corrected rate
        if corrected_interest_rate != data['interest_rate']:
            monthly_installment = calculate_monthly_installment(
                data['loan_amount'], corrected_interest_rate, data['tenure']
            )
        
        response_data = {
            'customer_id': data['customer_id'],
            'approval': approval,
            'interest_rate': data['interest_rate'],
            'corrected_interest_rate': corrected_interest_rate,
            'tenure': data['tenure'],
            'monthly_installment': monthly_installment
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def create_loan(request):
    serializer = LoanCreateSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        customer = get_object_or_404(Customer, customer_id=data['customer_id'])
        
        credit_score = calculate_credit_score(customer)
        monthly_installment = calculate_monthly_installment(
            data['loan_amount'], data['interest_rate'], data['tenure']
        )
        
        # Check eligibility
        current_emis = sum(loan.monthly_repayment for loan in customer.loans.all())
        
        if (current_emis + monthly_installment) > (customer.monthly_salary * Decimal('0.5')):
            message = "EMI exceeds 50% of monthly salary"
            loan_approved = False
            loan_id = None
        elif credit_score <= 10:
            message = "Credit score too low"
            loan_approved = False
            loan_id = None
        else:
            # Create loan
            loan = Loan.objects.create(
                customer=customer,
                loan_amount=data['loan_amount'],
                tenure=data['tenure'],
                interest_rate=data['interest_rate'],
                monthly_repayment=monthly_installment,
                start_date=datetime.now().date(),
                end_date=datetime.now().date() + timedelta(days=data['tenure']*30)
            )
            message = "Loan approved successfully"
            loan_approved = True
            loan_id = loan.loan_id
        
        response_data = {
            'loan_id': loan_id,
            'customer_id': data['customer_id'],
            'loan_approved': loan_approved,
            'message': message,
            'monthly_installment': monthly_installment
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def view_loan(request, loan_id):
    loan = get_object_or_404(Loan, loan_id=loan_id)
    serializer = LoanDetailSerializer(loan)
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    customer = get_object_or_404(Customer, customer_id=customer_id)
    loans = customer.loans.all()
    serializer = LoanListSerializer(loans, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)