import json
import logging
import math
from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib.auth import (
    authenticate,
    get_user_model,
    login,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.http import FileResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import Application, Job


User = get_user_model()
MAX_RESUME_SIZE = 1024 * 1024
logger = logging.getLogger(__name__)


def _json_body(request):
    try:
        return json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Request body must be valid JSON.") from None


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _user_json(user):
    return {
        "id": user.id,
        "name": user.get_full_name() or user.username,
        "email": user.email,
        "role": user.role,
        "company": user.company,
        "suspended": not user.is_active,
    }


def _job_json(job):
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "cat": job.category,
        "loc": job.location,
        "type": job.job_type,
        "min": float(job.salary_min),
        "max": float(job.salary_max),
        "skills": job.skills,
        "days": max((timezone.localdate() - job.posted_at.date()).days, 0),
        "desc": job.description,
        "isOpen": job.is_open,
    }


def _application_json(application, request):
    interview = None
    if application.interview_date:
        interview = {
            "date": application.interview_date.isoformat(),
            "time": application.interview_time.strftime("%H:%M"),
            "mode": application.interview_mode,
            "details": application.interview_details,
            "notes": application.interview_notes,
            "notificationSent": application.interview_notification_sent,
        }
    return {
        "id": application.id,
        "jobId": application.job_id,
        "job": _job_json(application.job),
        "seekerId": application.seeker_id,
        "seekerName": application.seeker.get_full_name() or application.seeker.username,
        "seekerEmail": application.seeker.email,
        "note": application.note,
        "resumeName": Path(application.resume.name).name if application.resume else "",
        "resumeUrl": (
            request.build_absolute_uri(f"/api/applications/{application.pk}/resume/")
            if application.resume
            else ""
        ),
        "status": application.status,
        "appliedAt": application.applied_at.isoformat(),
        "interview": interview,
    }


def _require_role(request, role):
    if not request.user.is_authenticated:
        return _error("Please log in to continue.", 401)
    if request.user.role != role and not request.user.is_superuser:
        return _error("You do not have permission to perform this action.", 403)
    return None


@ensure_csrf_cookie
@require_GET
def session_view(request):
    user = _user_json(request.user) if request.user.is_authenticated else None
    return JsonResponse({"user": user})


@require_POST
def login_view(request):
    try:
        data = _json_body(request)
    except ValueError as exc:
        return _error(str(exc))
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    account = User.objects.filter(email__iexact=email).first()
    user = authenticate(request, username=account.username, password=password) if account else None
    if not user:
        return _error("Email or password is incorrect.", 400)
    if not user.is_active:
        return _error("This account is suspended.", 403)
    login(request, user)
    return JsonResponse({"user": _user_json(user)})


@require_POST
def register_view(request):
    try:
        data = _json_body(request)
    except ValueError as exc:
        return _error(str(exc))
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "seeker"))
    company = str(data.get("company", "")).strip()
    if len(name) < 2 or len(name) > 150:
        return _error("Enter a name between 2 and 150 characters.")
    if len(email) > 150:
        return _error("Email address must be 150 characters or fewer.")
    if role not in (User.Role.SEEKER, User.Role.RECRUITER):
        return _error("Choose a valid account type.")
    if role == User.Role.RECRUITER and not company:
        return _error("Enter your company name.")
    if len(company) > 100:
        return _error("Company name must be 100 characters or fewer.")
    if User.objects.filter(email__iexact=email).exists():
        return _error("This email is already registered.", 409)
    username = email
    user = User(username=username, email=email, role=role, company=company)
    user.first_name = name[:150]
    user.set_password(password)
    try:
        validate_password(password, user)
        user.full_clean()
        user.save()
    except ValidationError as exc:
        return _error(" ".join(exc.messages))
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"user": _user_json(user)}, status=201)


