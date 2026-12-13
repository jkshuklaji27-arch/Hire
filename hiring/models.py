from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        RECRUITER = "recruiter", "Recruiter"
        SEEKER = "seeker", "Job seeker"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.SEEKER)
    company = models.CharField(max_length=100, blank=True)

    REQUIRED_FIELDS = ["email"]


class Job(models.Model):
    class Location(models.TextChoices):
        REMOTE = "Remote", "Remote"
        ONSITE = "On-site", "On-site"
        HYBRID = "Hybrid", "Hybrid"

    class JobType(models.TextChoices):
        FULL_TIME = "Full-time", "Full-time"
        PART_TIME = "Part-time", "Part-time"
        INTERNSHIP = "Internship", "Internship"

    recruiter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=80)
    company = models.CharField(max_length=100)
    category = models.CharField(max_length=40)
    location = models.CharField(max_length=20, choices=Location.choices)
    job_type = models.CharField(max_length=20, choices=JobType.choices)
    salary_min = models.DecimalField(max_digits=5, decimal_places=1)
    salary_max = models.DecimalField(max_digits=5, decimal_places=1)
    skills = models.JSONField(default=list, blank=True)
    description = models.CharField(max_length=1000)
    posted_at = models.DateTimeField(auto_now_add=True)
    is_open = models.BooleanField(default=True)

    class Meta:
        ordering = ["-posted_at", "-id"]

    def __str__(self):
        return f"{self.title} at {self.company}"


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "Applied", "Applied"
        IN_REVIEW = "In Review", "In Review"
        SHORTLISTED = "Shortlisted", "Shortlisted"
        INTERVIEW = "Interview", "Interview"
        REJECTED = "Rejected", "Rejected"

    class InterviewMode(models.TextChoices):
        ONLINE = "Online", "Online"
        IN_PERSON = "In person", "In person"

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    seeker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="applications")
    note = models.CharField(max_length=500, blank=True)
    resume = models.FileField(upload_to="resumes/%Y/%m/", blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    applied_at = models.DateTimeField(auto_now_add=True)
    interview_date = models.DateField(null=True, blank=True)
    interview_time = models.TimeField(null=True, blank=True)
    interview_mode = models.CharField(max_length=12, choices=InterviewMode.choices, blank=True)
    interview_details = models.CharField(max_length=300, blank=True)
    interview_notes = models.CharField(max_length=500, blank=True)
    interview_notification_sent = models.BooleanField(default=False)
    interview_notification_error = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "seeker"],
                name="unique_application_per_job_seeker",
            )
        ]

    def __str__(self):
        return f"{self.seeker.email} - {self.job.title}"
