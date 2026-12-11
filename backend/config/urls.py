from django.urls import path

from api import views

urlpatterns = [
    path("api/plan", views.plan_route),
    path("api/geocode", views.geocode_suggest),
    path("", views.health),
]
