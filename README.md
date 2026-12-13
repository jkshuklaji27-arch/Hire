# Hire – Job Portal (Django)

Django backend (accounts, jobs, applications, PDF resumes, interview emails) serving the Hire frontend.

## Project structure

```
hire/
├── manage.py
├── requirements.txt
├── hire_project/        # settings, root urls, wsgi/asgi
├── hiring/              # app: models, API views, admin, tests, seed_demo command
├── templates/           # index.html, about.html
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── images/          # b1–b4.jpeg banners
└── media/               # uploaded resumes (git-ignored)
```

## Run locally (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/ (do not open the HTML files directly; Django serves them).
About page: /about/ · Django admin: /django-admin/

## Demo accounts

- Admin: `admin@hire.com` / `Admin@123`
- Recruiter: `recruiter@hire.com` / `Recruit@123`
- Job seeker: `seeker@hire.com` / `Seeker@123`

## API (all under /api/)

`session/`, `login/`, `register/`, `logout/`, `profile/`, `jobs/`, `applications/`, `applications/<id>/resume/`, `applications/<id>/status/`, `applications/<id>/interview/`, `users/`, `users/<id>/`

Job seekers and recruiters can update their own name, email, and password from the **My profile** page; recruiters can also update their company name. User administration is restricted to staff through Django admin at `/django-admin/`.

## Interview emails

Dev mode prints emails in the terminal. For real delivery set `DJANGO_EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`.

## Deployment notes

Set `DJANGO_DEBUG=0`, a strong `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`; run `python manage.py collectstatic`; use a production database and HTTPS. Change the demo passwords.

## Tests

```powershell
python manage.py test hiring
```
