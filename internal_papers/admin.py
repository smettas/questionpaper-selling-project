from django.urls import reverse
from django.utils.html import format_html
from django.contrib import admin
from .models import FacultyAccess,PaperRequest,Assignment
class SuperOnly(admin.ModelAdmin):
    def has_module_permission(self,r):return r.user.is_superuser
    def has_view_permission(self,r,obj=None):return r.user.is_superuser
    def has_change_permission(self,r,obj=None):return r.user.is_superuser
    def has_add_permission(self,r):return r.user.is_superuser
    def has_delete_permission(self,r,obj=None):return False
@admin.register(FacultyAccess)
class AccessAdmin(SuperOnly):
    list_display=('user','enabled','physics','chemistry','biology','mathematics')
    search_fields=('user__username',)
@admin.register(PaperRequest)
class RequestAdmin(SuperOnly):
    list_display=('template','test_number','batch','exam_date','duration','studio_link')
    @admin.display(description='Paper Studio')
    def studio_link(self,obj): return format_html('<a href="{}">Review / generate</a>',reverse('internal_papers:final',args=[obj.pk]))
    change_list_template='internal_papers/admin_requests.html'
    def has_add_permission(self,r):return False
    def has_change_permission(self,r,obj=None):return False
@admin.register(Assignment)
class AssignmentAdmin(SuperOnly):
    list_display=('paper','section','faculty','count')
    def has_add_permission(self,r):return False
    def has_change_permission(self,r,obj=None):return False

# Retain the existing UserAdmin features but restrict management of users to superusers.
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from .protection import primary_id
User = get_user_model()
from django.contrib.auth import admin as auth_admin  # register Django UserAdmin before wrapping it
OriginalUserAdmin = type(admin.site._registry[User])

class ProtectedUserAdmin(OriginalUserAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser and super().has_module_permission(request)
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_view_permission(request,obj)
    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)
    def has_change_permission(self, request, obj=None):
        if not request.user.is_superuser: return False
        pid=primary_id()
        if pid is not None and obj is not None and obj.is_superuser and request.user.pk!=pid and obj.pk!=request.user.pk: return False
        if obj is not None and obj.pk==pid and request.user.pk!=pid: return False
        return super().has_change_permission(request,obj)
    def has_delete_permission(self, request, obj=None):
        if not request.user.is_superuser or (obj is not None and obj.pk==primary_id()): return False
        return super().has_delete_permission(request,obj)
    def delete_queryset(self, request, queryset):
        if queryset.filter(pk=primary_id()).exists(): raise PermissionDenied('Cannot delete protected account.')
        return super().delete_queryset(request,queryset)
    def save_model(self,request,obj,form,change):
        pid=primary_id()
        if pid is not None and request.user.pk!=pid and (obj.is_superuser or (change and User.objects.filter(pk=obj.pk,is_superuser=True).exists())):
            raise PermissionDenied('Only the primary superuser may grant or change superuser access.')
        return super().save_model(request,obj,form,change)

admin.site.unregister(User)
admin.site.register(User,ProtectedUserAdmin)
