import hashlib
import hmac
import secrets
import time

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt

from .forms import FormWithCaptcha
from .models import LokMitra_Users



def home(request):
    """Show the site's landing page."""
    return render(request, "landing.html")


def login(request):
    dic = {'msg': None, 'err': None}

    if 'user' in request.session:
        del request.session['user']
        del request.session['new']

    if request.method == "POST":
        form = FormWithCaptcha(request.POST)
        if form.is_valid():
            if form.cleaned_data.get('captcha'):
                email = request.POST.get("email")
                pwd = request.POST.get("password")

                print(email, pwd)

                obj = LokMitra_Users()
                stat = obj.login(email, pwd)
                dic.update(stat)

                if dic['msg']:
                    dic['msg'] = "Login Successful"
                    print(dic)
                    request.session['user'] = email
                    request.session['fname'] = dic.get('user', {}).get('FullName', email)
                    request.session['new'] = 1
                    print("Session Set.....!")
                    return redirect('main:citizen_dashboard')
                elif dic['err']:
                    dic['err'] = 'Invalid Credentials'
                    form = FormWithCaptcha()
                    dic.update({'form': form})
                    return render(request, 'login.html', dic)
            else:
                dic['err'] = "reCAPTCHA verification failed. Please try again."
        else:
            dic['err'] = "reCAPTCHA verification failed. Please try again."
    else:
        form = FormWithCaptcha()

    return render(request, "login.html", {'form': form, 'msg': dic['msg'], 'err': dic['err']})


def _otp_digest(email, code):
    """Create a protected version of the code for checking it later."""
    otp_data = f"{email.lower()}:{code}".encode("utf-8")
    secret_key = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(secret_key, otp_data, hashlib.sha256).hexdigest()


