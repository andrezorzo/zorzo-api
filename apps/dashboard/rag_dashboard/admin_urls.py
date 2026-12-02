"""URL routes of the admin process (`DASH_ADMIN=on`): only the owner's admin under `/dash/admin/` (LLD "3.
Security", admin). The public process never loads this module."""

from data.admin import owner_site
from django.urls import path

urlpatterns = [path("dash/admin/", owner_site.urls)]
