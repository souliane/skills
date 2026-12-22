# Testing and Tooling (Sections 18–19)

> Load when writing tests, setting up CI, or configuring linting.

---

## 18. Testing

### 18.1 House defaults

- DB tests: `django.test.TestCase`
- Shared setup: `setUpTestData()`
- Time mocking: `time_machine`
- Parametrization: `unittest_parametrize`

### 18.1a `on_commit` callbacks in `TestCase`

`TestCase` rolls each test back, so `transaction.on_commit()` callbacks never run. Wrap the call ([docs](https://docs.djangoproject.com/en/6.1/topics/testing/tools/#django.test.TestCase.captureOnCommitCallbacks)):

```py
with self.captureOnCommitCallbacks(execute=True) as callbacks:
    order.mark_paid()
self.assertEqual(len(callbacks), 1)
```

Do not switch to `TransactionTestCase` just for this.

### 18.2 Factory Boy: explicitness + traits

Non-negotiables:

- don't rely on factory defaults in tests
- default output includes only required fields
- nullable/optional fields are behind traits
- prefer `build()` unless persistence is required

> **Compatibility note:** Factory Boy's latest release (3.3.3) predates Django
> 5.2/6.0/6.1 and never formally declared support for them — an "add Django 5.2
> support" changelog entry has sat unreleased upstream. It works fine in
> practice against current Django, but don't cite it as officially compatible
> without checking upstream's release notes at adoption time.

Trait pattern:

```py
import factory
from factory.django import DjangoModelFactory


class UserFactory(DjangoModelFactory):
    class Meta:
        model = "accounts.User"

    email = factory.Sequence(lambda n: f"user{n}@example.com")

    class Params:
        is_admin = factory.Trait(is_staff=True, is_superuser=True)
        with_phone = factory.Trait(phone_number=factory.Faker("phone_number"))
```

### 18.3 Query regression tests

When performance matters, pick the hot endpoints and snapshot what they send to the database with [`inline-snapshot-django`](https://inline-snapshot-django.readthedocs.io/) (`uv add --dev inline-snapshot-django`). Prefer it to `assertNumQueries()`: a failure shows which query appeared, not only that the count moved.

```py
from django.test import TestCase
from inline_snapshot import snapshot
from inline_snapshot_django import snapshot_queries

from shop.models import Author, Book
from shop.service import catalogue


class TestCatalogue(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        for name in ["Ann", "Bo"]:
            Book.objects.create(title=f"by {name}", author=Author.objects.create(name=name))

    def test_catalogue_reads_authors_in_one_query(self) -> None:
        with snapshot_queries() as queries:
            rows = catalogue()

        assert len(rows) == 2
        assert queries == snapshot(["SELECT ... FROM shop_book INNER JOIN shop_author ON ... ORDER BY ... ASC"])
```

- Queries are fingerprinted: column lists and values become `...`. It catches an N+1 or a new join, not a wrong filter value, so keep asserting the result.
- `snapshot_cache_ops()` does the same for cache calls. Use it where hits and misses matter.
- Snapshot the hot paths, not every test: an ORM change rewrites every snapshot it touches.
- Snapshots are written when the tests run under pytest, not `manage.py test`. Review a change before accepting it (see `ac-python`).
- Or set `FETCH_RAISE` (6.1+) on the queryset under test, so an accidental lazy load raises `FieldFetchBlocked` at the access site instead of quietly inflating a count — see [`models-and-schema.md`](models-and-schema.md) §5.3
- `assertContains()` / `assertNotContains()` can be called more than once against the same `StreamingHttpResponse` (6.1+)

### 18.4 DRF tests

- permissions
- response shapes
- pagination contracts
- query shaping correctness

---

## 19. Tooling & DX enforcement

### 19.1 `pyproject.toml` only

- package manager: **uv**
- lint: **ruff**
- formatting: **ruff format**
- type checking: **ty** with `django-stubs` (19.3)
- pre-commit includes `django-upgrade`

### 19.2 CI safety rails

- run tests
- enforce migration rules (linear + pending migrations)
- enforce formatting/lint

### 19.3 Type checking: ty + `django-stubs`

- Type-check with **ty** and add `django-stubs` 6.1.3 or later as a dev dependency (`uv add --dev django-stubs`). ty then infers model types itself, with no plugin: fields, `id`/`pk`, foreign keys and `<fk>_id` ([ty: Django](https://docs.astral.sh/ty/features/third-party/django/)). In a check with ty 1.3 and Django 6.1, `objects` and querysets were typed as well.
- Two gaps to know: a foreign key declared with a string target (`ForeignKey("Author", ...)`) is not inferred, so annotate it (`author: models.ForeignKey[Author] = models.ForeignKey("Author", ...)`; Python 3.14+ evaluates annotations lazily, so no quotes are needed); reverse relations (`related_name`) are not recognised, so query them through the manager (`Book.objects.filter(author=author)`) where ty must check the result.
- If a Django name still does not resolve, list its module in `[tool.ty.analysis] allowed-unresolved-imports` with a one-line reason instead of silencing whole files.
- [Mantle](https://noumenal.es/mantle/) (`django-mantle`) is a different architecture rather than a typing add-on: business logic moves into type-safe classes decoupled from the ORM. It is not this skill's default, which keeps logic on the models.

```toml
[dependency-groups]
dev = ["django-stubs>=6.1.3", "ty"]

[tool.ty.environment]
python-version = "3.15"
```
