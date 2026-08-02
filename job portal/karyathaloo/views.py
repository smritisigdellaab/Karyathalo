from django.shortcuts import render

# Create your views here.

# Job posting fee constant
JOB_POST_FEE = 500  # Example fee in NPR
from django.shortcuts import render, redirect, get_object_or_404
from .models import*
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from datetime import datetime
import pytz
from datetime import date




from django.shortcuts import render, redirect
from .models import EmailOTP
from django.contrib import messages

"""def verify_signup_otp(request, user_id):
    if request.method == "POST":
        otp_entered = request.POST.get('otp')
        try:
            otp_record = EmailOTP.objects.filter(user_id=user_id).latest('created_at')
            if otp_record.is_valid() and otp_record.otp == otp_entered:
                # OTP correct, log in user
                from django.contrib.auth import login
                login(request, otp_record.user)
                messages.success(request, "Login successful!")
                return redirect('dashboard')
            else:
                messages.error(request, "Invalid or expired OTP!")
        except EmailOTP.DoesNotExist:
            messages.error(request, "OTP not found! Please request a new one.")
    
    return render(request, 'verify_otp.html')"""

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from .models import EmailOTP
def otp_verify(request):
    email = request.session.get("otp_email")

    if not email:
        messages.error(request, "Session expired. Signup again.")
        return redirect("user_signup")

    user = User.objects.get(username=email)
    otp_obj = EmailOTP.objects.get(user=user)

    if request.method == "POST":
        otp_input = request.POST.get("otp")

        if not otp_obj.is_valid():
            messages.error(request, "OTP expired")
            return redirect("user_signup")

        if otp_obj.otp == otp_input:
            otp_obj.verified = True
            otp_obj.save()

            user.is_active = True
            user.save()

            request.session.pop("otp_email")
            messages.success(request, "Email verified. Please login.")
            return redirect("user_login")

        messages.error(request, "Incorrect OTP")

    return render(request, "otp_verify.html")


import random
from datetime import timedelta
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import EmailOTP


def user_forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = User.objects.get(username=email)

            otp = str(random.randint(100000, 999999))

            EmailOTP.objects.update_or_create(
                user=user,
                defaults={
                    "otp": otp,
                    "verified": False,
                    "expires_at": timezone.now() + timedelta(minutes=5)
                }
            )

            send_mail(
                "Karyathalo Password Reset OTP",
                f"Your OTP is {otp}. It expires in 5 minutes.",
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False,
            )

            request.session["reset_email"] = email
            messages.success(request, "OTP sent to your email.")
            return redirect("user_reset_otp_verify")

        except User.DoesNotExist:
            messages.error(request, "Email not registered.")

    return render(request, "user_forgot_password.html")



def user_reset_otp_verify(request):
    email = request.session.get("reset_email")

    if not email:
        messages.error(request, "Session expired. Try again.")
        return redirect("user_forgot_password")

    user = User.objects.get(username=email)
    otp_obj = EmailOTP.objects.get(user=user)

    if request.method == "POST":
        otp_input = request.POST.get("otp")

        if not otp_obj.is_valid():
            messages.error(request, "OTP expired.")
            return redirect("user_forgot_password")

        if otp_obj.otp == otp_input:
            otp_obj.verified = True
            otp_obj.save()
            return redirect("user_set_new_password")

        messages.error(request, "Invalid OTP.")

    return render(request, "user_reset_otp_verify.html")

def user_set_new_password(request):
    email = request.session.get("reset_email")

    if not email:
        messages.error(request, "Session expired.")
        return redirect("user_login")

    user = User.objects.get(username=email)
    otp_obj = EmailOTP.objects.get(user=user)

    if not otp_obj.verified:
        messages.error(request, "OTP verification required.")
        return redirect("user_forgot_password")

    if request.method == "POST":
        p1 = request.POST.get("password1")
        p2 = request.POST.get("password2")

        if p1 != p2:
            messages.error(request, "Passwords do not match.")
        elif len(p1) < 6:
            messages.error(request, "Password must be at least 6 characters.")
        else:
            user.set_password(p1)
            user.save()

            otp_obj.delete()
            request.session.pop("reset_email", None)

            messages.success(request, "Password reset successful. Login now.")
            return redirect("user_login")

    return render(request, "user_set_new_password.html")


def index(request):
    return render(request,'index.html')



def admin_login(request):
    error = ""
    if request.method == "POST":
        u = request.POST.get("uname")   # safer than ['uname']
        p = request.POST.get("pwd")     # safer than ['pwd']

        user = authenticate(username=u, password=p)
        if user is not None:   # check if user exists
            if user.is_staff:  # only allow staff/admin
                login(request, user)  # start session
                error = "No"   # success
            else:
                error = "yes"  # not staff
        else:
            error = "yes"      # invalid credentials

    d = {'error': error}
    return render(request, "admin_login.html", d)

"""from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib import messages
def user_login(request):
    if request.method == "POST":
        u = request.POST['uname']
        p = request.POST['pwd']

        user = authenticate(username=u, password=p)

        if user:
            if not user.is_active:
                messages.error(request, "Please verify your email first.")
                return redirect("user_login")

            login(request, user)
            return redirect("user_home")

        messages.error(request, "Invalid credentials")

    return render(request, "user_login.html")"""
from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib import messages

def user_login(request):
    if request.method == "POST":
        username = request.POST.get('uname')
        password = request.POST.get('pwd')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, "Please verify your email first.")
                return redirect('user_login')

            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name}!")
            return redirect('user_home')  # Make sure 'user_home' exists in urls.py

        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "user_login.html")






"""def recruiter_login(request):
    error=""
    if request.method=="POST":
        u=request.POST['uname'];
        p=request.POST['pwd'];
        user=authenticate(username=u,password=p)
        if user:
            try:
                user1= Recruiter.objects.get(user=user)
                if user1.type=="recruiter" and user1.status!="pending":
                    login(request,user)
                    error="No"
                else:
                    error="Not"  
            except:
                error="yes"    
        else:
            error="yes"
    d={'error':error}       
   
    return render(request,'recruiter_login.html',d)"""




