from django.apps import AppConfig

class InternalPapersConfig(AppConfig):
    name = 'internal_papers'
    def ready(self):
        from . import protection  # register model signals
