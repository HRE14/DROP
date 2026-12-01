from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "DROP — Curation"
admin.site.site_title = "DROP curation"
admin.site.index_title = "Review queue"

urlpatterns = [
    path("curate/", admin.site.urls),
    path("account/", include("accounts.urls")),
    path("market/", include("market.urls")),
    path("", include("catalogue.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