@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_http_methods(["GET", "POST"])
def jobs_view(request):
    if request.method == "GET":
        jobs = Job.objects.filter(is_open=True).select_related("recruiter")
        return JsonResponse({"jobs": [_job_json(job) for job in jobs]})

    denied = _require_role(request, User.Role.RECRUITER)
    if denied:
        return denied
    try:
        data = _json_body(request)
        title = str(data.get("title", "")).strip()
        category = str(data.get("cat", "")).strip()
        location = str(data.get("loc", "")).strip()
        job_type = str(data.get("type", "")).strip()
        salary_min = float(data.get("min"))
        salary_max = float(data.get("max"))
        skills = data.get("skills", [])
        description = str(data.get("desc", "")).strip()
    except (ValueError, TypeError):
        return _error("Enter valid job information.")
    if not title or len(title) > 80 or not description or len(description) > 1000:
        return _error("A job title and description are required.")
    if location not in Job.Location.values or job_type not in Job.JobType.values:
        return _error("Choose a valid location and job type.")
    valid_salary_range = (
        math.isfinite(salary_min)
        and math.isfinite(salary_max)
        and 0 <= salary_min <= salary_max <= 100
    )
    if not category or len(category) > 40 or not valid_salary_range:
        return _error("Check the category and salary range.")
    valid_skills = (
        isinstance(skills, list)
        and len(skills) <= 20
        and all(isinstance(skill, str) and len(skill) <= 40 for skill in skills)
    )
    if not valid_skills:
        return _error("Skills must be a list of up to 20 short names.")
    job = Job.objects.create(
        recruiter=request.user,
        title=title,
        company=request.user.company,
        category=category,
        location=location,
        job_type=job_type,
        salary_min=salary_min,
        salary_max=salary_max,
        skills=skills,
        description=description,
    )
    return JsonResponse({"job": _job_json(job)}, status=201)


@require_http_methods(["GET", "POST"])
def applications_view(request):
    if not request.user.is_authenticated:
        return _error("Please log in to continue.", 401)
    if request.method == "GET":
        applications = Application.objects.select_related("job", "job__recruiter", "seeker")
        if request.user.role == User.Role.SEEKER:
            applications = applications.filter(seeker=request.user)
        elif request.user.role == User.Role.RECRUITER:
            applications = applications.filter(job__recruiter=request.user)
        elif request.user.is_superuser:
            applications = applications.all()
        else:
            applications = applications.none()
        return JsonResponse({
            "applications": [
                _application_json(application, request)
                for application in applications
            ]
        })

    if request.user.role != User.Role.SEEKER:
        return _error("Only job seekers can apply.", 403)
    try:
        job_id = int(request.POST.get("job_id", ""))
    except (ValueError, TypeError):
        return _error("Choose a valid job.")
    job = Job.objects.filter(pk=job_id, is_open=True).first()
    if not job:
        return _error("This job is no longer available.", 404)
    resume = request.FILES.get("resume")
    if not resume:
        return _error("Attach your PDF resume.")
    if resume.size > MAX_RESUME_SIZE or not resume.name.lower().endswith(".pdf"):
        return _error("Choose a PDF resume under 1 MB.")
    if resume.read(5) != b"%PDF-":
        return _error("The uploaded file is not a valid PDF.")
    resume.seek(0)
    application, created = Application.objects.get_or_create(
        job=job,
        seeker=request.user,
        defaults={"note": request.POST.get("note", "").strip()[:500], "resume": resume},
    )
    if not created:
        return _error("You already applied to this job.", 409)
    return JsonResponse({"application": _application_json(application, request)}, status=201)


@require_POST
def application_status_view(request, application_id):
    denied = _require_role(request, User.Role.RECRUITER)
    if denied:
        return denied
    application = Application.objects.select_related("job", "seeker").filter(
        pk=application_id, job__recruiter=request.user
    ).first()
    if not application:
        return _error("Application not found.", 404)
    try:
        status = str(_json_body(request).get("status", ""))
    except ValueError as exc:
        return _error(str(exc))
    if status not in Application.Status.values:
        return _error("Choose a valid application status.")
    if status == Application.Status.INTERVIEW and not application.interview_date:
        return _error("Plan the interview before setting this status.")
    application.status = status
    application.save(update_fields=["status"])
    return JsonResponse({"application": _application_json(application, request)})


