from django.contrib import admin, messages

from . import engine
from .models import Attempt, Enquiry, GrandTest, Promo, SeriesIndex, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "exam", "phone", "created_at")
    list_filter = ("exam",)
    search_fields = ("user__username", "user__first_name", "user__email", "phone")


@admin.register(GrandTest)
class GrandTestAdmin(admin.ModelAdmin):
    list_display = ("title", "exam", "subject", "starts_at", "ends_at", "duration_minutes", "questions", "published")
    list_filter = ("exam", "published")
    actions = ["fill_questions"]

    @admin.display(description="Questions")
    def questions(self, obj):
        return len(obj.question_ids or [])

    @admin.action(description="Fill with exam-pattern questions (OJAS Originals)")
    def fill_questions(self, request, queryset):
        for test in queryset:
            try:
                test.question_ids = engine.mock_ids(test.exam, test.subject or None)
                test.save(update_fields=["question_ids"])
                self.message_user(request, f"{test.title}: {len(test.question_ids)} questions added.")
            except ValueError as exc:
                self.message_user(request, f"{test.title}: {exc}", messages.ERROR)


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "kind", "exam", "score", "max_score", "submitted", "created_at")
    list_filter = ("kind", "exam", "submitted")
    search_fields = ("owner__username", "title")
    readonly_fields = [f.name for f in Attempt._meta.fields]


@admin.register(Promo)
class PromoAdmin(admin.ModelAdmin):
    list_display = ("title", "audience", "kind", "badge", "theme", "order", "active")
    list_editable = ("order", "active")
    list_filter = ("audience", "kind", "active")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "phone", "promo", "message", "handled")
    list_editable = ("handled",)
    list_filter = ("handled", "promo")
    search_fields = ("phone", "user__username", "user__first_name")


@admin.register(SeriesIndex)
class SeriesIndexAdmin(admin.ModelAdmin):
    list_display = ("key", "questions", "version", "built_at")
    fields = ("key", "questions", "version", "built_at")
    readonly_fields = fields
    actions = ["rebuild"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Rebuild test series now (after uploading questions)")
    def rebuild(self, request, queryset):
        from . import series
        version, n = series.build_index()
        self.message_user(request, f"Test series rebuilt from {n} questions (version {version}).")
