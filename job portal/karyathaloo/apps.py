
from django.apps import AppConfig

class KaryathalooConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'karyathaloo'

    def ready(self):
        import karyathaloo.signals


