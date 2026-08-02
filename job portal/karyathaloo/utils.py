import hashlib
import uuid
from decimal import Decimal

def generate_tx_code():
    """Generates a unique transaction code."""
    return str(uuid.uuid4()).replace('-', '')

def generate_esewa_checksum(tx_code: str, amount: Decimal, scd: str) -> str:
    """
    Generates the MD5 checksum required by eSewa for payment initiation.
    The sequence is: txCode + amount + scd
    
    Args:
        tx_code: The unique transaction code (oid).
        amount: The payment amount (amt).
        scd: The merchant code (scd).
    
    Returns:
        The hex digest of the MD5 hash.
    """
    # Ensure amount is converted to a string format eSewa expects
    amount_str = str(amount.quantize(Decimal('0.00')))
    
    data_to_hash = f"{tx_code}{amount_str}{scd}"
    
    # Generate MD5 hash
    checksum = hashlib.md5(data_to_hash.encode('utf-8')).hexdigest()
    return checksum

import random
from django.core.mail import send_mail
from datetime import datetime, timedelta
from .models import EmailOTP

def send_otp(user):
    otp_code = str(random.randint(100000, 999999))  # 6-digit OTP
    expiry = datetime.now() + timedelta(minutes=10)  # valid for 10 mins

    # Save OTP
    EmailOTP.objects.create(user=user, otp=otp_code, expires_at=expiry)

    # Send email
    send_mail(
        subject='Your OTP for Karyathalo',
        message=f'Your OTP is {otp_code}. It will expire in 10 minutes.',
        from_email='karyathalo227@gmail.com',
        recipient_list=[user.email],
        fail_silently=False,
    )

import hmac
import hashlib
import base64

def generate_esewa_signature(amount, tx_uuid, product_code="EPAYTEST"):
    # Updated Sandbox Secret Key
    secret_key = "8gBm/:&EnhH.1/q" 
    
    # Ensure total_amount is a string with no hidden spaces
    # Example: "total_amount=100,transaction_uuid=ABC-123,product_code=EPAYTEST"
    message = f"total_amount={amount},transaction_uuid={tx_uuid},product_code={product_code}"
    
    key = bytes(secret_key, 'utf-8')
    message_bytes = bytes(message, 'utf-8')
    
    # Generate HMAC-SHA256
    hash_hmac = hmac.new(key, message_bytes, hashlib.sha256).digest()
    
    # Return as Base64 string
    return base64.b64encode(hash_hmac).decode("utf-8")

import requests

def verify_esewa_payment(tx_uuid, amount):
    url = "https://rc.esewa.com.np/api/epay/transaction/status/"
    
    payload = {
        "product_code": "EPAYTEST",
        "transaction_uuid": tx_uuid,
        "total_amount": amount
    }

    response = requests.post(url, json=payload, timeout=10)
    return response.json()

from .models import Notification

def send_application_status_notification(apply_obj):
    """
    Sends a notification to the student when a recruiter accepts or rejects their application
    """
    if apply_obj.status not in ['Accepted', 'Rejected']:
        return  # Only for accepted/rejected applications

    # Get company name safely
    company_name = (
    apply_obj.job.recruiter.company or  # Recruiter company
    apply_obj.job.company or            # Job company
    "Unknown Company"                   # Fallback
)


    job_title = apply_obj.job.title
    student_user = apply_obj.student.user

    # Create notification
    Notification.objects.create(
        user=student_user,
        company_name=company_name,
        message=f"Your application for '{job_title}' has been {apply_obj.status.upper()}."
    )

import re
from .models import Job
import openai
from django.conf import settings

if getattr(settings, "OPENAI_API_KEY", None):
    openai.api_key = settings.OPENAI_API_KEY
else:
    openai.api_key = None
    print("⚠️ OPENAI_API_KEY not set. OpenAI calls will fail.")


# ---------- Job Search ----------
def search_jobs(text):
    qs = Job.objects.all()
    text_lower = text.lower()

    if "pokhara" in text_lower:
        qs = qs.filter(location__icontains="pokhara")
    if "intern" in text_lower:
        qs = qs.filter(job_type__icontains="Internship")
    if "part" in text_lower:
        qs = qs.filter(job_type__icontains="Part Time")
    if "full" in text_lower:
        qs = qs.filter(job_type__icontains="Full Time")

    return qs[:5]

# ---------- Chatbot Response ----------
def chatbot_reply(user_text, history):
    user_text_lower = user_text.strip().lower()

    # 1️⃣ Handle greetings
    greetings = ["hi", "hello", "hey", "namaste", "good morning", "good evening"]
    if user_text_lower in greetings:
        return "👋 Hello! I can help you find jobs in Nepal. Try typing keywords like 'Full Time' or 'Pokhara'."

    # 2️⃣ Job keywords
    job_keywords = ["pokhara", "intern", "part", "full"]
    if any(keyword in user_text_lower for keyword in job_keywords):
        jobs = search_jobs(user_text_lower)
        if jobs.exists():
            reply = "📌 **Available Jobs:**\n\n"
            for job in jobs:
                reply += (
                    f"🔹 {job.title}\n"
                    f"🏢 {job.company}\n"
                    f"📍 {job.location}\n"
                    f"💼 {job.job_type}\n\n"
                )
            return reply

    # 3️⃣ OpenAI fallback
    if openai.api_key:
        messages = [{"role": "system", "content": "You are a helpful Nepali job assistant for Karyathalo."}]
        for h in history[-6:]:
            messages.append({"role": "user", "content": h["user"]})
            messages.append({"role": "assistant", "content": h["bot"]})
        messages.append({"role": "user", "content": user_text})

        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                temperature=0.6
            )
            return response.choices[0].message.content
        except Exception as e:
            print("OpenAI API error:", e)
            return "⚠️ Sorry, something went wrong while generating the response."

    # 4️⃣ If API key is missing
    return "⚠️ OpenAI API key is not set. Please contact the administrator."
