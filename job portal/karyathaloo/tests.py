from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Recruiter, UserProfile, Job, Apply, PaymentEmployee
from decimal import Decimal
import uuid
from unittest.mock import patch, MagicMock
import base64
import json

class PaymentSystemTests(TestCase):
    def setUp(self):
        # Create test users
        self.client = Client()

        # Create recruiter user
        self.recruiter_user = User.objects.create_user(
            username='recruiter@test.com',
            email='recruiter@test.com',
            password='testpass123',
            first_name='Test',
            last_name='Recruiter'
        )

        # Create recruiter profile
        self.recruiter = Recruiter.objects.create(
            user=self.recruiter_user,
            mobile='1234567890',
            gender='Male',
            company='Test Company',
            type='recruiter',
            status='Accept'
        )

        # Create user profile
        self.user_profile = UserProfile.objects.create(
            user=self.recruiter_user,
            mobile='1234567890',
            gender='Male'
        )

        # Create job
        self.job = Job.objects.create(
            recruiter=self.recruiter,
            title='Test Job',
            company='Test Company',
            start_date='2024-01-01',
            end_date='2024-12-31',
            salary=50000.00,
            description='Test job description',
            experience='2 years',
            location='Test City',
            job_type='Full Time',
            work_mode='Online'
        )

        # Create application
        self.application = Apply.objects.create(
            job=self.job,
            student=self.user_profile,
            status='Accepted'
        )

    def test_initiate_payment_get(self):
        """Test GET request to initiate payment page"""
        self.client.login(username='recruiter@test.com', password='testpass123')
        response = self.client.get(reverse('initiate_payment'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'payments/payment_form.html')
        self.assertIn('accepted_apps', response.context)
        self.assertIn('payments', response.context)

    def test_initiate_payment_post_success(self):
        """Test successful POST request to initiate payment"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        data = {
            'apply_id': self.application.id,
            'amount': '1000.00'
        }

        response = self.client.post(reverse('initiate_payment'), data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'payments/payment_confirm.html')

        # Check if payment was created
        payment = PaymentEmployee.objects.filter(recruiter=self.recruiter).first()
        self.assertIsNotNone(payment)
        self.assertEqual(payment.amount, Decimal('1000.00'))
        self.assertEqual(payment.status, 'PENDING')

    def test_initiate_payment_duplicate_prevention(self):
        """Test that duplicate payments are prevented"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        # Create existing payment
        PaymentEmployee.objects.create(
            recruiter=self.recruiter,
            applied_user=self.application,
            employee_name='Test User',
            employee_username='testuser',
            job_title='Test Job',
            company_name='Test Company',
            amount=Decimal('1000.00'),
            transaction_uuid=uuid.uuid4()
        )

        data = {
            'apply_id': self.application.id,
            'amount': '1000.00'
        }

        response = self.client.post(reverse('initiate_payment'), data)
        self.assertEqual(response.status_code, 302)  # Redirect due to error

    @patch('karyathaloo.utils.requests.post')
    def test_payment_success_complete(self, mock_post):
        """Test successful payment completion"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        # Create payment
        tx_uuid = uuid.uuid4()
        payment = PaymentEmployee.objects.create(
            recruiter=self.recruiter,
            applied_user=self.application,
            employee_name='Test User',
            employee_username='testuser',
            job_title='Test Job',
            company_name='Test Company',
            amount=Decimal('1000.00'),
            transaction_uuid=tx_uuid,
            status='PENDING'
        )

        # Mock eSewa response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'transaction_uuid': str(tx_uuid),
            'status': 'COMPLETE',
            'total_amount': '1000.00',
            'product_code': 'EPAYTEST',
            'transaction_code': 'TX123456'
        }
        mock_post.return_value = mock_response

        # Create base64 encoded data
        data = {
            'transaction_uuid': str(tx_uuid),
            'status': 'COMPLETE',
            'total_amount': '1000.00',
            'product_code': 'EPAYTEST',
            'transaction_code': 'TX123456'
        }
        encoded_data = base64.b64encode(json.dumps(data).encode()).decode()

        response = self.client.get(reverse('payment_success'), {'data': encoded_data})
        self.assertEqual(response.status_code, 302)  # Redirect to payment_history

        # Refresh payment from database
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'COMPLETE')
        self.assertEqual(payment.transaction_code, 'TX123456')

    def test_payment_failure(self):
        """Test payment failure handling"""
        self.client.login(username='recruiter@test.com', password='testpass123')
        response = self.client.get(reverse('payment_failure'))
        self.assertEqual(response.status_code, 302)  # Redirect to initiate_payment

    def test_payment_history(self):
        """Test payment history view"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        # Create payment
        PaymentEmployee.objects.create(
            recruiter=self.recruiter,
            applied_user=self.application,
            employee_name='Test User',
            employee_username='testuser',
            job_title='Test Job',
            company_name='Test Company',
            amount=Decimal('1000.00'),
            transaction_uuid=uuid.uuid4(),
            status='COMPLETE'
        )

        response = self.client.get(reverse('payment_history'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'payments/payment_history.html')
        self.assertIn('payments', response.context)

    def test_delete_payment(self):
        """Test payment deletion"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        # Create payment
        payment = PaymentEmployee.objects.create(
            recruiter=self.recruiter,
            applied_user=self.application,
            employee_name='Test User',
            employee_username='testuser',
            job_title='Test Job',
            company_name='Test Company',
            amount=Decimal('1000.00'),
            transaction_uuid=uuid.uuid4(),
            status='PENDING'
        )

        response = self.client.get(reverse('delete_payment', args=[payment.id]))
        self.assertEqual(response.status_code, 302)  # Redirect to initiate_payment

        # Check if payment was deleted
        self.assertFalse(PaymentEmployee.objects.filter(id=payment.id).exists())

    def test_employee_payments_history(self):
        """Test employee payments history view"""
        self.client.login(username='recruiter@test.com', password='testpass123')

        # Create payment
        PaymentEmployee.objects.create(
            recruiter=self.recruiter,
            applied_user=self.application,
            employee_name='Test User',
            employee_username='testuser',
            job_title='Test Job',
            company_name='Test Company',
            amount=Decimal('1000.00'),
            transaction_uuid=uuid.uuid4(),
            status='COMPLETE'
        )

        response = self.client.get(reverse('employee_payments_history'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'employee/employee_payments_history.html')
        self.assertIn('payments', response.context)

class UtilityFunctionTests(TestCase):
    def test_generate_esewa_signature(self):
        """Test eSewa signature generation"""
        from .utils import generate_esewa_signature

        total_amount = Decimal('1000.00')
        transaction_uuid = uuid.uuid4()
        product_code = 'EPAYTEST'

        signature = generate_esewa_signature(total_amount, transaction_uuid, product_code)
        self.assertIsInstance(signature, str)
        self.assertTrue(len(signature) > 0)

    @patch('karyathaloo.utils.requests.post')
    def test_verify_esewa_payment(self, mock_post):
        """Test eSewa payment verification"""
        from .utils import verify_esewa_payment

        tx_uuid = uuid.uuid4()
        amount = Decimal('1000.00')

        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'status': 'success',
            'transaction_uuid': str(tx_uuid)
        }
        mock_post.return_value = mock_response

        result = verify_esewa_payment(str(tx_uuid), str(amount))
        self.assertEqual(result, {'status': 'success', 'transaction_uuid': str(tx_uuid)})