def recruiter_login(request):
    error = ""
    if request.method == "POST":
        u = request.POST['uname']
        p = request.POST['pwd']

        user = authenticate(username=u, password=p)

        if user:
            try:
                recruiter = Recruiter.objects.get(user=user)
                
                if recruiter.type == "recruiter":
                    if recruiter.status == "Accept":
                        login(request, user)
                        return redirect('recruiter_home')
                    elif recruiter.status == "Pending":
                        error = "Your account is still pending approval by admin."
                    elif recruiter.status == "Reject":
                        error = "Your account has been rejected by admin."
                    else:
                        error = "Invalid account status. Contact admin."
                else:
                    error = "You are not a recruiter."
            except Recruiter.DoesNotExist:
                error = "Recruiter profile not found."
        else:
            error = "Invalid username or password."

    d = {'error': error}
    return render(request, 'recruiter_login.html', d)


# views.py
import random
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.conf import settings
from .models import PasswordResetOTP, Recruiter

def recruiter_forgot_password(request):
    error = ""

    if request.method == "POST":
        email = request.POST.get('email')

        try:
            user = User.objects.get(username=email)
            recruiter = Recruiter.objects.get(user=user, type="recruiter")

            otp = random.randint(100000, 999999)

            PasswordResetOTP.objects.update_or_create(
                email=email,
                defaults={'otp': otp}
            )

            send_mail(
                "Karyathalo Password Reset OTP",
                f"Your OTP is {otp}",
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False,
            )

            request.session['reset_email'] = email
            return redirect('recruiter_verify_otp')

        except User.DoesNotExist:
            error = "Email not registered."
        except Recruiter.DoesNotExist:
            error = "Not a recruiter account."

    return render(request, 'recruiter_forgot_password.html', {'error': error})

#recruiter set new password 
from django.contrib.auth.hashers import make_password

def recruiter_set_new_password(request):
    error = ""
    email = request.session.get('reset_email')

    if not email:
        return redirect('recruiter_login')

    if request.method == "POST":
        p1 = request.POST.get('password1')
        p2 = request.POST.get('password2')

        if p1 != p2:
            error = "Passwords do not match"
        elif len(p1) < 6:
            error = "Password must be at least 6 characters"
        else:
            user = User.objects.get(username=email)
            user.set_password(p1)
            user.save()

            PasswordResetOTP.objects.filter(email=email).delete()
            del request.session['reset_email']

            return redirect('recruiter_login')

    return render(request, 'recruiter_set_new_password.html', {'error': error})
# recruiter opt verification for set password 
def recruiter_verify_otp(request):
    error = ""
    email = request.session.get('reset_email')

    if not email:
        return redirect('recruiter_login')

    if request.method == "POST":
        entered_otp = request.POST.get('otp')

        try:
            otp_obj = PasswordResetOTP.objects.get(email=email)

            if otp_obj.otp == entered_otp:
                return redirect('recruiter_set_new_password')
            else:
                error = "Invalid OTP"

        except PasswordResetOTP.DoesNotExist:
            error = "OTP expired"

    return render(request, 'recruiter_verify_otp.html', {'error': error})



from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from .models import UserProfile, EmailOTP
import re, random
from django.core.mail import send_mail
from django.conf import settings

def user_signup(request):
    if request.method == 'POST':
        fname = request.POST.get('fname')
        lname = request.POST.get('lname')
        email = request.POST.get('email')
        contact = request.POST.get('contact')
        password = request.POST.get('pwd')
        confirm_password = request.POST.get('cpwd')
        gender = request.POST.get('gender')
        image = request.FILES.get('image')

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return render(request, "user_signup.html")

        if User.objects.filter(username=email).exists():
            messages.error(request, "Email already registered")
            return render(request, "user_signup.html")

        # Create inactive user
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=fname,
            last_name=lname,
            is_active=False
        )

        UserProfile.objects.create(
            user=user,
            mobile=contact,
            gender=gender,
            image=image
        )

        otp = str(random.randint(100000, 999999))

        EmailOTP.objects.create(
            user=user,
            otp=otp
        )

        send_mail(
            "Your OTP Verification",
            f"Your OTP is {otp}. Valid for 5 minutes.",
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False
        )

        request.session['otp_email'] = email
        return redirect("otp_verify")

    return render(request, "user_signup.html")

def user_home(request):
    if not request.user.is_authenticated:
        return redirect('user_login')
        
    user = request.user

    try:
        juser = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        # handle the case where profile doesn't exist
        return redirect('user_signup')

    error = ""

    if request.method == 'POST':
        f = request.POST['fname']
        l = request.POST['lname']
        c = request.POST['contact']
        g = request.POST['gender']

        # Update User model
        juser.user.first_name = f
        juser.user.last_name = l
        juser.user.save()  # Save User object

        # Update UserProfile model
        juser.mobile = c
        juser.gender = g   

        if 'image' in request.FILES:
            juser.image = request.FILES['image']

        try:
            juser.save()
            error = "No"
        except:
            error = "yes"

    return render(request, 'user_home.html', {'juser': juser, 'error': error})


