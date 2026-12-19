# ac-ui (Python package)

The `ac_ui` package of the [ac-ui skill](https://github.com/souliane/skills/blob/main/ac-ui/SKILL.md): component templates,
Django template tags, `ac_ui.render()`, a standalone template engine for
FastAPI or any other framework, and the built CSS and JS.

```toml
dependencies = ["ac-ui @ https://github.com/souliane/skills/releases/download/ac-ui-v1.0.1/ac_ui-1.0.1-py3-none-any.whl"]
```

For `ac_ui.starlette.mount` (FastAPI, Starlette), add the extra: `ac-ui[starlette] @ <the same URL>`.

The wheel's hash, the commit pin and how to rebuild the wheel: [adopting.md](https://github.com/souliane/skills/blob/main/ac-ui/references/adopting.md).
Usage, rules and the component list are in [SKILL.md](https://github.com/souliane/skills/blob/main/ac-ui/SKILL.md).
