from django.apps import AppConfig


class AssignmentConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "assignment"

    def ready(self):
        # Importing the signals module registers the receivers.
        from . import signals  # noqa: F401
