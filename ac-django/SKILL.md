---
name: ac-django
description: Django guidelines for Django 6.1 with a trailing Django 5.2 LTS section and optional DRF. Fat Models doctrine with migrations, transactions, security, testing, and tooling. Use when writing Django models, views, forms, serializers, migrations, tests, or reviewing Django code. Do NOT use for project-specific Django patterns (follow the project's own skill or agent instructions instead).
compatibility: python3. Knowledge-only skill with no external tool requirements beyond a Django codebase.
requires:
  - ac-python
paths:
  - "**/manage.py"
  - "**/admin.py"
  - "**/apps.py"
  - "**/forms.py"
  - "**/models.py"
  - "**/urls.py"
  - "**/views.py"
  - "**/migrations/*.py"
metadata:
  version: 0.5.1
  subagent_safe: true
---

# Django Guidelines (Django 6 · optional DRF)

**Targets:** Django **6.1** on Python **3.15** (Django 6.1.3 or later) · **Previous line:** Django **5.2 LTS** (trailing section) · **API:** DRF _when you choose it_

Unmarked text means Django 6.0; `(6.1+)` marks later additions; the trailing section lists what differs on 5.2 LTS.

## Canonical Sources

- Django docs index: <https://docs.djangoproject.com/en/6.1/>
- Django 6.1 release notes: <https://docs.djangoproject.com/en/6.1/releases/6.1/>
- Django 6.0 release notes — what unmarked content in this skill assumes: <https://docs.djangoproject.com/en/6.0/releases/6.0/>
- Django docs — fetch modes: <https://docs.djangoproject.com/en/6.1/topics/db/fetch-modes/>
- Django docs — migrating email to mailers: <https://docs.djangoproject.com/en/6.1/topics/email/#migrating-email-to-mailers>
- Django docs — squashing migrations: <https://docs.djangoproject.com/en/6.1/topics/migrations/#migration-squashing>
- Adam Johnson — `django-upgrade`: <https://adamj.eu/tech/2021/09/16/introducing-django-upgrade/>
- Adam Johnson — `django-linear-migrations`: <https://adamj.eu/tech/2020/12/10/introducing-django-linear-migrations/>
- Adam Johnson — Test for pending migrations: <https://adamj.eu/tech/2024/06/23/django-test-pending-migrations/>
- Adam Johnson — `inline-snapshot-django`: <https://adamj.eu/tech/2025/06/24/django-introducing-inline-snapshot-django/>
- Adam Johnson — Model field choices that can change without a migration: <https://adamj.eu/tech/2025/05/03/django-choices-change-without-migration/>
- Haki Benita — "How to Get Foreign Keys Horribly Wrong": <https://hakibenita.com/django-foreign-keys>
- Haki Benita — Reliable Django Signals (django-tasks-db production pattern): <https://hakibenita.com/django-reliable-signals>
- James Bennett — Fat Model / "no service layer" (default) + followup on breaking up god-methods: <https://www.b-list.org/weblog/2020/mar/16/no-service/> · <https://www.b-list.org/weblog/2020/mar/23/still-no-service/>
- James Bennett — "Litestar is worth a look" (reaffirms no-service-layer specifically for Django, while allowing it for less-opinionated frameworks): <https://www.b-list.org/weblog/2025/aug/06/litestar/>
- DabApps — model encapsulation (rule-carrying state changes go through model or manager methods): <https://www.dabapps.com/insights/django-models-and-encapsulation/>
- HackSoft Django Styleguide — the service-layer / `selectors.py` camp (one option, not this skill's default): <https://github.com/HackSoftware/Django-Styleguide>
- Django docs — Managers (row-level → model methods, table-level → manager/QuerySet methods): <https://docs.djangoproject.com/en/6.1/topics/db/managers/#adding-extra-manager-methods>
- Luke Plant — "Django Views — The Right Way" (functions over classes, anti-over-abstraction): <https://spookylukey.github.io/django-views-the-right-way/>
- Simon Crowe — "Django Service Layers: Beyond Fat Models vs. Enterprise Patterns" (argues for a simple function-based service layer; only the plain-function shape is used here): <https://simoncrowe.hashnode.dev/django-service-layers-beyond-fat-models-vs-enterprise-patterns>
- DRF docs: <https://www.django-rest-framework.org/>
- Factory Boy best practices: <https://github.com/camilamaia/factory-boy-best-practices>

## Reference Files (load as needed)

| File | Covers | When to load |
| --- | --- | --- |
| [`references/models-and-schema.md`](references/models-and-schema.md) | Models, fields, constraints, QuerySets, managers, ORM performance | Model changes, query optimization, schema design |
| [`references/transactions-and-migrations.md`](references/transactions-and-migrations.md) | Transactions, locking, idempotency, migration safety, FK index ops | Multi-step writes, migrations, schema changes |
| [`references/squashing-migrations.md`](references/squashing-migrations.md) | Squashing an app's migrations: regenerate and keep `replaces` (default), `squashmigrations`, or a `django_migrations` rewrite without `replaces`; refusing part-way databases; rollback | Shortening a long migration history that deployed databases already ran |
| [`references/views-and-templates.md`](references/views-and-templates.md) | Views, forms, templates, partials, HTMX, file uploads, i18n, middleware, management commands, connection pooling, reference snippets | View/template work, form handling, HTMX, uploads |
| [`references/background-and-infra.md`](references/background-and-infra.md) | Background tasks, security, settings, observability, caching, async | Tasks, deployment, logging, caching, async views |
| [`references/admin-and-drf.md`](references/admin-and-drf.md) | Django Admin, DRF serializers, viewsets, permissions, pagination, versioning | Admin customization, API endpoints |
| [`references/testing-and-tooling.md`](references/testing-and-tooling.md) | Testing, Factory Boy, tooling, DX enforcement | Writing tests, CI setup, linting |
| [`rules/README.md`](rules/README.md) | The prek hooks this skill ships, and how to grandfather existing violations | Adding the hooks to a repo |
| [`references/antipatterns.md`](references/antipatterns.md) | django-antipatterns.com tips, patterns | Code review, avoiding common mistakes |
| [`references/troubleshooting.md`](references/troubleshooting.md) | Common Django errors and fixes | Diagnosing migration, N+1, on_commit issues |

## Dependencies

Requires `ac-python` (declared via the `requires:` frontmatter field). This skill layers Django-specific rules on top of ac-python's generic Python guidelines — see "Overrides When Loaded Alongside ac-python" below.

## Overrides When Loaded Alongside ac-python

When both ac-django and ac-python are loaded, the following Django-specific rules take precedence over the generic Python guidelines:

| Topic | ac-python (generic) | ac-django (wins) |
| --- | --- | --- |
| Test base class | Plain pytest classes (`class TestFoo:`) | `django.test.TestCase` (or `TransactionTestCase` when needed) |
| Parametrization | `pytest.mark.parametrize` | `unittest_parametrize` |
| Test data factories | `build_...()` plain functions | Factory Boy with `DjangoModelFactory`, traits, `build()` / `create()` |
| Shared setup | pytest fixtures | `setUpTestData()` (class-level, faster for DB-backed tests) |
| Time mocking | not specified | `time_machine` (house default) |
| CLI entry points | standalone `typer` scripts | management commands on Django's `BaseCommand`: `add_arguments()` plus a typed `handle()`; `django-typer` only where the project already uses it |

All other ac-python guidelines (style, typing, OOP, imports, ruff config) apply unchanged in Django projects.

## Example: Adding a new model field

User says: "Add a postal_code field to the Address model"

1. Load [`references/models-and-schema.md`](references/models-and-schema.md) for field types and constraints
2. Load [`references/transactions-and-migrations.md`](references/transactions-and-migrations.md) for migration safety
3. Add the field with a DB constraint for any rule that must always hold (validators only for form/serializer feedback), and `db_index` if queried
4. Create migration, verify with `makemigrations --check`
5. Add factory trait for the new field in tests

## Prime Directives

### Django docs first (always)

- Use Django the way Django documents it.
- Prefer built-ins over dependencies unless Django has a clear documented gap.

### Fat Model is the default (not the only answer)

Fat models win for small and medium models — the default, not a dogma.

- Default home for business rules and invariants:
  - model instance methods (single-object behavior — Django's "row-level" home)
  - QuerySet/Manager methods (collection behavior — Django's "table-level" home)
- This matches the Django docs and James Bennett's "no service layer" position: the models, with their managers/querysets, _are_ the API other code talks to.
- No `services.py` for domain logic **by default**.
- No repository layer over the ORM: managers and querysets are the data API. Interfaces only at outside edges (`ac-python`, "Interfaces Only at Outside Edges").
- Fat models also suit coding agents: one model file holds the rules for its data. See `ac-python`, "Code that agents can work on".

Fat models stop being good once a model turns into a **god object**. A fat model is a model with rich, cohesive behavior over _its own_ data; a god object is one model that has accreted unrelated concerns and orchestration until no one can read it end to end. See "When a fat model becomes a god object" below for the signals and the escalation ladder — the escapes are _not_ a reflex service layer.

### Locality of behavior (anti-octopus)

- Co-locate behavior with:
  - the data (models/querysets)
  - the UI (partials inside the template that uses them)

### Coordination vs business logic

Allowed at boundaries (views/forms/serializers):

- sequencing calls
- selecting aggregate root objects
- calling one model/manager method or one `operations.py` function

Not allowed at boundaries:

- invariants
- workflow rules
- state transitions that define correctness

## Deprecation Watch (flagged in 6.1, removed in Django 2028)

Avoid writing new code against these:

- Flat `EMAIL_*` settings (`EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, etc.) are deprecated in favor of a `MAILERS` dict setting (mirrors `DATABASES`/`CACHES`); new code should not add to the flat settings.
- `mail.get_connection()`, and the `connection` / `fail_silently` / `auth_user` / `auth_password` arguments to the mail helpers — pass `using=` with a `MAILERS` alias instead.
- `QuerySet.select_related()` called with no arguments, and `ModelAdmin.list_select_related = True` — always pass explicit field names.
- `QuerySet.values_list(flat=True)` without an explicit field name.
- `Model.from_db()` implementations that do not accept the `fetch_mode` keyword argument.
- `None` as the right-hand side of an exact lookup on a `JSONField`, meaning the JSON scalar `null` — query with `JSONNull()` instead. Querying only: storing `None` still writes SQL `NULL` and is unaffected, as are key and index lookups.
- Double-dot template lookups (`{{ book..title }}`), which resolve to a lookup of the empty string.
- `django.db.transaction.savepoint()` — use `savepoint_create()`.
- The default HMAC algorithm for `salted_hmac()`/`base64_hmac()` flips from `sha1` to `sha256` — don't hardcode `sha1` expectations.

Django's 6.1 notes rename `RemovedInDjango70Warning` to `RemovedInDjango2028Warning`:
the releases once planned as 7.0 and 7.1 are now Django 2028 and 2029, and the
features above are removed in Django 2028.

## Project Layout & Boundaries

### Domain-first apps

- Split apps by domain capability, not by technical layer.
- Each app should be readable end-to-end.

### Public vs internal vs admin

- Separate public API/HTML surfaces from internal/admin surfaces.
- Prefer separate modules over one giant `views.py`.

### "core/" discipline

- **Allowed:** request-id middleware, logging helpers, settings checks, small shared base mixins
- **Forbidden:** hiding domain behavior "because it's shared"

### Naming

- Use business language.
- Prefer verb methods: `approve()`, `reject()`, `settle()`, `cancel()`.

## Settled Style Conventions

If the project documents a different convention (its contributing guide, its own skill or agent instructions), follow the project. Otherwise:

- **Optional reverse one-to-one:** catch the specific exception — `try: place.restaurant` / `except ObjectDoesNotExist:`. Never `except AttributeError`. No `hasattr`/`getattr` guards for attributes the type already declares; narrow the type instead (see `ac-python`).
- **Fetch-if-present:** `obj = qs.first()` then `if obj is None:`. Not `exists()` followed by `first()` — that is two queries with a gap between them. Use `exists()` only when the object itself is not needed.
- **Nullable serializer fields:** on a `ModelSerializer`, let `null=True` on the model drive `allow_null`; do not repeat it. Fields declared explicitly on the serializer get no inference — set `allow_null=True` (and `required=False` where it applies) there.

Do not ask the user about these. If existing code consistently does otherwise, match it and mention the difference once.

## Fat Model Doctrine (where logic lives)

### Placement table (strict)

| Concern | Home | Notes |
| --- | --- | --- |
| invariants, transitions, domain calculations | model methods | "tell, don't ask" |
| collection logic | QuerySet methods | chainable |
| workflow across models, one model owns the others | method on that root model | ladder rung (c) |
| workflow across models, no owner | plain function named after it, `app/operations.py` | ladder rung (d); a class only when steps share state |
| graph loading | QuerySet methods | `for_api()`, `for_list()`, `with_*()` |
| request validation | forms / DRF serializers | boundary validation |
| authorization | views / DRF permissions | check early |
| rendering | templates / serializers | no DB access |

### Encapsulate mutation

Expose domain methods that: validate state → perform mutation → persist changes → schedule side effects safely (after commit).

Encapsulation rule that keeps fat models honest ([DabApps](https://www.dabapps.com/insights/django-models-and-encapsulation/)): **state changes that carry a rule** (a status transition, fields that must change together, related rows created together, side effects, bulk writes) **live in a model or manager/QuerySet method**; views, tasks and commands call that method and never set those fields or call `save()`, `create()`, `update()` or bulk operations themselves. A ModelForm or DRF serializer may save validated plain input, and the view may add request values through the documented hooks (`form.instance.x = ...` in `form_valid`, `serializer.save(x=...)` in `perform_create`). Once creating or updating carries a rule, the serializer's `create()`/`update()` or the form's `save()` calls the model or manager method. Tests may build instances directly. This is what makes "fat model" mean "the model owns its invariants", not "the model has lots of code".

### When a fat model becomes a god object

Fat models are good for small/medium models. The rule does not scale to a model that has swallowed unrelated concerns. Treat the following as **god-object signals** — when two or more fire on one model, stop adding to it and climb the escalation ladder below:

- **Size:** model class body over ~200 LOC, or more than ~15-20 public methods.
- **Mixed domains:** methods on one model touch concerns that aren't that model's own data (e.g. `Order` with billing-provider calls _and_ shipping-label generation _and_ loyalty-points math).
- **Orchestration in `save()`:** `save()`, or a method on a model that is not their root (rung c), drives a multi-step workflow across other models / calls external APIs — the "cancelling a billing agreement updates a half-dozen other things in one method" smell.
- **Method count by responsibility:** clusters of methods that obviously belong to different responsibilities (a `User` that is also auth, also profile, also billing, also feature-flagging).
- **Tests scream:** unit-testing one method forces you to set up half the schema, or a single test module for one model grows unmanageable.

A long model that is still entirely about _its own_ data and reads cleanly is **not** a god object — don't refactor for LOC alone. The trigger is mixed concerns / orchestration, not size by itself.

### Escalation ladder (climb only as far as a signal forces you)

Each rung has a **WHEN**. Take the lowest rung that fixes the signal — do not skip to a service layer.

- **(a) QuerySet / Manager methods.** _WHEN:_ the logic is collection- or table-level (filtering, aggregation, bulk state changes, alternate constructors like `Account.objects.create_trial()`). This is the first place table-level logic goes — Django's own guidance. Most "the model is getting fat" pressure is really table-level logic that belongs here, not on the instance.

- **(b) Split the model along the bounded context.** _WHEN:_ the signals are _mixed domains_ / _method-count-by-responsibility_ on a single model — the model is doing several jobs that are really _separate aggregates_. **Split the model** (and often the app) — e.g. pull `Subscription`/`Invoice` out of a god `Account`. Splitting apps by domain capability is the real scaling move; see "Domain-first apps" above.
  - Do not cut one model into abstract mixins (`BillingMixin`, `AuditMixin`) to shrink the file: its rules then live in several files for one table. Abstract mixins are for behaviour shared by several models (`TimestampedMixin`).

- **(c) A method on the aggregate root.** _WHEN:_ the work spans several models but one of them is the natural root — the others hold a foreign key to it and are never changed without it (`Loan.close()` updates the loan, creates its `LedgerEntry` and schedules the notification). Put the workflow on that model as a method that calls the other models' own methods, inside one `transaction.atomic()`. The god-object signals above still apply to the root.

- **(d) Plain functions named after the workflow, or a processor class when steps share state.** _WHEN:_ the work **orchestrates several models** and no model owns it — the cross-aggregate / `save()`-doing-orchestration signals. Breaking the over-complex method up, not relocating the mess (see also Bennett's follow-up).
  - Default form: **plain module-level functions** in the app (e.g. `app/operations.py`) named after the workflow, that take the participating objects as arguments, do the sequencing inside one `transaction.atomic()`, and schedule side effects via `on_commit`. This is the general rule from `ac-python` ("Behaviour Lives With the Data It Owns"): functions over classes when there is no state to hold (Luke Plant).
  - `operations.py` only sequences model and manager calls: no invariants, no direct field writes. A function there that touches a single model is a review finding — it moves onto that model (rung c or the model's own methods).
  - Reach for a **dedicated processor/handler class** only when there genuinely is multi-step state to carry across the orchestration (a builder, a multi-phase import). Name it for the operation (`OrderCheckoutProcessor`) and keep the invariants on the models it drives — the processor sequences, the models still own correctness.
  - This rung is _coordination_, not a domain service layer: it calls model/manager methods, it does not re-implement the business rules that live on them.

- **(e) Service layer — last resort, external-API orchestration only.** _WHEN:_ the orchestration is dominated by **talking to the outside world** (Stripe, AWS, a third-party API) and the sequencing/error-handling/retry of those calls is the actual complexity. Then a `services.py` _scoped to that external integration_ is fine.
  - Constraint: `services.py` holds **no DB business logic / no invariants** — those still live on the models. The service orchestrates external calls and hands results to model/manager methods.
  - This is deliberately the top of the ladder: a general "all business logic goes in `services.py`" layer (the HackSoft / enterprise pattern) is a real, defensible style, but it is **not** this skill's default — it trades the model-as-API for a parallel layer, and for most apps the rungs above cover the need. Adopt a project-wide service layer only as an explicit, documented team decision, not as a default reflex when one model got fat.

**Companion reads (`selectors.py`).** Independently of the write-side ladder, complex cross-model **read** operations (reporting/dashboards) that don't belong on any one QuerySet can live in `selectors.py` returning typed DTOs. Selectors are read-only; they never mutate.

## Review Checklists

### Domain rules / Fat Model

- [ ] business rules live on models/querysets (the default home)
- [ ] boundaries only orchestrate
- [ ] no rule-carrying field writes / `save()` / bulk ops in views, tasks or commands; forms and serializers save plain validated input only
- [ ] no god-object: a model showing the god-object signals has climbed the escalation ladder rather than just growing

### ORM performance

- [ ] no N+1
- [ ] queryset shaped for serializer/template needs
- [ ] constraints/indexes reviewed

### Transactions and side effects

- [ ] multi-step write flows wrapped in `atomic()`
- [ ] side effects scheduled via `on_commit`

### Migrations

- [ ] linear migrations enforced (one leaf per app — `django-linear-migrations` or manual review)
- [ ] `makemigrations --check` passes
- [ ] migration safe/reviewable
- [ ] a squash that deletes migration files keeps `replaces` until every database has recorded it and refuses part-way databases before `migrate` (without `replaces`: names its backup, row-count, schema-diff, rewrite and rollback plan) — see [`references/squashing-migrations.md`](references/squashing-migrations.md)
- [ ] comments-as-code (per ac-python): no signature-echo docstring, no inline comment restating the RunPython body — a data migration's intent is its function name, not a 6-line docstring

### Tasks

- [ ] idempotent
- [ ] enqueued after commit

### Security

- [ ] authz checked early
- [ ] CSRF preserved
- [ ] CSP configured correctly

### Architectural Health (Module-Level)

Apply to **full files** touched by the diff, not just changed lines:

- [ ] Fat Model is the default: business logic on models/querysets, not in views/commands/CLI
- [ ] views and management commands only orchestrate — no invariants, no workflow rules
- [ ] no god-module (single file mixing unrelated concerns) and no god-object (single model that has accreted unrelated concerns / multi-model orchestration)
- [ ] multi-model workflows are placed as the placement table says (rungs c and d), never in `save()`
- [ ] no complexity rule suppressions (`C901`, `PLR09xx`) in `pyproject.toml`
- [ ] `services.py` (if present) is scoped to external API orchestration (Stripe, AWS) and holds no DB business logic — a project-wide service layer is a documented team decision, not the default

### Testing

- [ ] traits used for nullable/optional data
- [ ] tests explicit about preconditions
- [ ] hot paths snapshot their queries (`inline-snapshot-django`)

## Enforcement via prek

Four conventions ship as prek hooks: `ac-django-no-pytest-django-db`, `ac-django-testcase-no-pytest-parametrize`, `ac-django-no-complexity-suppressions` and `ac-django-no-pyproject-complexity`. Setup, grandfathering and the review-only conventions are in [`rules/README.md`](rules/README.md).

## Previous line: Django 5.2 LTS

Django 5.2 is the LTS, in extended support until April 2028, so it is still what
a lot of production code runs. Everything above targets Django 6. This section is
the diff.

### What Django 6 has that 5.2 does not

| Capability | Django 6 | On 5.2 instead |
| --- | --- | --- |
| Template partials | Native `{% partialdef %}` / `{% partial %}` | `django-template-partials` |
| Background tasks | Native `django.tasks` (`@task`, `.enqueue()`) | Celery / Huey / RQ |
| CSP | Native CSP middleware + `SECURE_CSP` | `django-csp` |
| Fetch modes (6.1+) | `QuerySet.fetch_mode()` | Explicit `select_related()` / `prefetch_related()` |
| DB-level `on_delete` (6.1+) | `DB_CASCADE` / `DB_SET_NULL` / `DB_SET_DEFAULT` | Python-level `on_delete` only |
| Multiple mailers (6.1+) | `MAILERS` | Flat `EMAIL_*` settings |
| Squashing a squash | `squashmigrations` accepts a squashed migration | Turn the earlier squash into a normal migration first (delete its replaced files, remove `replaces`) |

### Upgrading

- Run `django-upgrade` before any manual refactor.
- Track each shim in an issue rather than a `TODO` comment (the ruff config flags those): switch `@shared_task` → `@task` and `.delay()` → `.enqueue()`; remove `{% load partials %}`; replace `django-csp` with the built-in CSP middleware.
- Django 5.2 supports Python 3.10–3.14 and does not run on 3.15: use Python 3.14
  and `ac-python`'s previous-line section. Django 6.x needs Python 3.12+.
- Type checking is unchanged: `django-stubs` 6.1.3 also covers Django 5.2.
