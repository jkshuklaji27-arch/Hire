from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Application, Job, User


admin.site.site_header = "Hire administration"
admin.site.site_title = "Hire admin"
admin.site.index_title = "Manage hiring accounts, jobs, and applications"


@admin.register(User)
class HireUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Hire profile", {"fields": ("role", "company")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Hire profile", {"fields": ("email", "role", "company")}),
    )
    list_display = ("username", "email", "role", "company", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name", "company")
    ordering = ("email",)


@admin.action(description="Mark selected jobs as open")
def mark_jobs_open(modeladmin, request, queryset):
    updated_count = queryset.update(is_open=True)
    modeladmin.message_user(request, f"{updated_count} job(s) marked as open.")


@admin.action(description="Close selected jobs")
def close_jobs(modeladmin, request, queryset):
    updated_count = queryset.update(is_open=False)
    modeladmin.message_user(request, f"{updated_count} job(s) closed.")


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "recruiter",
        "category",
        "location",
        "job_type",
        "salary_range",
        "is_open",
        "posted_at",
    )
    list_display_links = ("title",)
    list_editable = ("is_open",)
    list_filter = ("is_open", "category", "location", "job_type", "posted_at")
    search_fields = ("title", "company", "category", "recruiter__email")
    date_hierarchy = "posted_at"
    autocomplete_fields = ("recruiter",)
    list_select_related = ("recruiter",)
    readonly_fields = ("posted_at",)
    actions = (mark_jobs_open, close_jobs)
    fieldsets = (
        ("Role", {"fields": ("title", "company", "recruiter", "category")}),
        ("Employment", {
            "fields": (
                "location",
                "job_type",
                "salary_min",
                "salary_max",
                "is_open",
            )
        }),
        ("Description", {"fields": ("skills", "description")}),
        ("Posting", {"fields": ("posted_at",)}),
    )

    @admin.display(description="Salary range")
    def salary_range(self, job):
        return f"{job.salary_min}–{job.salary_max} LPA"


@admin.action(description="Move selected applications to In Review")
def mark_applications_in_review(modeladmin, request, queryset):
    updated_count = queryset.update(status=Application.Status.IN_REVIEW)
    modeladmin.message_user(
        request,
        f"{updated_count} application(s) moved to In Review.",
    )


@admin.action(description="Shortlist selected applications")
def shortlist_applications(modeladmin, request, queryset):
    updated_count = queryset.update(status=Application.Status.SHORTLISTED)
    modeladmin.message_user(
        request,
        f"{updated_count} application(s) shortlisted.",
    )


@admin.action(description="Reject selected applications")
def reject_applications(modeladmin, request, queryset):
    updated_count = queryset.update(status=Application.Status.REJECTED)
    modeladmin.message_user(
        request,
        f"{updated_count} application(s) rejected.",
    )


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "job",
        "seeker",
        "status",
        "applied_at",
        "interview_date",
        "interview_notification_sent",
    )
    list_filter = (
        "status",
        "interview_mode",
        "interview_notification_sent",
        "applied_at",
    )
    search_fields = (
        "job__title",
        "job__company",
        "seeker__email",
        "seeker__first_name",
        "seeker__last_name",
    )
    date_hierarchy = "applied_at"
    autocomplete_fields = ("job", "seeker")
    list_select_related = ("job", "seeker")
    readonly_fields = ("applied_at",)
    actions = (
        mark_applications_in_review,
        shortlist_applications,
        reject_applications,
    )
    fieldsets = (
        ("Application", {
            "fields": ("job", "seeker", "note", "resume", "status", "applied_at")
        }),
        ("Interview plan", {
            "fields": (
                "interview_date",
                "interview_time",
                "interview_mode",
                "interview_details",
                "interview_notes",
            )
        }),
        ("Email notification", {
            "fields": (
                "interview_notification_sent",
                "interview_notification_error",
            )
        }),
    )
