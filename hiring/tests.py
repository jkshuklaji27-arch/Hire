import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Application, Job


User = get_user_model()


class AuthenticationTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.user = User.objects.create_user(
            username="existing@example.com",
            email="existing@example.com",
            password="SecurePass123",
            first_name="Existing User",
            role=User.Role.SEEKER,
        )

    def _csrf_token(self):
        self.client.get("/api/session/")
        return self.client.cookies["csrftoken"].value

    def test_login_accepts_email_and_starts_session(self):
        response = self.client.post(
            "/api/login/",
            data=json.dumps({"email": "EXISTING@example.com", "password": "SecurePass123"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self._csrf_token(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["email"], "existing@example.com")

    def test_register_creates_account_and_starts_session(self):
        response = self.client.post(
            "/api/register/",
            data=json.dumps({
                "name": "New Seeker",
                "email": "new@example.com",
                "password": "AnotherPass123",
                "role": User.Role.SEEKER,
                "company": "",
            }),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self._csrf_token(),
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(User.objects.filter(email="new@example.com").exists())
        self.assertEqual(response.json()["user"]["role"], User.Role.SEEKER)


class InterviewEmailTests(TestCase):
    def setUp(self):
        self.recruiter = User.objects.create_user(
            username="recruiter@example.com",
            email="recruiter@example.com",
            password="SecurePass123",
            first_name="Recruiter",
            role=User.Role.RECRUITER,
            company="Example Co",
        )
        self.seeker = User.objects.create_user(
            username="seeker@example.com",
            email="seeker@example.com",
            password="SecurePass123",
            first_name="Job Seeker",
            role=User.Role.SEEKER,
        )
        self.job = Job.objects.create(
            recruiter=self.recruiter,
            title="Python Developer",
            company="Example Co",
            category="IT",
            location=Job.Location.REMOTE,
            job_type=Job.JobType.FULL_TIME,
            salary_min=5,
            salary_max=9,
            description="Build backend services.",
        )
        self.application = Application.objects.create(
            job=self.job,
            seeker=self.seeker,
            status=Application.Status.SHORTLISTED,
        )
        self.client = Client(enforce_csrf_checks=True)

    def _login_with_csrf(self, user):
        self.client.get("/api/session/")
        token = self.client.cookies["csrftoken"].value
        response = self.client.post(
            "/api/login/",
            data=json.dumps({"email": user.email, "password": "SecurePass123"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)
        return self.client.cookies["csrftoken"].value

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_scheduling_sends_email_to_candidate_and_updates_application(self):
        token = self._login_with_csrf(self.recruiter)
        scheduled_date = (timezone.localdate() + timedelta(days=2)).isoformat()
        response = self.client.post(
            f"/api/applications/{self.application.pk}/interview/",
            data=json.dumps({
                "date": scheduled_date,
                "time": "10:30",
                "mode": "Online",
                "details": "https://meet.example.test/room",
                "notes": "Bring a portfolio.",
            }),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.seeker.email])
        self.assertIn("Python Developer", mail.outbox[0].subject)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.INTERVIEW)
        self.assertTrue(self.application.interview_notification_sent)

    def test_other_recruiter_cannot_schedule_interview(self):
        other = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="SecurePass123",
            role=User.Role.RECRUITER,
            company="Other Co",
        )
        token = self._login_with_csrf(other)
        response = self.client.post(
            f"/api/applications/{self.application.pk}/interview/",
            data=json.dumps({
                "date": (timezone.localdate() + timedelta(days=1)).isoformat(),
                "time": "09:00",
                "mode": "Online",
                "details": "https://meet.example.test/room",
            }),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(len(mail.outbox), 0)

    def test_candidate_cannot_download_another_candidates_resume(self):
        other = User.objects.create_user(
            username="other-seeker@example.com",
            email="other-seeker@example.com",
            password="SecurePass123",
            role=User.Role.SEEKER,
        )
        self.client.force_login(other)

        response = self.client.get(f"/api/applications/{self.application.pk}/resume/")

        self.assertEqual(response.status_code, 403)


class ProfileManagementTests(TestCase):
    def setUp(self):
        self.recruiter = User.objects.create_user(
            username="recruiter@example.com",
            email="recruiter@example.com",
            password="SecurePass123",
            first_name="Recruiter",
            role=User.Role.RECRUITER,
            company="Example Co",
        )
        self.seeker = User.objects.create_user(
            username="seeker@example.com",
            email="seeker@example.com",
            password="SecurePass123",
            first_name="Job Seeker",
            role=User.Role.SEEKER,
        )
        self.admin_user = User.objects.create_superuser(
            username="admin@example.com",
            email="admin@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.job = Job.objects.create(
            recruiter=self.recruiter,
            title="Python Developer",
            company="Example Co",
            category="IT",
            location=Job.Location.REMOTE,
            job_type=Job.JobType.FULL_TIME,
            salary_min=5,
            salary_max=9,
            description="Build backend services.",
        )
        self.client = Client()

    def test_seeker_can_update_profile_and_keep_session_after_password_change(self):
        self.client.force_login(self.seeker)

        response = self.client.patch(
            "/api/profile/",
            data=json.dumps({
                "name": "Updated Seeker",
                "email": "updated-seeker@example.com",
                "password": "ChangedPass2026!",
                "role": User.Role.ADMIN,
                "company": "Unrelated Company",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["role"], User.Role.SEEKER)
        self.assertEqual(response.json()["user"]["company"], "")
        self.assertEqual(self.client.get("/api/profile/").status_code, 200)

        self.client.logout()
        login_response = self.client.post(
            "/api/login/",
            data=json.dumps({
                "email": "updated-seeker@example.com",
                "password": "ChangedPass2026!",
            }),
            content_type="application/json",
        )

        self.assertEqual(login_response.status_code, 200)
        self.seeker.refresh_from_db()
        self.assertEqual(self.seeker.first_name, "Updated Seeker")
        self.assertEqual(self.seeker.username, "updated-seeker@example.com")

    def test_recruiter_company_update_renames_existing_job_posts(self):
        self.client.force_login(self.recruiter)

        response = self.client.patch(
            "/api/profile/",
            data=json.dumps({
                "name": "Updated Recruiter",
                "email": self.recruiter.email,
                "company": "New Company",
                "password": "",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.job.refresh_from_db()
        self.assertEqual(self.job.company, "New Company")
        self.assertEqual(response.json()["user"]["company"], "New Company")

    def test_profile_changes_reject_duplicate_email_addresses(self):
        self.client.force_login(self.seeker)

        response = self.client.patch(
            "/api/profile/",
            data=json.dumps({
                "name": "Updated Seeker",
                "email": self.recruiter.email,
                "company": "",
                "password": "",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 409)
        self.seeker.refresh_from_db()
        self.assertEqual(self.seeker.email, "seeker@example.com")

    def test_profile_endpoint_is_only_for_authenticated_seekers_and_recruiters(self):
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)

        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get("/api/profile/").status_code, 403)


class DjangoAdminTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="admin@example.com",
            email="admin@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.recruiter = User.objects.create_user(
            username="recruiter@example.com",
            email="recruiter@example.com",
            password="SecurePass123",
            role=User.Role.RECRUITER,
            company="Example Co",
        )
        self.seeker = User.objects.create_user(
            username="seeker@example.com",
            email="seeker@example.com",
            password="SecurePass123",
            role=User.Role.SEEKER,
        )
        self.job = Job.objects.create(
            recruiter=self.recruiter,
            title="Python Developer",
            company="Example Co",
            category="IT",
            location=Job.Location.REMOTE,
            job_type=Job.JobType.FULL_TIME,
            salary_min=5,
            salary_max=9,
            description="Build backend services.",
        )
        self.application = Application.objects.create(
            job=self.job,
            seeker=self.seeker,
        )
        self.client = Client()
        self.client.force_login(self.admin_user)

    def test_admin_home_lists_hiring_management_sections(self):
        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hire administration")
        self.assertContains(response, "Applications")
        self.assertContains(response, "Jobs")
        self.assertContains(response, "Users")

    def test_job_admin_actions_close_and_reopen_jobs(self):
        changelist_url = reverse("admin:hiring_job_changelist")

        response = self.client.post(changelist_url, {
            "action": "close_jobs",
            "_selected_action": [self.job.pk],
            "index": "0",
        })

        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertFalse(self.job.is_open)

        response = self.client.post(changelist_url, {
            "action": "mark_jobs_open",
            "_selected_action": [self.job.pk],
            "index": "0",
        })

        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertTrue(self.job.is_open)

    def test_application_admin_action_updates_application_status(self):
        response = self.client.post(
            reverse("admin:hiring_application_changelist"),
            {
                "action": "shortlist_applications",
                "_selected_action": [self.application.pk],
                "index": "0",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.SHORTLISTED)
