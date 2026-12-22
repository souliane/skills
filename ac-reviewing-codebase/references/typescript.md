# TypeScript — read when the reviewed repo is TypeScript

The phases, the rules and the gate are the same. This file says only what differs: where each measurement of
[`codebase-assessment.md`](codebase-assessment.md) Part 1 comes from, and which items of the manifest have nothing to
look at.

## Companions

- **A plugin for a platform** (it loads through a manifest, into somebody else's server or page): load that platform's
  plugin skill when one is installed, for example `ac-pi-roam-plugins` for a Pi Roam plugin. Check what you rely on
  against the docs of the platform version in `node_modules`.
- `ac-python` and `ac-django` stay unloaded unless the repo also holds Python.

## What `assess` says of a TypeScript repo

`cli.py assess` measures with ruff, `.coverage` and uv. With no Python in the tree its lint, complexity, coverage,
dependency and suppression lines are **absent measurements**, also where they print `0`. Only the TODO count is real.
Take the numbers from the repo's own tools instead, at the versions it pins, and never with a flag that writes.

**Run the repo's own gate first** (the `check`, `lint` or `test` script in `package.json`, and what CI runs), on the
commit under review, with the Node version in `engines`. A gate that is red at the reviewed commit is the first
finding, before any reading.

| Measurement | In TypeScript it means | Tool |
| --- | --- | --- |
| Lint violations | Rule violations by rule name | `biome check --reporter=json --max-diagnostics=<many> .` (group by `category`); the terminal report stops at 20, so never count its lines. ESLint: `eslint -f json .` |
| Type errors | No Python counterpart is this strict: read `tsconfig.json` for what is on (`strict`, `noUncheckedIndexedAccess`, …) | `tsc -p . --noEmit` |
| Complexity, size | Biome counts *cognitive* complexity, not cyclomatic; lines per function and per file are separate rules | Biome `complexity/noExcessiveCognitiveComplexity`, `noExcessiveLinesPerFunction`, `style/noExcessiveLinesPerFile` |
| Dead code | Unused files, exports and dependencies | `knip --no-progress`; unused locals and parameters are `tsc`'s (`noUnusedLocals`) |
| Duplication | Copied token runs only. The same rule in different words is § 2j's, by reading | `jscpd <folders>` |
| Coupling, circles | Circular imports and broken layer rules | `depcruise <folders>` with the repo's `.dependency-cruiser.*` |
| Test coverage | Lines, branches, functions | `node --test --experimental-test-coverage`, or `NODE_V8_COVERAGE=<dir>` and `c8 report` |
| Dependency staleness, holes | Packages behind, advisories, tampering | `npm outdated --json` (exit 1 means "some are behind"), `npm audit --json`, `npm audit signatures` |
| Suppressions | Comments: `biome-ignore`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `c8 ignore`, `node:coverage`. In the type system: `any`, `as`, `!` | `git grep` for the comments; Biome's `noExplicitAny`, `noNonNullAssertion`, `noUnsafeTypeAssertion` for the rest |
| TODO count | As in Python | `assess` |

## Reading them honestly

The splits of codebase-assessment.md § "Reading the numbers honestly" hold. Their TypeScript forms:

- **Measured vs skipped.** A Biome rule that is off reports nothing, and most are off by default: read `biome.json`
  before you call a `0` clean. dependency-cruiser without a rule for circles finds none. knip sees only what its
  `entry` globs reach, and `c8` counts a file no test loads only with `all: true`.
- **Coded vs uncoded.** `@ts-ignore`, `@ts-nocheck` and `biome-ignore lint:` silence whatever comes; `@ts-expect-error`
  and `biome-ignore lint/<group>/<rule>: <why>` name one thing. Report the first kind on its own.
- **Reach.** `@ts-nocheck`, `biome-ignore-all`, `/* eslint-disable */` and `node:coverage disable` cover a whole file.
- **Per-file-ignores** are Biome's `overrides[].includes`; **excluded trees** are `files.includes` with `!`, knip's
  `ignore*`, jscpd's `ignore`, the coverage `exclude`. Each is a § 3.14 item: justified in place, or a finding.
- **Tests.** Type assertions and `!` in tests are usually switched off on purpose; split test and source before
  quoting a total.
- **Code built before it runs.** When the tests run a bundle, coverage lands on the bundle unless source maps carry it
  back. Check that a source file you know is tested shows up before you trust the percentage.

## Where the checklist differs

| Item | For TypeScript |
| --- | --- |
| `0.8` | The companions above |
| `3.1`, `3.8` | n/a: the uv shebang, Typer and the single `scripts/cli.py` are this skill portfolio's Python conventions. The entry points to judge are the `scripts` in `package.json` |
| `3.3` | `tsc --noEmit` is the parse check |
| `3.6` licences | The `license` field of each installed package; one that names none is looked at by hand |
| `3.14` | The list above replaces `noqa`, `per-file-ignores` and the type-checker allowlists |
| `A.4` | The lens holds; the lock mechanics it cites are Django's. Ask the same of the store in use: is read-modify-write one transaction? |
| § 2h Python specifics | A barrel (`index.ts`) and the `exports` of `package.json` are the public surface; tests mirror the source tree |
