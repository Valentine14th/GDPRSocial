import os

from celery import Celery # type: ignore

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shynet.settings")

app = Celery("shynet")

app.config_from_object("django.conf:settings", namespace="CELERY")

app.autodiscover_tasks()

