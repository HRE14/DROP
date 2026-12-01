from django.urls import path

from . import views

app_name = "catalogue"

urlpatterns = [
    path("", views.home, name="home"),
    path("releases/<slug:slug>/", views.release_detail, name="release"),
    path("past-drops/", views.past_drops, name="past_drops"),
    path("makers/", views.makers_index, name="makers"),
    path("interviews/", views.interviews_index, name="interviews"),
    path("interviews/<slug:slug>/", views.interview_detail, name="interview"),
    path("about/", views.about, name="about"),
    path("<str:kind>/<slug:slug>/", views.maker_detail, name="maker"),
]
