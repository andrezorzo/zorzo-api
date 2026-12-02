"""The WSGI application gunicorn serves (`rag_dashboard.wsgi:application`).

The budget's cap and cutoff are read here, once, after the application loads (F02-T08): an invalid value
stops the served process, as an invalid limits file stops the API, while management commands (`migrate`,
`collectstatic`, `retention`) never read them.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rag_dashboard.settings")
application = get_wsgi_application()

from pages.budget import budget_limits  # noqa: E402  (needs the apps loaded above)

budget_limits()
