from django.urls import path

from . import views


urlpatterns = [
    path("session/", views.session_view, name="api-session"),
    path("login/", views.login_view, name="api-login"),
    path("register/", views.register_view, name="api-register"),
    path("logout/", views.logout_view, name="api-logout"),
    path("profile/", views.profile_view, name="api-profile"),
    path("jobs/", views.jobs_view, name="api-jobs"),
    path("applications/", views.applications_view, name="api-applications"),
    path(
        "applications/<int:application_id>/resume/",
        views.resume_view,
        name="api-application-resume",
    ),
    path(
        "applications/<int:application_id>/status/",
        views.application_status_view,
        name="api-application-status",
    ),
    path(
        "applications/<int:application_id>/interview/",
        views.interview_view,
        name="api-interview",
    ),
    path("users/", views.users_view, name="api-users"),
    path("users/<int:user_id>/", views.user_detail_view, name="api-user-detail"),
]
