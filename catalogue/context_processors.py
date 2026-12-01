from django.conf import settings


def site(request):
    return {"SITE_URL": settings.SITE_URL, "SHOW_SAMPLE_NOTE": settings.DEBUG}
