from django.urls import path

from pages import views

urlpatterns = [
    path("", views.activity_page, name="activity"),
    path("t/<str:trace_id>", views.trace_page, name="trace"),
]
