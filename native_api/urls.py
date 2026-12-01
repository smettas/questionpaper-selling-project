from django.urls import path
from .views import login, endpoint
from internal_papers import mobile_portal, native_studio
urlpatterns = [path("internal-studio/<str:action>/", native_studio.endpoint), path("internal-access/", mobile_portal.capability), path("internal-browser/", mobile_portal.browser_login), path("internal-browser-logout/", mobile_portal.browser_logout), path('login/', login), path('<str:action>/', endpoint)]
