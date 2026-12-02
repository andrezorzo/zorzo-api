"""The WSGI application gunicorn serves (`rag_dashboard.wsgi:application`)."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rag_dashboard.settings")
application = get_wsgi_application()
