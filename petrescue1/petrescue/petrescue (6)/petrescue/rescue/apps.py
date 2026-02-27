from django.apps import AppConfig


class RescueConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'rescue'

    def ready(self):
        from . import signals  # noqa: F401
