"""Shared fixtures for the ac-ui tests.

Django is configured once for the whole run, the way a project that installs
the package would: ``ac_ui`` in INSTALLED_APPS, its URLs, and the ac-ui form
renderer. ``ac_ui.engine.ensure_settings`` then leaves these settings alone.
"""

from types import ModuleType

import django
import pytest
from _ac_ui import load_cli
from django.conf import settings

if not settings.configured:
    settings.configure(
        DEBUG=False,
        USE_TZ=True,
        USE_I18N=False,
        SECRET_KEY="ac-ui tests only",  # ruff: ignore[hardcoded-password-func-arg] - a throwaway key for the test settings
        ALLOWED_HOSTS=["testserver"],
        INSTALLED_APPS=["django.contrib.contenttypes", "ac_ui"],
        ROOT_URLCONF="ac_ui.urls",
        TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}],
        FORM_RENDERER="ac_ui.forms.FormRenderer",
    )
    django.setup()


@pytest.fixture(scope="session")
def cli() -> ModuleType:
    return load_cli()
