from django.core.management.base import BaseCommand

from hiring.models import Job, User


class Command(BaseCommand):
    help = "Create the local Hire demo accounts and sample jobs."

    def handle(self, *args, **options):
        admin, admin_created = User.objects.get_or_create(
            username="admin@hire.com",
            defaults={
                "email": "admin@hire.com",
                "first_name": "Admin",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if admin_created:
            admin.set_password("Admin@123")
            admin.save()

        recruiter, recruiter_created = User.objects.get_or_create(
            username="recruiter@hire.com",
            defaults={
                "email": "recruiter@hire.com",
                "first_name": "Riya Sharma",
                "role": User.Role.RECRUITER,
                "company": "Nova Tech",
            },
        )
        if recruiter_created:
            recruiter.set_password("Recruit@123")
            recruiter.save()

        seeker, seeker_created = User.objects.get_or_create(
            username="seeker@hire.com",
            defaults={
                "email": "seeker@hire.com",
                "first_name": "Aman Verma",
                "role": User.Role.SEEKER,
            },
        )
        if seeker_created:
            seeker.set_password("Seeker@123")
            seeker.save()

        sample_jobs = [
            {
                "title": "Frontend Developer",
                "company": "Nova Tech",
                "category": "IT",
                "location": "Remote",
                "job_type": "Full-time",
                "salary_min": 6,
                "salary_max": 10,
                "skills": ["React", "CSS", "JavaScript"],
                "description": (
                    "Build fast, accessible interfaces for our hiring products. "
                    "You will work closely with design and backend teams."
                ),
            },
            {
                "title": "Backend Engineer (Node.js)",
                "company": "CloudNest",
                "category": "IT",
                "location": "Hybrid",
                "job_type": "Full-time",
                "salary_min": 8,
                "salary_max": 14,
                "skills": ["Node.js", "Express", "PostgreSQL"],
                "description": (
                    "Design REST APIs, own database schemas and keep our services "
                    "reliable at scale."
                ),
            },
            {
                "title": "UI/UX Designer",
                "company": "Pixel Studio",
                "category": "Design",
                "location": "On-site",
                "job_type": "Full-time",
                "salary_min": 5,
                "salary_max": 9,
                "skills": ["Figma", "Prototyping", "Research"],
                "description": "Turn product problems into clear flows and polished interfaces.",
            },
            {
                "title": "Digital Marketing Intern",
                "company": "GrowthLoop",
                "category": "Marketing",
                "location": "Remote",
                "job_type": "Internship",
                "salary_min": 1,
                "salary_max": 2,
                "skills": ["SEO", "Content", "Analytics"],
                "description": (
                    "Support campaigns across social, email and search. "
                    "Great first role in marketing."
                ),
            },
            {
                "title": "Financial Analyst",
                "company": "Finwise",
                "category": "Finance",
                "location": "On-site",
                "job_type": "Full-time",
                "salary_min": 7,
                "salary_max": 12,
                "skills": ["Excel", "Modeling", "Reporting"],
                "description": "Prepare forecasts, monthly reports and investor-ready models.",
            },
            {
                "title": "Content Writer",
                "company": "Pixel Studio",
                "category": "Marketing",
                "location": "Remote",
                "job_type": "Part-time",
                "salary_min": 2,
                "salary_max": 4,
                "skills": ["Writing", "SEO", "Editing"],
                "description": "Write blog posts, case studies and landing page copy.",
            },
            {
                "title": "Data Analyst",
                "company": "CloudNest",
                "category": "IT",
                "location": "Hybrid",
                "job_type": "Full-time",
                "salary_min": 6,
                "salary_max": 11,
                "skills": ["SQL", "Python", "Power BI"],
                "description": "Turn raw product data into dashboards and decisions.",
            },
            {
                "title": "Graphic Designer",
                "company": "GrowthLoop",
                "category": "Design",
                "location": "On-site",
                "job_type": "Part-time",
                "salary_min": 3,
                "salary_max": 5,
                "skills": ["Photoshop", "Illustrator"],
                "description": "Create social, print and brand assets for multiple clients.",
            },
        ]
        for sample_job in sample_jobs:
            Job.objects.get_or_create(
                title=sample_job["title"],
                company=sample_job["company"],
                recruiter=recruiter,
                defaults={
                    "category": sample_job["category"],
                    "location": sample_job["location"],
                    "job_type": sample_job["job_type"],
                    "salary_min": sample_job["salary_min"],
                    "salary_max": sample_job["salary_max"],
                    "skills": sample_job["skills"],
                    "description": sample_job["description"],
                },
            )
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
