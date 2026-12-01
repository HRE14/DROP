from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

admin.site.site_header = "DROP — Curation"
admin.site.site_title = "DROP curation"
admin.site.index_title = "Review queue"

urlpatterns = [
    path("curate/", admin.site.urls),
    path("account/", include("accounts.urls")),
    path("market/", include("market.urls")),
    path("", include("catalogue.urls")),
]

# Uploaded images (artworks, portraits). Fine at DROP's size; move to a CDN later.
urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
