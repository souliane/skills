"""Serve the packaged ac-ui files for a Django project without staticfiles.

The view is open to anonymous visitors (a sign-in page needs its stylesheet under
``LoginRequiredMiddleware``) and runs outside any request transaction
(``ATOMIC_REQUESTS``): it reads only packaged files.
"""

from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.http import FileResponse, Http404, HttpRequest

from ac_ui.assets import CACHE_CONTROL, content_type, file_for


@login_not_required
@transaction.non_atomic_requests
def asset(_request: HttpRequest, path: str) -> FileResponse:
    found = file_for(path)
    if found is None:
        raise Http404(path)
    response = FileResponse(found.open("rb"), content_type=content_type(found))
    response["Cache-Control"] = CACHE_CONTROL
    response["X-Content-Type-Options"] = "nosniff"
    return response