def _send_registration_otp(registration):
    """Email a new six-digit code and save its expiry details in the session data."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    expiry_minutes = max(1, settings.REGISTRATION_OTP_TTL_SECONDS // 60)

    send_mail(
        subject="Your LokMitra AI verification code",
        message=(
            f"Your LokMitra AI email verification code is {code}. "
            f"It expires in {expiry_minutes} minutes."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[registration["email"]],
        fail_silently=False,
    )

    sent_at = time.time()
    registration.update(
        {
            "otp_digest": _otp_digest(registration["email"], code),
            "otp_expires_at": sent_at + settings.REGISTRATION_OTP_TTL_SECONDS,
            "otp_sent_at": sent_at,
            "otp_attempts": 0,
        }
    )


def register(request):
    """Collect account details, verify the email, then save the new user."""
    # The user's details and OTP status stay in the session until verification.
    pending_key = "pending_lokmitra_registration"
    context = {"registration_step": "details"}

    if request.method == "POST":
        # The form tells us which registration action the user submitted.
        action = request.POST.get("action", "send_code")
        registration = request.session.get(pending_key)

        if action == "send_code":
            # Read and clean the values from the details form.
            full_name = request.POST.get("full_name", "").strip()
            email = request.POST.get("email", "").strip().lower()
            phone = request.POST.get("phone", "").strip()
            password = request.POST.get("password", "")
            password_confirm = request.POST.get("password_confirm", "")

            try:
                if not 2 <= len(full_name) <= 100:
                    raise ValueError("Enter your full name (2 to 100 characters).")

                validate_email(email)

                # intl-tel-input submits the complete number in international
                # format (for example, +919876543210).
                normalized_phone = "".join(
                    character for character in phone if character.isdigit()
                )
                if phone and (
                    not normalized_phone.isdigit()
                    or not 7 <= len(normalized_phone) <= 15
                ):
                    raise ValueError("Enter a valid mobile number.")

                # Keep the international prefix and leading zeroes as text.
                phone_number = f"+{normalized_phone}" if phone else None

                if password != password_confirm:
                    raise ValueError("The passwords do not match.")

                validate_password(password)

                if request.POST.get("agree_terms") != "yes":
                    raise ValueError("Please accept the terms to continue.")

                # Keep the pending registration in the session while the user
                # checks their email. The password is stored only as a hash.
                registration = {
                    "full_name": full_name,
                    "email": email,
                    "phone": phone_number,
                    # Store only a one-way password hash in the session.
                    "password_hash": make_password(password),
                }

                _send_registration_otp(registration)
                request.session[pending_key] = registration
                request.session.modified = True

                context.update(
                    {
                        "registration_step": "verify",
                        "pending_email": email,
                        "msg": "We sent a six-digit verification code to your email.",
                    }
                )
            except (ValidationError, ValueError) as error:
                context["err"] = str(error)
            except Exception as error:
                # Keep SMTP credentials and server internals out of the response.
                print(f"Registration OTP email error: {error}")
                context["err"] = (
                    "We could not send the verification email. "
                    "Check the email configuration and try again."
                )

        elif action in {"verify_code", "resend_code"}:
            if not registration:
                context["err"] = (
                    "Your registration session expired. "
                    "Please enter your details again."
                )
            else:
                context.update(
                    {
                        "registration_step": "verify",
                        "pending_email": registration["email"],
                    }
                )

                if action == "resend_code":
                    # Prevent repeated email requests until the resend delay ends.
                    seconds_since_send = time.time() - registration.get(
                        "otp_sent_at", 0
                    )
                    seconds_remaining = int(
                        settings.REGISTRATION_OTP_RESEND_SECONDS
                        - seconds_since_send
                    )

                    if seconds_remaining > 0:
                        context["err"] = (
                            f"Please wait {seconds_remaining} seconds before "
                            "requesting another code."
                        )
                    else:
                        try:
                            _send_registration_otp(registration)
                            request.session[pending_key] = registration
                            request.session.modified = True
                            context["msg"] = (
                                "A new verification code has been sent."
                            )
                        except Exception as error:
                            print(f"Registration OTP resend error: {error}")
                            context["err"] = (
                                "We could not resend the verification email. "
                                "Please try again."
                            )

                else:
                    # Check that the code is still valid and attempts remain.
                    otp_expired = time.time() > registration.get(
                        "otp_expires_at", 0
                    )
                    attempts_exceeded = (
                        registration.get("otp_attempts", 0)
                        >= settings.REGISTRATION_OTP_MAX_ATTEMPTS
                    )

                    if otp_expired:
                        context["err"] = (
                            "That code has expired. Request a new code to continue."
                        )
                    elif attempts_exceeded:
                        context["err"] = (
                            "Too many incorrect attempts. "
                            "Request a new code to continue."
                        )
                    else:
                        code = "".join(
                            character
                            for character in request.POST.get("otp", "")
                            if character.isdigit()
                        )
                        registration["otp_attempts"] = (
                            registration.get("otp_attempts", 0) + 1
                        )
                        request.session[pending_key] = registration
                        request.session.modified = True

                        expected_digest = registration.get("otp_digest", "")
                        submitted_digest = _otp_digest(
                            registration["email"], code
                        )

                        if len(code) != 6 or not hmac.compare_digest(
                            submitted_digest, expected_digest
                        ):
                            context["err"] = (
                                "The verification code is incorrect. "
                                "Please check it and try again."
                            )
                        else:
                            try:
                                # A correct code finishes registration and saves
                                # the account through the model function.
                                result = LokMitra_Users().register(
                                    registration["full_name"],
                                    registration["email"],
                                    registration["phone"],
                                    registration["password_hash"],
                                    password_is_hashed=True,
                                )

                                if result.get("err"):
                                    context["err"] = result["err"]
                                else:
                                    request.session.pop(pending_key, None)
                                    request.session.modified = True
                                    context.update(
                                        {
                                            "registration_step": "complete",
                                            "msg": result.get(
                                                "msg",
                                                "Registration successful. "
                                                "Your email is verified.",
                                            ),
                                        }
                                    )
                            except Exception as error:
                                print(f"Registration save error: {error}")
                                context["err"] = (
                                    "We could not save your account. Please try again."
                                )

    # Tell the template when OTP emails are printed to the development console.
    if context["registration_step"] == "verify":
        context["email_backend_is_console"] = (
            "console.EmailBackend" in settings.EMAIL_BACKEND
        )

    return render(request, "register.html", context)


@csrf_exempt
def dashboard(request):
    if 'user' in request.session:

        return render(request, 'citizen_dashboard.html')
    else:
        form = FormWithCaptcha()
        return render(request, "login.html/",{'form':form,'err':'Please Login First...!'})


def role(request):
    """Show registered accounts and let authorized managers assign roles."""
    current_email = request.session.get('user', '').strip().casefold()
    if not current_email:
        return redirect('main:login')

    users_model = LokMitra_Users()
    manager_emails = {
        email.strip().casefold()
        for email in getattr(settings, 'ROLE_MANAGER_EMAILS', set())
        if email.strip()
    }

    try:
        current_role = users_model.get_user_role(current_email)
    except Exception as error:
        print(f"Role page MongoDB error: {error}")
        return HttpResponse(
            "The user directory is unavailable. Please try again later.",
            status=503,
        )

    if current_email not in manager_emails and current_role != 'admin':
        return HttpResponseForbidden(
            "You do not have permission to manage user roles."
        )

    if request.method == 'POST':
        target_email = request.POST.get('target_email', '').strip().casefold()
        requested_role = request.POST.get('role', '').strip().casefold()

        try:
            users = users_model.list_users(manager_emails)
            user_by_email = {
                account.get('Email', '').casefold(): account
                for account in users
            }
            target_user = user_by_email.get(target_email)
            admin_count = sum(account.get('Role') == 'admin' for account in users)

            if not target_user:
                messages.error(request, "That user could not be found.")
            elif requested_role not in {'admin', 'user'}:
                messages.error(request, "Choose a valid role.")
            elif target_email in manager_emails and requested_role != 'admin':
                messages.error(
                    request,
                    "This manager is configured as a bootstrap administrator. "
                    "Remove the email from LOKMITRA_ROLE_MANAGERS before changing its role.",
                )
            elif (
                target_user.get('Role') == 'admin'
                and requested_role == 'user'
                and admin_count <= 1
            ):
                messages.error(
                    request,
                    "The last administrator cannot be demoted. Promote another user first.",
                )
            elif users_model.update_user_role(target_email, requested_role):
                messages.success(
                    request,
                    f"Role updated for {target_user.get('FullName') or target_email}.",
                )
            else:
                messages.error(request, "The user's role could not be updated.")
        except Exception as error:
            print(f"Role update MongoDB error: {error}")
            messages.error(request, "The role could not be saved. Please try again.")

        return redirect('main:role_permission')

    try:
        users = users_model.list_users(manager_emails)
    except Exception as error:
        print(f"Role list MongoDB error: {error}")
        return HttpResponse(
            "The user directory is unavailable. Please try again later.",
            status=503,
        )

    context = {
        'users': users,
        'total_users': len(users),
        'admin_count': sum(account.get('Role') == 'admin' for account in users),
    }
    return render(request, 'roles_permissions.html', context)