@require_GET
def resume_view(request, application_id):
    if not request.user.is_authenticated:
        return _error("Please log in to continue.", 401)
    application = Application.objects.select_related("job", "seeker").filter(pk=application_id).first()
    if not application:
        return _error("Application not found.", 404)
    allowed = (
        request.user.is_superuser
        or application.seeker_id == request.user.id
        or (request.user.role == User.Role.RECRUITER and application.job.recruiter_id == request.user.id)
    )
    if not allowed:
        return _error("You do not have permission to access this resume.", 403)
    if not application.resume:
        return _error("No resume was attached to this application.", 404)
    filename = Path(application.resume.name).name
    return FileResponse(application.resume.open("rb"), as_attachment=True, filename=filename)


@require_POST
def interview_view(request, application_id):
    denied = _require_role(request, User.Role.RECRUITER)
    if denied:
        return denied
    application = Application.objects.select_related("job", "seeker").filter(
        pk=application_id, job__recruiter=request.user
    ).first()
    if not application:
        return _error("Application not found.", 404)
    if application.status not in (Application.Status.SHORTLISTED, Application.Status.INTERVIEW):
        return _error("Shortlist this candidate before planning an interview.")
    try:
        data = _json_body(request)
        interview_date = date.fromisoformat(str(data.get("date", "")))
        interview_time = str(data.get("time", ""))
        from datetime import time

        interview_time = time.fromisoformat(interview_time)
        mode = str(data.get("mode", ""))
        details = str(data.get("details", "")).strip()
        notes = str(data.get("notes", "")).strip()
    except (ValueError, TypeError):
        return _error("Enter a valid interview date and time.")
    if interview_date < timezone.localdate():
        return _error("Interview date cannot be in the past.")
    if mode not in Application.InterviewMode.values or not details or len(details) > 300 or len(notes) > 500:
        return _error("Check the interview mode, meeting details, and notes.")

    application.interview_date = interview_date
    application.interview_time = interview_time
    application.interview_mode = mode
    application.interview_details = details
    application.interview_notes = notes
    application.status = Application.Status.INTERVIEW
    try:
        send_mail(
            subject=f"Interview planned: {application.job.title} at {application.job.company}",
            message=(
                f"Hello {application.seeker.get_full_name() or application.seeker.username},\n\n"
                f"{application.job.company} has planned an interview for {application.job.title}.\n"
                f"Date: {interview_date.strftime('%d %B %Y')}\n"
                f"Time: {interview_time.strftime('%I:%M %p')} ({settings.TIME_ZONE})\n"
                f"Mode: {mode}\n"
                f"{'Meeting link' if mode == 'Online' else 'Venue'}: {details}\n"
                f"{'Notes: ' + notes + chr(10) if notes else ''}\n"
                "You can also review the plan in your Hire dashboard."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[application.seeker.email],
            fail_silently=False,
        )
        application.interview_notification_sent = True
        application.interview_notification_error = ""
        notification_sent = True
    except Exception as exc:
        logger.exception("Could not send the interview email for application %s.", application.pk)
        application.interview_notification_sent = False
        application.interview_notification_error = str(exc)[:300]
        notification_sent = False
    application.save()
    response = {
        "application": _application_json(application, request),
        "notificationSent": notification_sent,
        "message": "Interview saved and email sent." if notification_sent else "Interview saved, but email could not be sent. Check SMTP settings and retry.",
    }
    return JsonResponse(response, status=200 if notification_sent else 202)


@require_http_methods(["GET", "PATCH"])
def profile_view(request):
    if not request.user.is_authenticated:
        return _error("Please log in to continue.", 401)
    if request.user.is_superuser or request.user.role not in (
        User.Role.SEEKER,
        User.Role.RECRUITER,
    ):
        return _error("Only job seekers and recruiters can manage their own profiles.", 403)
    if request.method == "GET":
        return JsonResponse({"user": _user_json(request.user)})

    try:
        data = _json_body(request)
    except ValueError as exc:
        return _error(str(exc))
    if not isinstance(data, dict):
        return _error("Profile details must be sent as a JSON object.")

    user = request.user
    name = str(data.get("name", user.get_full_name() or user.username)).strip()
    email = str(data.get("email", user.email)).strip().lower()
    company = str(data.get("company", user.company)).strip()
    password = str(data.get("password") or "")

    if len(name) < 2 or len(name) > 150:
        return _error("Enter a name between 2 and 150 characters.")
    if not email or len(email) > 150:
        return _error("Enter an email address of 150 characters or fewer.")
    if user.role == User.Role.RECRUITER and not company:
        return _error("Enter your company name.")
    if len(company) > 100:
        return _error("Company name must be 100 characters or fewer.")
    if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
        return _error("This email is already registered.", 409)

    previous_company = user.company
    user.first_name = name
    user.last_name = ""
    user.email = email
    user.username = email
    user.company = company if user.role == User.Role.RECRUITER else ""
    if password:
        user.set_password(password)

    try:
        if password:
            validate_password(password, user)
        user.full_clean()
        with transaction.atomic():
            user.save()
            if (
                user.role == User.Role.RECRUITER
                and previous_company != user.company
            ):
                Job.objects.filter(recruiter=user).update(company=user.company)
    except ValidationError as exc:
        return _error(" ".join(exc.messages))

    if password:
        update_session_auth_hash(request, user)
    return JsonResponse({"user": _user_json(user)})


@require_http_methods(["GET", "POST"])
def users_view(request):
    if not request.user.is_authenticated:
        return _error("Administrator access is required.", 401)
    if not request.user.is_superuser:
        return _error("Administrator access is required.", 403)
    if request.method == "GET":
        users = User.objects.exclude(is_superuser=True).order_by("role", "email")
        return JsonResponse({"users": [_user_json(user) for user in users]})
    try:
        data = _json_body(request)
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        role = str(data.get("role", ""))
        password = str(data.get("password", ""))
        company = str(data.get("company", "")).strip()
    except ValueError as exc:
        return _error(str(exc))
    valid_account_details = (
        len(name) >= 2
        and len(email) <= 150
        and role in (User.Role.SEEKER, User.Role.RECRUITER)
    )
    if not valid_account_details:
        return _error("Enter a name and a valid account type.")
    if role == User.Role.RECRUITER and not company:
        return _error("Recruiters need a company name.")
    if User.objects.filter(email__iexact=email).exists():
        return _error("This email is already registered.", 409)
    if len(password) < 8:
        return _error("Password must contain at least 8 characters.")
    user = User(username=email, email=email, first_name=name[:150], role=role, company=company)
    user.set_password(password)
    try:
        validate_password(password, user)
        user.full_clean()
        user.save()
    except ValidationError as exc:
        return _error(" ".join(exc.messages))
    return JsonResponse({"user": _user_json(user)}, status=201)


@require_http_methods(["PATCH", "DELETE"])
def user_detail_view(request, user_id):
    if not request.user.is_authenticated:
        return _error("Administrator access is required.", 401)
    if not request.user.is_superuser:
        return _error("Administrator access is required.", 403)
    user = User.objects.filter(pk=user_id, is_superuser=False).first()
    if not user:
        return _error("User not found.", 404)
    if request.method == "DELETE":
        user.delete()
        return JsonResponse({"ok": True})
    try:
        data = _json_body(request)
        name = str(data.get("name", user.get_full_name())).strip()
        email = str(data.get("email", user.email)).strip().lower()
        company = str(data.get("company", user.company)).strip()
        password = str(data.get("password", ""))
        suspended = data.get("suspended", not user.is_active)
    except ValueError as exc:
        return _error(str(exc))
    if len(name) < 2 or len(email) > 150:
        return _error("Enter a valid name.")
    if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
        return _error("This email is already registered.", 409)
    if user.role == User.Role.RECRUITER and not company:
        return _error("Recruiters need a company name.")
    user.first_name = name[:150]
    user.email = email
    user.username = email
    user.company = company if user.role == User.Role.RECRUITER else ""
    user.is_active = not bool(suspended)
    if password:
        user.set_password(password)
    try:
        if password:
            validate_password(password, user)
        user.full_clean()
        user.save()
    except ValidationError as exc:
        return _error(" ".join(exc.messages))
    return JsonResponse({"user": _user_json(user)})
