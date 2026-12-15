"""Django forms drawn with ac-ui fields: ``FORM_RENDERER = "ac_ui.forms.FormRenderer"``.

``{{ form }}`` then renders every field through the ``field`` component (label,
"(optional)" marker, hint, error, aria-invalid and aria-describedby), and
non-field errors as a danger notice. Needs "ac_ui" in INSTALLED_APPS.
"""

from django.forms.renderers import DjangoTemplates


class FormRenderer(DjangoTemplates):
    form_template_name = "ac_ui/forms/form.html"
    field_template_name = "ac_ui/forms/field.html"
