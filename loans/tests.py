from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from decimal import Decimal
from datetime import datetime, timedelta
from .models import Customer, Loan


class ApprovedLimitTest(APITestCase):
    def test_approved_limit_calculation(self):
        # Test case 1
        monthly_salary = 50000
        expected_limit = 1800000
        actual_limit = round(36 * monthly_salary, -5)
        self.assertEqual(actual_limit, expected_limit)

        # Test case 2
        monthly_salary = 55000
        expected_limit = 2000000  # Rounded to nearest lakh
        actual_limit = round(36 * monthly_salary, -5)
        self.assertEqual(actual_limit, expected_limit)


class RegisterAPITest(APITestCase):
    def setUp(self):
        self.url = reverse('register_customer')
        self.data = {
            'customer_id': 1,
            'first_name': 'John',
            'last_name': 'Doe',
            'age': 30,
            'monthly_salary': 75000,
            'phone_number': '1234567890'
        }

    def test_register_customer_success(self):
        response = self.client.post(self.url, self.data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        expected_limit = round(36 * self.data['monthly_salary'], -5)

        self.assertEqual(response.data['name'], 'John Doe')
        self.assertEqual(response.data['age'], self.data['age'])
        self.assertEqual(Decimal(response.data['monthly_salary']), Decimal('75000.00'))
        self.assertEqual(Decimal(response.data['approved_limit']), Decimal(expected_limit))
        self.assertEqual(response.data['phone_number'], self.data['phone_number'])


class CheckEligibilityAPITest(APITestCase):
    def setUp(self):
        self.url = reverse('check_eligibility')
        self.customer = Customer.objects.create(
            first_name='Alice',
            last_name='Smith',
            age=35,
            monthly_salary=100000,
            phone_number='9876543210',
            approved_limit=3600000,
            current_debt=0
        )

    def test_check_eligibility_success(self):
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 100000,
            'interest_rate': 14,
            'tenure': 12
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn('approval', response.data)
        self.assertIn('corrected_interest_rate', response.data)
        self.assertIn('monthly_installment', response.data)


class CreateLoanAPITest(APITestCase):
    def setUp(self):
        self.url = reverse('create_loan')
        self.customer = Customer.objects.create(
            first_name='Bob',
            last_name='Johnson',
            age=28,
            monthly_salary=80000,
            phone_number='1122334455',
            approved_limit=2900000,
            current_debt=0
        )

    def test_create_loan_success(self):
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 50000,
            'interest_rate': 16,
            'tenure': 6
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        if not response.data.get('loan_approved', True):
            print("Loan not approved:", response.data)

        self.assertTrue(response.data['loan_approved'])
        self.assertIn('monthly_installment', response.data)


class ViewLoanDetailAPITest(APITestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name='Eva',
            last_name='Williams',
            age=40,
            monthly_salary=120000,
            phone_number='9988776655',
            approved_limit=4000000,
            current_debt=0
        )
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=100000,
            interest_rate=10,
            tenure=12,
            monthly_repayment=8791.59,
            start_date=datetime.now().date(),
            end_date=datetime.now().date() + timedelta(days=12*30)
        )

    def test_view_loan_details(self):
        url = reverse('view_loan', args=[self.loan.loan_id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data['loan_id'], self.loan.loan_id)
        self.assertEqual(response.data['customer']['customer_id'], self.customer.customer_id)
        self.assertEqual(response.data['loan_amount'], '100000.00')
        self.assertEqual(response.data['interest_rate'], '10.00')


class ViewLoansByCustomerAPITest(APITestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name='George',
            last_name='Brown',
            age=45,
            monthly_salary=95000,
            phone_number='2233445566',
            approved_limit=3400000,
            current_debt=0
        )
        Loan.objects.create(
            customer=self.customer,
            loan_amount=150000,
            interest_rate=12,
            tenure=12,
            monthly_repayment=13367.45,
            start_date=datetime.now().date(),
            end_date=datetime.now().date() + timedelta(days=12*30)
        )
        Loan.objects.create(
            customer=self.customer,
            loan_amount=200000,
            interest_rate=14,
            tenure=24,
            monthly_repayment=9632.17,
            start_date=datetime.now().date(),
            end_date=datetime.now().date() + timedelta(days=24*30)
        )

    def test_view_loans_by_customer(self):
        url = reverse('view_loans_by_customer', args=[self.customer.customer_id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(len(response.data), 2)
        for loan in response.data:
            self.assertIn('loan_id', loan)
            self.assertIn('loan_amount', loan)
            self.assertIn('interest_rate', loan)
            self.assertIn('monthly_installment', loan)
            self.assertIn('repayments_left', loan)
