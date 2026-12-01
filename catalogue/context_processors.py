from django.conf import settings

from pathlib import Path

_STATIC = Path(settings.BASE_DIR) / "static"


def _asset_version():
    """Changes whenever the CSS or JS changes, so browsers never show a stale design."""
    try:
        return str(int(max((_STATIC / f).stat().st_mtime for f in ("css/drop.css", "js/drop.js"))))
    except OSError:
        return "1"


def site(request):
    return {"SITE_URL": settings.SITE_URL, "SHOW_SAMPLE_NOTE": settings.SAMPLE_CONTENT, "ASSET_VERSION": _asset_version(), "STATIC_EXPORT": settings.STATIC_EXPORT}
