"""WSGI config for AquaTrack project."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "aquatrack.settings")
application = get_wsgi_application()
