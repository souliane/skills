# OOP and Design

## Data Models Are First-Class Citizens

Avoid passing raw dicts or tuples across module boundaries. Model your domain with classes.

```python
# bad
def process(data: dict) -> dict:
    return {"total": data["price"] * data["qty"], "sku": data["sku"]}


# good
@dataclass(frozen=True)
class LineItem:
    sku: str
    price: Decimal
    qty: int

    @property
    def total(self) -> Decimal:
        return self.price * self.qty
```

Use `@dataclass`, `NamedTuple`, or `pydantic.BaseModel` depending on the use case:

| Use case | Recommended |
| --- | --- |
| Immutable value objects | `@dataclass(frozen=True)` or `NamedTuple` |
| Mutable domain models | `@dataclass` |
| External data parsing / validation | `pydantic.BaseModel` |
| DB row mapping | framework-specific (SQLAlchemy, Django ORM, etc.) |

---

## Factories Named `build_...`

Factory functions that construct a model instance are named `build_<model>`:

```python
def build_line_item(
    sku: str = "SKU-001",
    price: Decimal = Decimal("9.99"),
    qty: int = 1,
) -> LineItem:
    return LineItem(sku=sku, price=price, qty=qty)
```

This naming is deliberate: it distinguishes construction helpers from domain operations (`create`, `register`, `submit`) which may have side effects.

---

## Behaviour Lives With the Data It Owns

Behaviour that reads or changes one object's data is a method on that object.
Behaviour that coordinates several objects is a method on the object that owns
the others, when there is one; otherwise it is a plain module-level function
named after what it does. Write a class only to hold state
or for polymorphism, never as a namespace for functions.

```python
# bad — module-scope function taking a dict
def calculate_discount(order: dict) -> Decimal: ...


# good — method on the domain object
class Order:
    def calculate_discount(self) -> Decimal: ...
```

Module-scope functions are also the right shape for:

- Workflows across several objects that no single object owns (`transfer(source, target, amount)` between two accounts)
- Pure utilities with no domain state (`parse_date`, `slugify`, `truncate`)
- Adapters / glue code at integration boundaries

---

## Interfaces Only at Outside Edges

No ports-and-adapters layer by default. Define a `typing.Protocol` only at an
edge to the outside world that has, or will soon have, more than one
implementation (a payment provider, a code forge, a message bus), or that tests
must replace. Never wrap your own models or ORM behind repository classes: the
extra layer is one more place to read and change for every feature, with
nothing to swap.

```python
class PaymentGateway(Protocol):
    def charge(self, amount: Decimal, token: str) -> ChargeResult: ...
```

---

## `@property` and `@cached_property` for Derived Attributes

Do not compute derived values in `__init__` and store them as plain attributes. Use `@property` so derivation is transparent, or `@cached_property` when computation is expensive:

```python
# bad
class Invoice:
    def __init__(self, lines: list[LineItem]) -> None:
        self.lines = lines
        self.total = sum(l.total for l in lines)  # stale if lines mutates


# good
class Invoice:
    def __init__(self, lines: list[LineItem]) -> None:
        self.lines = lines

    @property
    def total(self) -> Decimal:
        return sum((line.total for line in self.lines), Decimal(0))
```

Use `@cached_property` when the computation is deterministic and expensive, and the object is not mutated after construction:

```python
from functools import cached_property


class ReportData:
    def __init__(self, rows: list[Row]) -> None:
        self.rows = rows

    @cached_property
    def summary(self) -> Summary:
        return compute_expensive_summary(self.rows)
```

---

## Best Practices

### UTC timezone-aware datetimes

Always use timezone-aware `datetime` objects in UTC. Never use naive datetimes.

```python
from datetime import datetime, UTC

# bad
now = datetime.now()

# good
now = datetime.now(UTC)
```

If the project uses `arrow` or `pendulum`, follow its equivalent pattern — but always UTC-aware.

### Top-level imports only

All `import` statements must be at the top of the file. No function-level imports.

```python
# bad
def process() -> None:
    import json  # forbidden

    ...


# good (always at top)
import json

# good: costly to import and needed on one path only, loaded on first use
lazy import pandas


def process() -> None: ...
```

No `try...except ImportError` compatibility guards:

```python
# bad
try:
    import ujson as json
except ImportError:
    import json

# good — pick one and add it as a proper dependency
import ujson as json
```

### Straightforward solutions only

Pick the direct path. If a clean solution does not exist, reconsider the design before resorting to a workaround.

Do not fight third-party frameworks. If a framework provides a lifecycle hook, use it. If it expects a certain structure, follow it.

### Concurrency: pick the primitive, not the habit

"Reach for `multiprocessing` to escape the GIL" is no longer the only answer.

- **asyncio** for I/O-bound concurrency; plain threads for blocking I/O a library
  gives you no async API for.
- **Free-threaded CPython** is officially supported (PEP 779). The single-threaded
  penalty is now roughly 5-10%, and the specialising interpreter is enabled in that
  build. C-extension support is still uneven, so measure your own dependencies
  before adopting it.
- **`concurrent.interpreters`** (PEP 734) gives each interpreter its own GIL inside
  one process — CPU-bound parallelism without the pickling cost of processes.
- **`multiprocessing`** stays the answer when you need OS-level isolation, or a
  dependency that is not safe under free threading.

### Project layout: `src/` layout

```text
src/
  mypackage/
    __init__.py
    models.py
    api.py
tests/
  test_models.py    # mirrors src/mypackage/models.py
  test_api.py
```

Prefer `src/` layout to avoid accidental imports of the source tree without installation.
