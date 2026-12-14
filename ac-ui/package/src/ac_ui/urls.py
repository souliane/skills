"""``path("", include("ac_ui.urls"))`` serves the ac-ui files at /ac-ui/<version>/."""

from django.urls import path

from ac_ui.assets import URL_PREFIX
from ac_ui.views import asset

app_name = "ac_ui"
urlpatterns = [path(f"{URL_PREFIX.lstrip('/')}<path:path>", asset, name="asset")]
