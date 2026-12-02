"""URL routes: the public pages live under `/dash/` (LLD "Dashboard pages"). The error handlers are the
dashboard's own, which set no cookie (`pages.errors`)."""

from django.urls import include, path

urlpatterns = [path("dash/", include("pages.urls"))]

handler400 = "pages.errors.bad_request"
handler403 = "pages.errors.permission_denied"
handler404 = "pages.errors.page_not_found"
handler500 = "pages.errors.server_error"
