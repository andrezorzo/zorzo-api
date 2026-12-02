"""URL routes: the public pages live under `/dash/` (LLD "Dashboard pages")."""

from django.urls import include, path

urlpatterns = [path("dash/", include("pages.urls"))]
