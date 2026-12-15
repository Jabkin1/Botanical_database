from __future__ import annotations

from urllib.parse import urlencode

from django.contrib.messages import get_messages
from django.templatetags.static import static
from django.urls import reverse
from jinja2 import Environment, pass_context, select_autoescape

from garden.i18n import translate


PATH_PARAMETERS = {
    "language": ("language",),
    "plant_edit": ("plant_id",),
    "seed_edit": ("harvest_id",),
    "seed_delete": ("harvest_id",),
    "title_image_file": ("image_id",),
    "edition_detail": ("edition_id",),
    "edition_docx": ("edition_id",),
    "edition_pdf": ("edition_id",),
    "user_update": ("user_id",),
}


def environment(**options):
    options.setdefault("autoescape", select_autoescape(("html", "htm", "xml")))
    env = Environment(**options)

    @pass_context
    def url_for(context, endpoint: str, **values):
        if endpoint == "static":
            return static(values.get("filename", ""))
        path_values = {}
        for key in PATH_PARAMETERS.get(endpoint, ()):
            if key in values:
                path_values[key] = values.pop(key)
        path = reverse(endpoint, kwargs=path_values or None)
        query = {key: value for key, value in values.items() if value is not None}
        if query:
            path = f"{path}?{urlencode(query, doseq=True)}"
        return path

    @pass_context
    def t(context, key: str):
        return translate(context.get("language", "cs"), key)

    @pass_context
    def get_flashed_messages(context, with_categories=False):
        request = context.get("request")
        if request is None:
            return []
        messages = list(get_messages(request))
        if with_categories:
            return [(message.tags or "info", str(message)) for message in messages]
        return [str(message) for message in messages]

    env.globals.update(url_for=url_for, t=t, get_flashed_messages=get_flashed_messages)
    return env
