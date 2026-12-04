from django.urls import path

from pages import evals, sources, views

urlpatterns = [
    path("", views.activity_page, name="activity"),
    path("t/<str:trace_id>", views.trace_page, name="trace"),
    path("evals", evals.evals_page, name="evals"),
    path("sources", sources.sources_page, name="sources"),
]
