from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.utils.timezone import localtime


@receiver(user_logged_in)
def send_login_email(sender, request, user, **kwargs):
    # Convert UTC → Nepal time
    login_time = localtime(timezone.now())

    subject = "New Login Alert - Karyathalo"

    message = f"""
Hello {user.first_name or user.username},

Your account was just logged in successfully.

📅 Date & Time (Nepal): {login_time.strftime('%Y-%m-%d %I:%M %p')}
🌐 IP Address: {get_client_ip(request)}

If this was not you, please change your password immediately.

Regards,
Karyathalo Security Team
"""

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')




from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Apply, Notification

@receiver(pre_save, sender=Apply)
def capture_old_status(sender, instance, **kwargs):
    """Store the previous status to detect changes"""
    if instance.pk:
        try:
            instance._previous_status = Apply.objects.get(pk=instance.pk).status
        except Apply.DoesNotExist:
            instance._previous_status = None

@receiver(post_save, sender=Apply)
def create_job_status_notification(sender, instance, created, **kwargs):
    """Create one notification per status change"""
    if not created:
        old_status = getattr(instance, '_previous_status', None)
        new_status = instance.status

        if old_status != new_status:
            company_name = instance.job.company or instance.job.recruiter.company or "Company"

            Notification.objects.create(
                user=instance.student.user,  # must be a User instance
                company_name=company_name,
                message=f"Your application for '{instance.job.title}' is now {new_status}."
            )