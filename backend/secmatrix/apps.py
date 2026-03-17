from django.apps import AppConfig


class SecmatrixConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'secmatrix'
    app_name = 'secmatrix'
    verbose_name = "SecMatrix"

    def ready(self):
        # Import tardio para evitar import circular
        from .startup import on_startup
        on_startup()

        # Register signals to auto-invalidate pentest stats
        from .signals import register_signals
        register_signals()


def after_migrate(**kwargs):
    # Aqui o BD já está migrado
    # e você pode criar dados iniciais de forma idempotente
    from django.contrib.auth.models import Group
    Group.objects.get_or_create(name="Padrão")
