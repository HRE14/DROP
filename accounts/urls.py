from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.account, name="account"),
    path("sign-in/", views.sign_in, name="sign_in"),
    path("check-your-email/", views.check_email, name="check_email"),
    path("sign-in/<str:token>/", views.verify, name="verify"),
    path("sign-out/", views.sign_out, name="sign_out"),
    path("follow/<int:maker_id>/", views.toggle_follow, name="follow"),
    path("reminders/pause/<str:token>/", views.pause_reminders, name="pause_reminders"),
]
