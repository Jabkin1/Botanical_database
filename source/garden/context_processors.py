from django.middleware.csrf import get_token

from garden.i18n import translate
from garden.models import CLIMATE_ZONES


def garden_context(request):
    language = request.session.get("language", "cs")
    return {
        "language": language,
        "current_user": getattr(request, "garden_user", None),
        "csrf_token": get_token(request),
        "climate_zones": CLIMATE_ZONES,
        "t": lambda key: translate(language, key),
    }
