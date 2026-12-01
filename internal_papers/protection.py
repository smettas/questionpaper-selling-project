from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connections
from django.db.models.signals import pre_save, pre_delete
from django.dispatch import receiver
from .models import ProtectedSuperuser

User = get_user_model()

def primary_id(using='default'):
    # During installation/migration the table may not exist yet.
    if ProtectedSuperuser._meta.db_table not in connections[using].introspection.table_names():
        return None
    return ProtectedSuperuser.objects.using(using).filter(pk=1).values_list('user_id', flat=True).first()

@receiver(pre_save, sender=User, dispatch_uid='internal_protect_primary_flags')
def protect_flags(sender, instance, using, raw=False, **kwargs):
    if instance.pk is None or instance.pk != primary_id(using):
        return
    old = sender.objects.using(using).get(pk=instance.pk)
    if not (instance.is_active and instance.is_staff and instance.is_superuser) or instance.get_username() != old.get_username():
        raise PermissionDenied('The protected primary superuser must remain active, staff, superuser, and retain its username.')

@receiver(pre_save, sender=ProtectedSuperuser, dispatch_uid='internal_primary_immutable')
def protect_designation(sender, instance, using, **kwargs):
    if instance.pk != 1:
        raise PermissionDenied('Only one primary account is supported.')
    old = sender.objects.using(using).filter(pk=1).first()
    if old and old.user_id != instance.user_id:
        raise PermissionDenied('The primary account cannot be replaced through the application.')
    if not sender._meta.get_field('user').remote_field.model.objects.using(using).filter(pk=instance.user_id,is_active=True,is_staff=True,is_superuser=True).exists():
        raise PermissionDenied('Select an active existing superuser.')

@receiver(pre_delete, sender=ProtectedSuperuser, dispatch_uid='internal_primary_no_delete')
def protect_designation_delete(sender, instance, **kwargs):
    raise PermissionDenied('Primary account protection cannot be deleted through the application.')
