from django.urls import include
from paper_builder import selected_preview
from django.contrib import admin
from django.db import connection
from django.db.utils import DatabaseError
from django.http import HttpResponse
from django.urls import path

from paper_builder import views
from question_bank.upload import import_questions


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return HttpResponse("Database unavailable", status=503)
    return HttpResponse("OK")


urlpatterns = [
    path("internal-papers/", include("internal_papers.urls")),
    path('studio/', include('faculty_studio.urls')),
    # OJAS_NATIVE_API_V1
    path('api/mobile/v1/', include('native_api.urls')),
    path("test-patterns/", include("test_patterns.urls", namespace="test_patterns")),
    path("syllabus/", include("syllabus_builder.urls", namespace="syllabus_builder")),
    path("selected-question/<int:pk>/", selected_preview.selected_question, name="selected-question-preview"),
    path("", views.builder, name="builder"),
    path("questions/", views.browse_questions, name="browse-questions"),
    path("questions/<int:pk>/<str:kind>/", views.question_asset, name="question-asset"),
    path("download/", views.download, name="download"),
    path("health/", health, name="health"),
    path("admin/import-questions/", admin.site.admin_view(import_questions), name="import_questions"),
    path("admin/", admin.site.urls),
]
