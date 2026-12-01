from django.urls import path

from . import views

app_name = "market"

urlpatterns = [
    path("", views.index, name="index"),
    path("sell/", views.sell, name="sell"),
    path("<int:pk>/<slug:slug>/", views.listing_detail, name="listing"),
]