def admin_home(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    return render(request, 'admin_home.html', {"user": request.user})

def recruiter_home(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')
    return render(request,'recruiter_home.html', {'recruiters': recruiters})





def Logout(request):
    logout(request)
    return redirect('index')
    
from django.shortcuts import render
from django.contrib.auth.models import User
from .models import Recruiter  # Assuming this is your recruiter profile model

def recruiter_signup(request):
    error = ""

    if request.method == 'POST':
        f = request.POST.get('fname', '').strip()
        l = request.POST.get('lname', '').strip()
        e = request.POST.get('email', '').strip()
        p = request.POST.get('pwd', '')
        cp = request.POST.get('cpwd', '')
        con = request.POST.get('company', '').strip()
        g = request.POST.get('gender', '').strip()
        c = request.POST.get('contact', '').strip()
        i = request.FILES.get('image')  # optional

        # 1️⃣ Check password match
        if p != cp:
            error = "password_mismatch"

        # 2️⃣ Check if email already exists
        elif User.objects.filter(username=e).exists():
            error = "email_exists"

        # 3️⃣ Check if gender selected
        elif not g:
            error = "gender_missing"

        else:
            try:
                # Create User
                user = User.objects.create_user(
                    username=e,
                    first_name=f,
                    last_name=l,
                    password=p,
                    email=e
                )

                # Create Recruiter profile
                Recruiter.objects.create(
                    user=user,
                    mobile=c,
                    image=i,
                    gender=g,
                    company=con,
                    type="recruiter",
                    status="pending"
                )

                error = "No"  # success
            except Exception as ex:
                print("Error in recruiter_signup:", ex)
                error = "yes"

    return render(request, 'recruiter_signup.html', {'error': error})




"""def recruiter_home(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')

    user = request.user
    recruiter = Recruiter.objects.get(user=user)
    error = ""

    if request.method == 'POST':
        f = request.POST['fname']
        l = request.POST['lname']
        c = request.POST['contact']
        g = request.POST['gender']

        # Update related User model
        recruiter.user.first_name = f
        recruiter.user.last_name = l
        recruiter.user.save()  # important: save the User object

        # Update Recruiter model
        recruiter.mobile = c
        recruiter.gender = g   

        if 'image' in request.FILES:
            recruiter.image = request.FILES['image']

        try:
            recruiter.save()
            error = "No"
        except:
            error = "yes"

    d = {'recruiter': recruiter, 'error': error}
    return render(request, 'recruiter_home.html', d)"""

from django.shortcuts import render, redirect
from .models import Recruiter, Apply

def recruiter_home(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')

    user = request.user
    recruiter = Recruiter.objects.get(user=user)
    error = ""

    # ✅ Total successful recruitments
    total_recruitments = Apply.objects.filter(
        job__recruiter=recruiter,
        status='Accepted'
    ).count()

    if request.method == 'POST':
        f = request.POST.get('fname')
        l = request.POST.get('lname')
        c = request.POST.get('contact')
        g = request.POST.get('gender')
        d = request.POST.get('description')  # ✅ NEW

        # Update User model
        recruiter.user.first_name = f
        recruiter.user.last_name = l
        recruiter.user.save()

        # Update Recruiter model
        recruiter.mobile = c
        recruiter.gender = g
        recruiter.description = d  # ✅ SAVE DESCRIPTION

        if 'image' in request.FILES:
            recruiter.image = request.FILES['image']

        try:
            recruiter.save()
            error = "No"
        except:
            error = "yes"

    context = {
        'recruiter': recruiter,
        'error': error,
        'total_recruitments': total_recruitments,
    }

    return render(request, 'recruiter_home.html', context)



from django.shortcuts import render, redirect
from .models import UserProfile, Apply

def view_user(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    # All registered users
    all_users = UserProfile.objects.select_related('user').all()
    
    # All applications ordered by student
    all_applications = Apply.objects.select_related('student__user','job').order_by('student', 'apply_date')
    
    # Aggregate applications per student and store application id per job
    applicant_dict = {}
    for app in all_applications:
        student_id = app.student.id
        job_info = {
            'title': app.job.title,
            'job_type': app.job.job_type,
            'application_id': app.id  # store application id for delete button
        }
        if student_id not in applicant_dict:
            applicant_dict[student_id] = {
                'student': app.student,
                'jobs': [job_info]
            }
        else:
            applicant_dict[student_id]['jobs'].append(job_info)
    
    unique_applicants = list(applicant_dict.values())
    
    context = {
        'all_users': all_users,
        'job_applicants': unique_applicants
    }
    
    return render(request, 'view_user.html', context)





from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Apply

def delete_application(request, application_id):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    # Fetch the application object or return 404 if not found
    application = get_object_or_404(Apply, id=application_id)
    
    # Optional: You can store info for messages
    applicant_name = f"{application.student.user.first_name} {application.student.user.last_name}"
    job_title = application.job.title
    
    # Delete the application
    application.delete()
    
    # Show a success message (optional)
    messages.success(request, f"Application of {applicant_name} for '{job_title}' has been deleted successfully.")
    
    # Redirect back to the view user page
    return redirect('view_user')




def delete_user(request, pid):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    # Get the UserProfile object
    profile = get_object_or_404(UserProfile, id=pid)

    # Delete the linked User (cascades and removes UserProfile automatically)
    profile.user.delete()

    # Redirect back to the user list page
    return redirect('view_user')







"""def delete_recruiter(request, pid):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    # Safely fetch the recruiter
    recruiter = get_object_or_404(Recruiter, id=pid)

    # Delete linked user first (optional)
    recruiter.user.delete()

    # Delete recruiter object
    recruiter.delete()

    return redirect('recruiter_all')"""

def delete_recruiter(request, pid):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    recruiter = get_object_or_404(Recruiter, id=pid)

    # Delete the linked user first
    if recruiter.user:
        recruiter.user.delete()

    # Delete the recruiter itself
    recruiter.delete()

    return redirect('recruiter_all')


def recruiter_pending(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    # Fetch pending requests from the database
    data = Recruiter.objects.filter(status='pending')
    
    context = {
        'data': data
    }
    return render(request, 'recruiter_pending.html', context)

def change_status(request,pid):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    error=""

    # Fetch pending requests from the database
    recruiter = Recruiter.objects.get(id=pid)
    if request.method=="POST":
        s=request.POST['status']
        recruiter.status=s
        try:
            recruiter.save()
            error="No"
        except:
            error="yes"
    context = {'recruiter': recruiter, 'error':error}
    
    return render(request, 'change_status.html', context)

def recruiter_accept(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    # Fetch pending requests from the database
    data = Recruiter.objects.filter(status='Accept')
    
    context = {
        'data': data
    }
    return render(request, 'recruiter_accept.html', context)

def recruiter_reject(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    # Fetch pending requests from the database
    data = Recruiter.objects.filter(status='Reject')
    
    context = {
        'data': data
    }
    return render(request, 'recruiter_reject.html', context)

def recruiter_all(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    # Fetch pending requests from the database
    data = Recruiter.objects.all()
    
    context = {
        'data': data
    }
    return render(request, 'recruiter_all.html', context)


from django.contrib.auth import update_session_auth_hash

def change_passwordadmin(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')

    error = ""

    if request.method == "POST":
        current = request.POST['currentpassword']
        new = request.POST['newpassword']

        user = request.user  

        # Verify old password
        if user.check_password(current):
            user.set_password(new)
            user.save()
            

            error = "No"
        else:
            error = "Not"

    return render(request, 'change_passwordadmin.html', {"error": error})


"""def change_passworduser(request):
    if not request.user.is_authenticated:
        return redirect('user_login')
    error=""

    # Fetch pending requests from the database
    
    if request.method=="POST":
        c=request.POST['currentpassword']
        n=request.POST['newpassword']
        
        try:
            u=UserProfile.objects.get(id=request.user.id)
            if u.check_password(c) :
                u.set_password(n)
                u.save()
                error="No"
            else:
                error="Not"
        except:
            error="yes"

    context = {'error':error}
    
    return render(request, 'change_passworduser.html', context)"""

from django.contrib.auth import update_session_auth_hash

def change_passworduser(request):
    if not request.user.is_authenticated:
        return redirect('user_login')

    error = ""

    if request.method == "POST":
        current = request.POST['currentpassword']
        new = request.POST['newpassword']

        user = request.user  # MAIN USER (has password)

        # Verify old password
        if user.check_password(current):
            user.set_password(new)
            user.save()
            
            # Optional: keep user logged in after password change
            # update_session_auth_hash(request, user)

            error = "No"
        else:
            error = "Not"

    return render(request, 'change_passworduser.html', {"error": error})

from django.contrib.auth import update_session_auth_hash

def change_passwordrecruiter(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')

    error = ""

    if request.method == "POST":
        current = request.POST['currentpassword']
        new = request.POST['newpassword']

        user = request.user 

        try:
            # Check old password
            if user.check_password(current):
                user.set_password(new)
                user.save()

                # Optional: keep recruiter logged in after password change
                # update_session_auth_hash(request, user)

                error = "No"
            else:
                error = "Not"

        except Exception as e:
            error = "yes"

    return render(request, "change_passwordrecruiter.html", {"error": error})


"""def change_passwordrecruiter(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')
    error=""

    # Fetch pending requests from the database
    
    if request.method=="POST":
        c=request.POST['currentpassword']
        n=request.POST['newpassword']
        
        try:
            u=UserProfile.objects.get(id=request.user.id)
            if u.check_password(c) :
                u.set_password(n)
                u.save()
                error="No"
            else:
                error="Not"
        except:
            error="yes"

    context = {'error':error}
    
    return render(request, 'change_passwordrecruiter.html', context)"""




def add_job(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')  # Ensure recruiter is logged in

    try:
        recruiter = Recruiter.objects.get(user=request.user)
    except Recruiter.DoesNotExist:
        return render(request, 'add_job.html', {'message': 'Recruiter profile not found.'})

    if request.method == "POST":
        title = request.POST.get('title')
        company = request.POST.get('company')
        logo = request.FILES.get('logo')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        salary = request.POST.get('salary')
        experience = request.POST.get('experience')
        location = request.POST.get('location')
        skills = request.POST.get('skills')
        job_type = request.POST.get('job_type')
        work_mode = request.POST.get('work_mode')
        description = request.POST.get('description')

        try:
            Job.objects.create(
                recruiter=recruiter,
                title=title,
                company=company,
                logo=logo,
                start_date=start_date,
                end_date=end_date,
                salary=salary,
                experience=experience,
                location=location,
                skills=skills,
                job_type=job_type,
                work_mode=work_mode,
                description=description
            )
            # Redirect immediately to prevent duplicate POST
            return redirect('job_list')
        except Exception as e:
            print("Error:", e)
            return render(request, 'add_job.html', {'message': 'Failed to add job. Try again.'})

    return render(request, 'add_job.html')


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import datetime, date
import magic # Requires 'python-magic' and libmagic installed


# --- CONFIGURATION CONSTANTS (Keep these for security) ---
MAX_LOGO_SIZE = 2 * 1024 * 1024  # 2 MB
ALLOWED_LOGO_MIME_TYPES = [
    'image/jpeg',
    'image/png',
    'image/gif',
]

def edit_jobdetails(request, pid):
    # Fetch job; uses pid (Job ID)
    job = get_object_or_404(Job, id=pid)

    # 1. Authentication Check
    if not request.user.is_authenticated:
        messages.error(request, "You must be logged in to edit job details.")
        return redirect('recruiter_login')

    # 2. SECURITY: Authorization Check (Fix for ForeignKey)
    try:
        # CORRECT ACCESS: Use the reverse manager (recruiter_set) and get the first object.
        # This assumes a user will only have ONE Recruiter profile.
        recruiter_profile = request.user.recruiter_set.first()
        
        if not recruiter_profile:
            # If the user is logged in but has NO linked Recruiter object
            messages.error(request, "User profile error. Your Recruiter profile is missing. Please complete your account setup.")
            return redirect('recruiter_home')
            
    except Exception:
        # Catch unexpected database errors during lookup
        messages.error(request, "User profile lookup failed.")
        return redirect('recruiter_home')
        
    # Crucial Authorization Check!
    if job.recruiter != recruiter_profile:
        messages.error(request, "Authorization Failed: You do not have permission to edit this job post.")
        return redirect('recruiter_job_list') 

    # 3. Process POST Request
    if request.method == "POST":
        
        # --- File Upload Security Check (Logo) ---
        logo_file = request.FILES.get("logo")
        if logo_file:
            # 3a. Size Check (DoS Prevention)
            if logo_file.size > MAX_LOGO_SIZE:
                messages.error(request, f"Logo size error. Logo must be less than {MAX_LOGO_SIZE / (1024 * 1024):.0f} MB.")
                return redirect('edit_jobdetails', pid=pid)

            # 3b. MIME Type Validation (Prevents Script Injection)
            try:
                mime_type = magic.from_buffer(logo_file.read(1024), mime=True)
                logo_file.seek(0)
            except Exception:
                messages.error(request, "Server error: Could not verify logo file type.")
                return redirect('edit_jobdetails', pid=pid)

            if mime_type not in ALLOWED_LOGO_MIME_TYPES:
                messages.error(request, f"Invalid logo file type ({mime_type}). Only JPEG, PNG, or GIF images are accepted.")
                return redirect('edit_jobdetails', pid=pid)
            
            job.logo = logo_file
        
        # --- Handle Text/Date Inputs ---
        
        # Assign fields safely (ORMs defend against SQLi)
        job.title = request.POST.get("title", job.title)
        job.company = request.POST.get("company", job.company)
        job.salary = request.POST.get("salary", job.salary)
        job.description = request.POST.get("description", job.description)
        job.experience = request.POST.get("experience", job.experience)
        job.location = request.POST.get("location", job.location)
        job.skills = request.POST.get("skills", job.skills)
        job.job_type = request.POST.get("job_type", job.job_type)
        job.work_mode = request.POST.get("work_mode", job.work_mode)

        start_date_str = request.POST.get("start_date")
        end_date_str = request.POST.get("end_date")
        
        try:
            if start_date_str:
                job.start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            if end_date_str:
                job.end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            
            # Business Logic: End date must be after start date
            if job.end_date and job.start_date and job.end_date < job.start_date:
                messages.error(request, "The deadline cannot be before the start date.")
                return redirect('edit_jobdetails', pid=pid)
                
            # --- Final Save ---
            job.save()
            messages.success(request, f"Job '{job.title}' details updated successfully.")
            return redirect("recruiter_job_list") 

        except ValueError:
            messages.error(request, "Invalid date format submitted. Please use YYYY-MM-DD.")
            return redirect('edit_jobdetails', pid=pid)
        except Exception as e:
            messages.error(request, f"Unable to update job due to a server error: {e}")
            return redirect('edit_jobdetails', pid=pid)
            
    # If GET request, render the form
    context = {"job": job}
    return render(request, "edit_jobdetails.html", context)





def job_list(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')
    user=request.user
    recruiter = Recruiter.objects.get(user=request.user)
    jobs=Job.objects.filter(recruiter=recruiter)
    d={'jobs':jobs}
    return render(request, 'job_list.html',d)

"""def latest_jobs(request):
    jobs = Job.objects.all().order_by('-start_date')  
    context = {'jobs': jobs}  
    return render(request, 'latest_jobs.html', context)"""
from django.shortcuts import render
from django.db.models import Q
from django.utils import timezone
from .models import Job


def latest_jobs(request):
    search_query = request.GET.get("search", "").strip()
    today = timezone.now().date()

    # ✅ Show only jobs whose deadline is NOT expired
    jobs = Job.objects.filter(
        end_date__gte=today
    ).order_by('start_date')  # least (oldest) jobs first

    # 🔍 Search by company, job title, location
    if search_query:
        jobs = jobs.filter(
            Q(title__icontains=search_query) |
            Q(recruiter__company__icontains=search_query) |
            Q(location__icontains=search_query)
        )

    context = {
        'jobs': jobs,
        'search_query': search_query
    }
    return render(request, 'latest_jobs.html', context)




def job_detail(request, pid):
    job = get_object_or_404(Job, id=pid)
    return render(request, "job_detail.html", {"job": job})

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from .models import Job, Apply, UserProfile


@login_required(login_url='user_login')
def user_latestjobs(request):

    today = timezone.now().date()

    # ✅ show only jobs whose last date is not over
    jobs = Job.objects.filter(
        end_date__gte=today
    ).order_by('-start_date')

    # logged-in user
    user = request.user

    # get student profile
    student = None
    try:
        student = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        pass

    # list of applied job IDs
    applied_job_ids = []
    if student:
        applied_job_ids = list(
            Apply.objects.filter(student=student)
            .values_list('job_id', flat=True)
        )

    context = {
        'jobs': jobs,
        'li': applied_job_ids,
    }

    return render(request, 'user_latestjobs.html', context)





"""def apply_job(request, pid):
    if not request.user.is_authenticated:
        return redirect('user_login')

    error = ""
    user = request.user

    try:
        student = UserProfile.objects.get(user=user)
    except UserProfile.DoesNotExist:
        error = "User profile not found"
        return render(request, 'apply_job.html', {'error': error})

    job = get_object_or_404(Job, id=pid)
    today = date.today()

    if job.end_date < today:
        error = "Application form closed"
    elif job.start_date > today:
        error = "Form not open yet"
    else:
        if request.method == 'POST':
            resume = request.FILES.get('resume')
            if resume:
                Apply.objects.create(
                    job=job,
                    student=student,
                    resume=resume
                )
                error = "Applied Successfully!"
            else:
                error = "Please upload a resume"

    context = {
        'job': job,
        'error': error
    }
    return render(request, 'apply_job.html', context)"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import date
from .models import Job, UserProfile, Apply
import magic  # Ensure python-magic is installed

# --- CONFIGURATION ---
MAX_RESUME_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_MIME_TYPES = [
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
]

def apply_job(request, pid):
    """
    Handles job application submission and validation on a single page.
    Redirects to user_latestjobs on success or pre-validation failure.
    """
    # 1. Authentication Check
    if not request.user.is_authenticated:
        messages.info(request, "Please log in to apply for a job.")
        return redirect('user_login')

    job = get_object_or_404(Job, id=pid)
    
    # 2. Profile Verification
    try:
        student = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        messages.error(request, "Your profile is incomplete. Please update it before applying.")
        return redirect('user_home')

    # 3. Pre-Validation (Previous Application & Dates)
    already_applied = Apply.objects.filter(job=job, student=student).exists()
    if already_applied:
        messages.info(request, f"You have already applied for {job.title}.")
        return redirect('user_latestjobs')

    today = date.today()
    if today < job.start_date:
        messages.warning(request, f"Applications for this job start on {job.start_date}.")
        return redirect('user_latestjobs')

    if today > job.end_date:
        messages.error(request, f"Deadline passed: This job closed on {job.end_date}.")
        return redirect('user_latestjobs')

    # 4. Handle POST Submission
    if request.method == 'POST':
        resume = request.FILES.get('resume')
        
        # Validation Flag
        error_found = False

        if not resume:
            messages.error(request, "Please select a resume file to upload.")
            error_found = True
        
        elif resume.size > MAX_RESUME_SIZE:
            messages.error(request, f"File too large. Max size is {MAX_RESUME_SIZE / (1024 * 1024):.0f}MB.")
            error_found = True
        
        else:
            # MIME Type Security Check
            try:
                # Read start of file for magic check
                mime_type = magic.from_buffer(resume.read(1024), mime=True)
                resume.seek(0) # Reset pointer
                
                if mime_type not in ALLOWED_MIME_TYPES:
                    messages.error(request, "Invalid file format. Only PDF and DOCX are allowed.")
                    error_found = True
            except Exception:
                messages.error(request, "Could not verify file type. Please try a different file.")
                error_found = True

        # 5. Finalize Application
        if not error_found:
            try:
                Apply.objects.create(
                    job=job,
                    student=student,
                    resume=resume
                )
                messages.success(request, f"Applied Successfully for '{job.title}'!")
                return redirect('user_latestjobs')
            except Exception as e:
                messages.error(request, "A system error occurred. Please try again later.")
        
        # If error_found is True, logic falls through to render the form again with messages

    # If GET request OR POST with errors, render the same page
    context = {
        'job': job,
        'today': today,
    }
    return render(request, 'apply_job.html', context)


"""def applied_candidatelist(request):
    if not request.user.is_authenticated:
        return redirect("recruiter_login")

    # Get recruiter
    recruiter = get_object_or_404(Recruiter, user=request.user)

    # Fetch all applications for this recruiter’s jobs
    applications = Apply.objects.filter(job__recruiter=recruiter).select_related("student__user", "job")

    if request.method == "POST":
        app_id = request.POST.get("application_id")
        status = request.POST.get("status")
        try:
            application = Apply.objects.get(id=app_id, job__recruiter=recruiter)
            application.status = status
            application.save()
        except Apply.DoesNotExist:
            pass

        return redirect("applied_candidatelist")  # add the missing 'e'


    return render(request, "Applied_candidatelist.html", {"applications": applications})"""

from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .models import Recruiter, Apply

def applied_candidatelist(request):
    if not request.user.is_authenticated:
        return redirect("recruiter_login")

    recruiter = get_object_or_404(Recruiter, user=request.user)

    # Get search keyword
    search_query = request.GET.get("search", "").strip()

    # Base queryset
    applications = Apply.objects.filter(
        job__recruiter=recruiter
    ).select_related("student__user", "job")

    # 🔍 Apply search (USERNAME + JOB TITLE only)
    if search_query:
        applications = applications.filter(
            Q(student__user__username__icontains=search_query) |
            Q(job__title__icontains=search_query)
        )

    # Accept / Reject logic (unchanged)
    if request.method == "POST":
        app_id = request.POST.get("application_id")
        status = request.POST.get("status")

        try:
            application = Apply.objects.get(id=app_id, job__recruiter=recruiter)
            application.status = status
            application.save()
        except Apply.DoesNotExist:
            pass

        return redirect("applied_candidatelist")

    return render(
        request,
        "Applied_candidatelist.html",
        {
            "applications": applications,
            "search_query": search_query
        }
    )






def recruiter_job_view(request, pid):
    # Ensure the user is logged in
    if not request.user.is_authenticated:
        return redirect('recruiter_login')
    
    # Get the recruiter object linked to the logged-in user
    recruiter = get_object_or_404(Recruiter, user=request.user)
    
    # Get the job that belongs to this recruiter
    job = get_object_or_404(Job, id=pid, recruiter=recruiter)
    
    # Render the job details
    return render(request, 'recruiter_job_view.html', {'job': job})




#for notify the user for their status 
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Notification, Apply, Job

@login_required
def recruiter_applicants(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    applicants = Apply.objects.filter(job=job)
    message = ""

    if request.method == "POST":
        apply_id = request.POST.get("apply_id")
        action = request.POST.get("action")

        application = get_object_or_404(Apply, id=apply_id)

        if application.job.recruiter.user != request.user:
            message = "Unauthorized action!"
        else:
            old_status = application.status

            if action == "accept":
                new_status = "Accepted"
            elif action == "reject":
                new_status = "Rejected"
            elif action == "pending":
                new_status = "Pending"
            else:
                new_status = old_status

            if old_status != new_status:
                application.status = new_status
                application.save()

                Notification.objects.create(
                    user=application.student.user,
                    message=f"Your application for '{job.title}' has been {new_status}."
                )

                message = f"Application {new_status.lower()} successfully."

    return render(request, "recruiter_applicants.html", {
        "job": job,
        "applicants": applicants,
        "message": message
    })

#user job notification

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Notification

@login_required
def view_notifications(request):
    """Display notifications for logged-in user"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'user_notifications.html', {'notifications': notifications})

@login_required
def mark_as_read(request, notification_id):
    """Mark one notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return redirect('view_notifications')

@login_required
def mark_all_as_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect('view_notifications')

@login_required
def delete_notification(request, notification_id):
    """Delete a single notification"""
    if request.method == "POST":
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.delete()
    return redirect('view_notifications')

@login_required
def delete_all_notifications(request):
    """Delete all notifications for the user"""
    Notification.objects.filter(user=request.user).delete()
    return redirect('view_notifications')


def delete_job(request, job_id):
    # Check if recruiter is logged in
    if not request.user.is_authenticated:
        return redirect('recruiter_login')

    # Get the recruiter profile
    recruiter = get_object_or_404(Recruiter, user=request.user)

    # Get the job, ensure it belongs to the logged-in recruiter
    job = get_object_or_404(Job, id=job_id, recruiter=recruiter)

    # Delete the job
    job.delete()

    # Redirect back to the recruiter job list or dashboard
    return redirect('job_list')  # replace 'job_list' with your recruiter job list URL name




def recruiter_applied_candidates(request):
    if not request.user.is_authenticated:
        return redirect('recruiter_login')   # only recruiters can access

    try:
        recruiter = Recruiter.objects.get(user=request.user)
    except Recruiter.DoesNotExist:
        return redirect('recruiter_login')

    if request.method == "POST":
        app_id = request.POST.get("application_id")
        new_status = request.POST.get("status")
        if app_id and new_status:
            try:
                application = Apply.objects.get(id=app_id, job__recruiter=recruiter)
                application.status = new_status
                application.save()
            except Apply.DoesNotExist:
                pass

    # fetch only applications for jobs posted by this recruiter
    applications = Apply.objects.filter(job__recruiter=recruiter).select_related("student__user", "job")

    return render(request, "applied_candidates.html", {"applications": applications})


from django.shortcuts import get_object_or_404, render
from .models import Job, Apply

def recruiter_contact(request, job_id):
    # Get the job
    job = get_object_or_404(Job, id=job_id)

    # Get recruiter from job
    recruiter = job.recruiter

    # 🔢 Count total recruitments (accepted applications)
    total_recruitments = Apply.objects.filter(
        job__recruiter=recruiter,
        status='Accepted'
    ).count()

    return render(request, "recruiter_contact.html", {
        "job": job,
        "recruiter": recruiter,
        "total_recruitments": total_recruitments
    })






from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from .forms import NewsletterForm
from .models import Subscriber

def newsletter(request):
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            # Honeypot check
            if form.cleaned_data.get('website'):
                return JsonResponse({'error': 'Spam detected'}, status=400)

            email = form.cleaned_data['email']

            # Save subscriber if new
            subscriber, created = Subscriber.objects.get_or_create(email=email)
            if created:
                # Send confirmation to subscriber
                send_mail(
                    'Newsletter Subscription',
                    'Thank you for subscribing to our newsletter!',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                )

                # Notify admin
                send_mail(
                    'New Subscriber',
                    f'New subscriber: {email}',
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.DEFAULT_FROM_EMAIL],
                    fail_silently=False,
                )

            return JsonResponse({'message': 'Subscription successful'})

        else:
            return JsonResponse({'error': 'Invalid submission'}, status=400)

    return JsonResponse({'error': 'Invalid request'}, status=400)

"""import requests
from django.http import JsonResponse
from .forms import NewsletterForm
from django.conf import settings

def newsletter(request):
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        recaptcha_response = request.POST.get('g-recaptcha-response')

        # Verify reCAPTCHA
        recaptcha_data = {
            'secret': settings.RECAPTCHA_PRIVATE_KEY,
            'response': recaptcha_response
        }
        r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=recaptcha_data)
        result = r.json()

        if not result.get('success'):
            return JsonResponse({"error": "Invalid reCAPTCHA. Please try again."}, status=400)

        # Honeypot check
        if form.data.get('website'):
            return JsonResponse({"error": "Spam detected."}, status=400)

        # Check form validity
        if form.is_valid():
            # Save subscriber if not already exists
            email = form.cleaned_data['email']
            subscriber, created = form.Meta.model.objects.get_or_create(email=email)
            if created:
                return JsonResponse({"message": "Thank you for subscribing!"})
            else:
                return JsonResponse({"message": "You are already subscribed."})
        else:
            error_msg = list(form.errors.values())[0][0]
            return JsonResponse({"error": error_msg}, status=400)

    return JsonResponse({"error": "Invalid request method"}, status=405)"""


from django.shortcuts import render, redirect
# from django.core.mail import send_mail # You'll need this for real email sending

# 1. Mission and Story (Renders about_mission.html)
def about_mission(request):
    """Renders the company's mission and story page."""
    return render(request, 'about_mission.html')

# 2. How It Works (Renders about_how_it_works.html)
def about_how_it_works(request):
    """Renders the guide explaining platform functionality for users and recruiters."""
    return render(request, 'about_how_it_works.html')
# 3. Contact Us (Handles GET and POST requests)
def contact_us(request):
    """
    Handles displaying the contact form (GET) and processing the message submission (POST).
    """
    message_context = {}

    if request.method == 'POST':
        # Retrieve form data
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Simple Validation (You should expand this!)
        if not name or not email or not subject or not message:
            message_context['message'] = 'Error: Please fill in all fields.'
        else:
            try:
                # --- PROCESSING ACTION (E.g., Sending Email) ---
                
                # To make this functional, you must configure Django's EMAIL_HOST settings.
                # Example:
                # send_mail(
                #     f"New Contact Form Submission: {subject}",
                #     f"From: {name} ({email})\n\nMessage:\n{message}",
                #     email,  # Sender email address
                #     ['admin@yourjobportal.com'], # Recipient list
                #     fail_silently=False,
                # )
                
                # --- SUCCESS ---
                message_context['message'] = 'Thank you! Your message has been sent successfully. We will respond soon.'
            
            except Exception:
                # --- ERROR ---
                message_context['message'] = 'A system error occurred while sending your message. Please try again later.'
            
            # Note: You can optionally redirect here after success instead of re-rendering.
            # return redirect('contact_us') 

    # Renders the template, passing any message context
    return render(request, 'about_contact.html', message_context)
#payment system
from decimal import Decimal
import uuid
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .models import Recruiter, Apply, PaymentEmployee
from .utils import generate_esewa_signature


@login_required
def initiate_payment(request):
    # Get recruiter profile
    try:
        recruiter = Recruiter.objects.get(user=request.user)
    except Recruiter.DoesNotExist:
        messages.error(request, "You are not registered as a recruiter.")
        return redirect('user_home')

    # Accepted applications not yet paid
    accepted_apps = Apply.objects.filter(
        job__recruiter=recruiter,
        status='Accepted'
    ).exclude(
        id__in=PaymentEmployee.objects.filter(recruiter=recruiter).values_list('applied_user_id', flat=True)
    )

    # Payment history
    payments = PaymentEmployee.objects.filter(recruiter=recruiter).order_by('-created_at')

    if request.method == "POST":
        apply_id = request.POST.get('apply_id')
        amount_input = request.POST.get('amount')

        if not apply_id or not amount_input:
            messages.error(request, "Please select an applicant and enter the amount.")
            return redirect('initiate_payment')

        # Convert amount and ensure 2 decimals; enforce minimum 1.00 for eSewa
        try:
            amount = Decimal(amount_input).quantize(Decimal("0.00"))
            if amount < Decimal("1.00"):
                amount = Decimal("100.00")  # default test amount
        except:
            messages.error(request, "Invalid amount format.")
            return redirect('initiate_payment')

        # Validate application
        applied_user = get_object_or_404(
            Apply,
            id=apply_id,
            status='Accepted',
            job__recruiter=recruiter
        )

        # Prevent duplicate payment
        if PaymentEmployee.objects.filter(recruiter=recruiter, applied_user=applied_user).exists():
            messages.error(request, "Payment already made for this applicant.")
            return redirect('initiate_payment')

        # Generate transaction UUID
        tx_uuid = str(uuid.uuid4())

        # Create pending payment
        payment = PaymentEmployee.objects.create(
            recruiter=recruiter,
            applied_user=applied_user,
            employee_name=applied_user.student.user.get_full_name(),
            employee_username=applied_user.student.user.username,
            job_title=applied_user.job.title,
            company_name=applied_user.job.company,
            amount=amount,
            transaction_uuid=tx_uuid,
            status='PENDING'
        )

        # Generate HMAC signature
        signature = generate_esewa_signature(amount, tx_uuid, "EPAYTEST")

        # Render confirmation page
        return render(request, 'payments/payment_confirm.html', {
            'payment': payment,
            'amount': f"{amount:.2f}",
            'transaction_uuid': tx_uuid,
            'signature': signature,
            'product_code': "EPAYTEST"
        })

    # GET request
    return render(request, 'payments/payment_form.html', {
        'accepted_apps': accepted_apps,
        'payments': payments
    })

from decimal import Decimal
import base64
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from .models import PaymentEmployee
from .utils import verify_esewa_payment  # server-side sandbox verification


@login_required
def payment_success(request):
    data_encoded = request.GET.get('data')

    if not data_encoded:
        messages.error(request, "Invalid payment response.")
        return redirect('initiate_payment')

    try:
        # Decode response from eSewa
        decoded_bytes = base64.b64decode(data_encoded)
        data = json.loads(decoded_bytes.decode('utf-8'))

        tx_uuid = str(data.get('transaction_uuid'))
        status = data.get('status')
        amount = Decimal(data.get('total_amount')).quantize(Decimal("0.00"))
        product_code = data.get('product_code')
        tx_code = data.get('transaction_code')

        # Fetch payment record
        payment = get_object_or_404(
            PaymentEmployee,
            transaction_uuid=tx_uuid,
            recruiter__user=request.user
        )

        # Prevent double processing
        if payment.status == 'COMPLETE':
            messages.info(request, "Payment already completed.")
            return redirect('payment_history')

        # ------------------------
        # Server-side sandbox verification
        # ------------------------
        verify_response = verify_esewa_payment(tx_uuid, amount)

        if verify_response.get('status') == 'COMPLETE' and product_code == 'EPAYTEST' and amount == payment.amount:
            # Mark payment complete
            payment.status = 'COMPLETE'
            payment.transaction_code = tx_code
            payment.save()

            # Update application status
            if payment.applied_user:
                payment.applied_user.status = 'Paid'
                payment.applied_user.save()

            messages.success(
                request,
                f"Payment successful for {payment.employee_name or payment.employee_username}"
            )

        else:
            # Mark failed
            payment.status = 'FAILED'
            payment.save()
            messages.error(request, "Payment verification failed. You can retry.")

    except Exception as e:
        messages.error(request, f"Payment processing error: {e}")

    return redirect('payment_history')





@login_required
def payment_failure(request):
    messages.error(request, "Payment failed or cancelled.")
    return redirect('initiate_payment')




@login_required
def delete_payment(request, payment_id):
    payment = get_object_or_404(PaymentEmployee, id=payment_id, recruiter__user=request.user)
    payment.delete()
    messages.success(request, "Payment record deleted.")
    return redirect('initiate_payment')






@login_required
def payment_history(request):
    try:
        recruiter = Recruiter.objects.get(user=request.user)
    except Recruiter.DoesNotExist:
        messages.error(request, "You are not registered as a recruiter.")
        return redirect('user_home')

    # Fetch all payments made by this recruiter
    payments = PaymentEmployee.objects.filter(recruiter=recruiter).order_by('-created_at')

    return render(request, 'payments/payment_history.html', {'payments': payments})

def recruiter_job_list(request):
   
    # 1. Authentication Check
    if not request.user.is_authenticated:
        messages.error(request, "Please log in to view your job list.")
        # Assumes 'recruiter_login' is the URL name for the login page
        return redirect('recruiter_login') 

    try:
        # 2. Get Recruiter Profile
        # This assumes your Recruiter model has a ForeignKey back to the User model.
        # We use .first() because the related manager might return a queryset.
        recruiter_profile = request.user.recruiter_set.first()
        
        if not recruiter_profile:
            messages.error(request, "Recruiter profile not found.")
            return redirect('recruiter_home') 
            
        # 3. Fetch Job Data
        # Filter all Job objects where the recruiter field matches the current user's profile
        jobs = Job.objects.filter(recruiter=recruiter_profile).order_by('-id')
        
        # 4. Prepare Context
        context = {
            'jobs': jobs,
            # JOB_POST_FEE must be defined as a constant at the top of views.py
            'job_post_fee': JOB_POST_FEE 
        }
        
        # 5. Render Template
        # Assumes the template is located at 'app_name/templates/recruiter_job_list.html'
        return render(request, 'recruiter_job_list.html', context)
        
    except Exception as e:
        # Log error in console and notify user
        messages.error(request, f"Error fetching job list: {e}")
        return redirect('recruiter_home')


from django.contrib.auth.decorators import login_required

from django.shortcuts import render
from karyathaloo.models import PaymentEmployee, UserProfile

def employee_payments_history(request):
    try:
        student_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        student_profile = None

    if student_profile:
        payments = PaymentEmployee.objects.filter(applied_user__student=student_profile).order_by('-created_at')
    else:
        payments = []

    return render(request, 'employee/employee_payments_history.html', {
        'payments': payments
    })


from django.shortcuts import render
from .models import Apply, Recruiter
from django.contrib.auth.decorators import login_required

@login_required
def accepted_candidates_view(request):
    recruiter = Recruiter.objects.get(user=request.user)
    
    # Get all accepted apps
    accepted_apps = Apply.objects.filter(job__recruiter=recruiter, status='Accepted')

    # Get unique job titles for the filter dropdown
    job_filters = accepted_apps.values_list('job__title', flat=True).distinct()

    # Apply filter if selected
    selected_job = request.GET.get('job_title')
    if selected_job:
        accepted_apps = accepted_apps.filter(job__title=selected_job)

    return render(request, 'accepted_candidates.html', {
        'accepted_apps': accepted_apps,
        'job_filters': job_filters,
        'selected_job': selected_job
    })
#chatbot 
from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .utils import chatbot_reply


def chatbot(request):
    if "chat_history" not in request.session:
        request.session["chat_history"] = []

    if request.method == "POST":
        msg = request.POST.get("message")
        history = request.session["chat_history"]

        reply = chatbot_reply(msg, history)

        history.append({"user": msg, "bot": reply})
        request.session.modified = True

        return JsonResponse({"reply": reply})

    return render(request, "chatbot.html")

from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
@require_POST

def chatbot_query(request):
    if "chat_history" not in request.session:
        request.session["chat_history"] = []

    msg = request.POST.get("message")
    history = request.session["chat_history"]

    reply = chatbot_reply(msg, history)

    history.append({"user": msg, "bot": reply})
    request.session.modified = True

    return JsonResponse({"reply": reply})
