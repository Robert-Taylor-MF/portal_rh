import json
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.serializers.json import DjangoJSONEncoder
from django.contrib.auth import get_user_model
from knowledge_base.models import Article
from documents.models import Manual
from .models import AuditLog
from .middleware import get_current_user

User = get_user_model()

def log_audit(action, instance, old_values=None, new_values=None):
    user = get_current_user()
    if not user or not user.is_authenticated:
        user = None

    AuditLog.objects.create(
        user=user,
        action=action,
        table_name=instance._meta.db_table,
        record_id=str(instance.pk),
        old_values=old_values,
        new_values=new_values
    )

def model_to_dict_safe(instance):
    from django.forms.models import model_to_dict
    try:
        data = model_to_dict(instance)
        # convert fields to string if not serializable
        for k, v in data.items():
            data[k] = str(v) if v is not None else None
        return data
    except Exception:
        return {"id": str(instance.pk)}

@receiver(post_save, sender=Article)
@receiver(post_save, sender=Manual)
@receiver(post_save, sender=User)
def audit_post_save(sender, instance, created, **kwargs):
    action = 'CREATE' if created else 'UPDATE'
    new_values = model_to_dict_safe(instance)
    log_audit(action, instance, new_values=new_values)

@receiver(post_delete, sender=Article)
@receiver(post_delete, sender=Manual)
@receiver(post_delete, sender=User)
def audit_post_delete(sender, instance, **kwargs):
    old_values = model_to_dict_safe(instance)
    log_audit('DELETE', instance, old_values=old_values)
