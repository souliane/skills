# Review Phases 2-4 — read during the corresponding review phase

Detailed checklists for content review, technical review, and quality review. Load this file when entering Phase 2 of the review workflow.

## Phase 2 — Content Review

### 2.1 Duplication & Diverged Copies

- Search for **semantic** duplication across all reviewed skills' markdown files. Two paragraphs saying the same thing in different words count as duplication — not just identical text.
- **Prefer inter-skill dependency over duplication.** When two skills share knowledge, put it in one skill and make the other declare a dependency.
- **Guard agnosticism.** A generic/framework skill must not absorb project-specific details. **Ask the user if in doubt.**
- **Diverged copies** are the most dangerous form: grep for distinctive phrases and compare versions across files. If they differ, one is stale.
- **Cross-cutting rules** (rules that apply to ALL skills) need a dedicated shared reference file rather than being duplicated in each skill.

### 2.2 Conciseness & Length Reduction

- Every sentence must earn its place. Remove filler, redundant explanations, over-qualification.
- **Actively reduce skill length.** Shorter skills get read and followed; long skills get skimmed.
- Never sacrifice completeness for brevity — the goal is concise AND complete.
- **Resolve conflicts.** When two instructions contradict each other, determine which is correct and delete the other.

### 2.3 Self-Sufficiency & Knowledge Placement

- Check the user's **personal config files** for content that **belongs in the skill itself**.
- Common misplacements: guardrails → skill's `SKILL.md`; troubleshooting → `references/troubleshooting.md`; patterns → playbooks.
- **Skills must ask for what they need.** If a skill requires user-specific info, it must check memory/config and ask if not found.

**Active promotion from personal config (Non-Negotiable):**

During every review, **read the user's personal config and memory files end-to-end**. Classify each entry:

| Category | Action |
| --- | --- |
| Guardrail / "do this, not that" | Promote to skill |
| Troubleshooting entry | Promote to `references/troubleshooting.md` |
| Workflow pattern | Promote to playbook or skill workflow |
| User preference (formatting, tone) | Keep in personal config |
| Environment-specific fact (paths, credentials) | Keep in personal config |
| "Safety net" duplicate | Keep — verify skill source is up to date |

### 2.3b Cross-Repo Memory Scan (Non-Negotiable)

Skills reference code repos. Each code repo may have agent memory files containing guardrails and patterns that belong in skills.

1. Discover referenced repos from Phase 1 § 1.4 (Managed Assets Inventory, defined in SKILL.md).
2. Find memory directories for each repo.
3. Read and classify each memory file using the table from § 2.3.
4. **Privacy gate before promotion.** Check if target skill is public — generalize internal details.
5. Promote and clean up.
6. Report: files scanned, promoted, kept, deleted as stale.

### 2.4 Skill ↔ Repo Config Boundary (Non-Negotiable)

- **Do not copy rules from a repo's agent instruction files into skill files.** Reference them instead.
- **When a skill adds extra detail**, reference the repo file for the base rule.
- **Duplication is tolerated ONLY when fully acknowledged** with source attribution.

### 2.5 Information Boundaries

- Generic/framework skills must not contain project-specific or proprietary details.
- **Active scan (non-negotiable).** Grep all reviewed skill files for project names, product names, customer names, internal hostnames. Any hit in a generic skill is a blocker.

### 2.6 Knowledge Consolidation (Buried Playbook Problem)

Critical knowledge frequently gets buried in project-specific troubleshooting sections. The agent violates a rule not because it disagrees, but because it never sees it.

**Remediation:** Promote within the skill, move up the abstraction layer, pair prohibitions with positive procedures, cross-reference both directions.

### 2.7 Cross-References

- Verify all cross-references are accurate.
- **Programmatic verification:** extract relative paths from markdown links and verify targets exist on disk.

### 2.8 No Personal or Hardcoded Paths

- Grep all skill files for: hardcoded home directories, personal repo names, hardcoded usernames.
- Replace with env vars or placeholders.

### 2.9 Guardrail Classification

Classify each Non-Negotiable rule:

- **Domain guardrail** — encodes knowledge the model will never learn from training data. **Never relax.**
- **Model-limitation guardrail** — compensates for current model weaknesses. **Review periodically.**

### 2.10 Multi-Layer Skill Overlap & Promotion (Non-Negotiable)

When a skill ecosystem spans multiple layers (open-source → shared overlay → personal config), **actively promote knowledge upward**:

1. **Personal → Shared overlay.** Knowledge in personal config files that would benefit colleagues belongs in the team/project overlay. Promote guardrails, patterns, and troubleshooting entries that are not user-specific.
2. **Shared overlay → Open-source core.** Knowledge in a private overlay that is not project-specific belongs in the open-source skill or tool. Strip proprietary details (customer names, internal URLs, team-specific processes) and generalize.
3. **Detection:** For every entry in personal config or overlay-specific files, ask: "Is this portable? Would someone outside my team benefit from this?" If yes, promote it.
4. **Clean up after promotion.** Remove the personal/overlay copy once the content lives in the right layer. Keep cross-references if the personal copy added project-specific detail on top of the promoted generic rule.

---

## Phase 3 — Technical Review

### 3.1 Script Language & Conventions

- **Shell → Python assessment.** Shell scripts with non-trivial logic are candidates for Python conversion.
- **Python script standards.** Use: uv shebang, uv inline metadata, Typer for CLI.
- **Ask before converting** existing scripts.

### 3.2 Pre-Commit Hooks

- Audit existing hooks. Are there enforceable patterns that lack hooks?
- Verify hook file patterns correctly match intended files.
- **Co-location:** When a skill moves, its hooks move with it.

### 3.2b Cross-Repo Infrastructure Harmonization

Compare `.pre-commit-config.yaml`, `pyproject.toml`, `.editorconfig`, and utility scripts across repos. See `references/repo-management.md` § Infrastructure Audit for the full workflow.

### 3.3 Script Verification

- Python: `python3 -m py_compile <file>`, verify imports resolve.
- Shell: `bash -n <file>`.
- Do NOT run scripts with side effects.

### 3.4 Hook Scripts (Agent Platform Hooks)

Verify agent platform hook scripts are correct and functional. Check event types match intended trigger points.
Fix a faulty trigger or missing command for already-agreed behavior under Rule 9. Route inactive hooks whose intended use needs a decision through Rule 17.

### 3.5 Code Quality & Simplification

- **Dead code.** Look for unused functions, unreachable branches, and commented-out blocks. Verify they serve no intended use and remove them when safe under Rule 9.
- **Dormant code.** List and route findings under Rule 17. In an interactive review, record unresolved items as queued for Phase 5.2 in the evidence for `3.5d`.
- **Complexity.** Flag functions >50 lines or with 3+ nesting levels.
- **Test quality.** Verify tests cover important paths, not just happy path.
- **Readability.** Meaningful names, consistent conventions, self-explanatory code.
- **Comments as code — one line, or none (report, never gate).** Every comment the change ADDS is one line carrying a non-obvious *why*. A multi-line block narrating what the code below already says is a finding; the fix is a rename or a split, not shorter prose. Legitimate exceptions (threat model, protocol quirk, measured constant) are judged, not banned. Grep the diff for runs of 3+ consecutive comment lines and for docstrings that merely echo the signature. Judge only what the change adds — rewriting pre-existing comments is unrelated churn. Never propose a lint rule or CI gate on comment length; advisory warnings are the ceiling (see SKILL.md Rule 16).
- **Factorization (Non-Negotiable).** One home and one entry point per concept, judged by [`codebase-assessment.md`](codebase-assessment.md) § 2j. A copy, a hand-copied constant or list, or a second entry point the change adds is a finding.
- **Fallbacks are code smells (Non-Negotiable).** Code that tries multiple approaches ("if this fails, try that") hides real issues. Stick to one way of doing things. Fallbacks are especially common in agent-generated code — agents workaround for hours with dirty hacks instead of fixing the root cause. Flag every fallback and ask: "Why does the primary path fail? Fix that instead."
- **Legacy compatibility shims are code smells.** Check deprecated aliases, backward-compatibility wrappers, and re-exports for consumers and compatibility commitments. Route inactive shims through Rule 17. For an active shim whose status is undecided, ask in Phase 5.2 whether consumers still need it or it can be removed. The default for an active shim is to remove it unless the user explicitly says to keep it. If removal requires deprecation, propose a timeline.

### 3.5b Promote Plugin/Overlay Wrappers to Core Backends (Non-Negotiable)

When the codebase has a plugin or overlay architecture with **typed core backend protocols** — one protocol per external system (code host, CI service, issue tracker, chat notifier, error tracker), usually collected in a `protocols` module — every plugin/overlay method that performs platform-API work belongs on a core backend, not on the plugin.

**A plugin method is a promotion candidate when its body contains any of:**

- HTTP calls (`urllib.request`, `requests`, `httpx`, `aiohttp`, raw `socket`).
- Platform CLI shellouts (`gh`, `glab`, `slack-cli`, `notion-cli`, `sentry-cli`, `aws`, `gcloud`).
- Platform SDK clients (`Github(...)`, `gitlab.Gitlab(...)`, `WebClient(...)` for Slack, `boto3.client(...)`).
- File parsing of well-known platform formats (GitLab MR JSON, GitHub PR API responses, Slack event payloads).

**Promotion rule.** A plugin method that wraps a platform API is duplication waiting to drift — a second plugin will reimplement it differently, the API behavior will silently diverge, and pagination/auth/error handling will be missing in at least one copy. The fix:

1. **Identify the matching core protocol.** If one already exists (e.g., `IssueTracker.get_issue` for "fetch issue title"), the plugin method should delegate to it.
2. **If no matching protocol exists**, propose adding one — and gate the proposal on at least 2 plugins needing the same wrapper, or 1 plugin + a clear reuse case.
3. **Move the implementation** behind the backend, then delete the plugin override (or shrink it to a thin delegator).

**Detection grep (run during the audit):**

```bash
# Inside the plugin/overlay source root:
rg -nP '\b(urllib|requests|httpx)\.(request|get|post|put|delete|urlopen)\b|subprocess\.run.*\b(gh|glab|slack|notion|sentry-cli|aws|gcloud)\b' \
   src/<plugin_pkg>/
```

Any hit inside a method that the core extension API names (e.g., overlay base classes, plugin interfaces) is a finding.

**Worked example.** A plugin's `get_issue_title(url)` calls `urllib.request.Request(api_url)` with a `PRIVATE-TOKEN` header for GitLab and `subprocess.run(["gh", "issue", "view", ...])` for GitHub. The core protocol already exposes `IssueTracker.get_issue(url)` with the same intent. Recommendation: change the default `OverlayMetadata.get_issue_title()` to delegate to `IssueTracker.get_issue(url).get("title", "")` and delete the plugin override.

**Why this is not just "factorization" (§ 2j).** Factorization catches a copy once a second one exists. This check catches duplication across the **plugin boundary**, where the core has already provided a typed extension API but the plugin author either didn't know about it or grew the wrapper organically before the protocol existed. The first instance looks legitimate; the second instance is the pattern.

### 3.6 Security Review

- No hardcoded secrets. Grep all files for tokens, passwords, API keys.
- No unsafe shell patterns (unquoted variables, `eval` on user input).
- No destructive operations without confirmation.
- No instructions that bypass safety (`--no-verify`, disable SSL).
- Input from outside (files, feeds, web pages, model answers) is data: no injection, no path out of its folder, no unsafe deserialising.
- Each process and token can do only what it needs.
- What can't be undone has a way back: a backup right before it, and a restore that was tried.
- A failure shows as a failure, never as an empty or wrong figure.
- **Supply chain license compatibility.** Check every dependency's license.

### 3.7 CLI vs MCP Tool Preference

Prefer native CLI tools over MCP when available. Grep for `mcp__` references and check for CLI equivalents.

### 3.8 Single CLI Entrypoint per Skill (Non-Negotiable)

Each skill with scripts must have exactly one `scripts/cli.py` using Typer.

### 3.9 Sub-Agent Safety Classification

Check each skill's `subagent_safe` metadata field. A skill is safe for sub-agents only if it is pure methodology with no dependency on shell functions, MCP tools, env vars, or running services.

### 3.10 Test Coverage & Quality

- Flag scripts without tests.
- Verify existing tests pass.
- **Integration-first check.** Happy paths = integration tests; unit tests = edge cases and error branches.
- **Test conciseness.** Flag: copy-pasted tests (use parametrize), repeated setup (use fixtures), over-mocking.
- **A test must not mock the behaviour it names.** A test that patches the unit under test — or the one collaborator carrying the logic being asserted — passes against code that never ran, and stays green through a rewrite of the very thing it claims to cover. Judge *what* each mock replaces, not how many there are (that is the conciseness bullet above): mock the unstoppable externals — network, clock, third-party subprocess — and let the named behaviour execute.
- **A regression test must fail against the un-fixed code.** A test added alongside a bugfix guards nothing if it stays green when the fix is reverted. Confirm it would go red on the pre-fix behavior — mentally trace it against the old code path, or actually revert the fix and watch it fail. This is the anti-vacuous pairing already described for behavioral evals (see [`ai-eval-review.md`](ai-eval-review.md) § "Pass / fail / no-op — the anti-vacuous pairing"), applied to ordinary deterministic tests.

### 3.10b Behavioral Coverage for Non-Deterministic Behavior (Suggest, Don't Enforce)

Deterministic test coverage (§ 3.10) only reaches what a code path *does*. It cannot reach what a **skill** instructs an agent to do, or whether an **AI-evaluated, non-deterministic** behavior actually holds at runtime — those are graded by *behavioral evals*, not unit tests. When the reviewed portfolio contains skills (`SKILL.md` files) or runtime behavior that depends on what an LLM agent says or invokes, **suggest** behavioral-eval coverage:

- **Per-skill embedded evals.** A skill that encodes a rule ("route founding to the free service, not a DIY form") can carry co-located eval specs that prove a compliant trajectory actually follows it. Look for an `evals/` (or `eval/scenarios/`) directory next to the skill. Absent → *suggest* adding one for the skill's load-bearing rules.
- **Upper-level integration AI evals.** Cross-skill / cross-overlay behavior (routing, which skill set loads for a given task, end-to-end handoffs) is graded by integration scenarios that exercise the real selection logic, not a single skill in isolation. Absent for behavior that has bitten before → *suggest* it.

This is a **suggestion, conditional, and non-enforcing** (see Rule 13). Read [`references/ai-eval-review.md`](ai-eval-review.md) for the full mechanism (EvalSpec, pass/fail/no-op matchers, anti-vacuous fixtures, regression + generalization axes, the LLM judge, the deterministic/scenario layering) so the finding names a concrete shape — not a vague "add tests." **Do not** propose it when the repo already has an eval/behavioral-test mechanism of its own; align with that one instead of layering a second.

### 3.11 Upstream First

Look for opportunities to contribute upstream instead of maintaining custom workarounds.

### 3.12 CLI Structure, Entrypoints & Naming Coherence (Non-Negotiable)

Every codebase has entrypoints — CLI commands, API endpoints, module paths, file hierarchies. These are the public interface of the project. Incoherence here creates confusion and maintenance debt.

**CLI commands:**

- **Naming convention.** Are commands consistently named? Pick one style (verb, noun, verb-noun) and stick with it across all commands. Inconsistent naming (e.g., `check` vs `show-config` vs `run_tests`) is a finding.
- **Argument naming.** Are flags consistent across subcommands? If one command uses `--root` for a directory path and another uses `--path`, that's a finding. Same concept = same flag name.
- **Help text.** Does every command and flag have a help string? Is the help discoverable (`--help` at every level)?
- **Exit codes.** Consistent exit mechanism. Don't mix `raise SystemExit()` with `raise typer.Exit()` or `sys.exit()`. Pick one pattern.
- **Subcommand organization.** Are related commands grouped? Is the command tree shallow enough to discover? Deep nesting (3+ levels) without good reason is a finding.

**Module paths and file hierarchy:**

- **Directory structure.** Does the file hierarchy mirror the logical structure? Are files where you'd expect them?
- **Naming coherence.** Are modules, directories, and files named consistently? Same naming convention (kebab-case dirs, snake_case modules, etc.) throughout.
- **Single entrypoint per skill/package.** One CLI entrypoint (`cli.py`), one main module, one `__init__.py` that exports the public API. A second, competing entry point is a [`codebase-assessment.md`](codebase-assessment.md) § 2j finding.
- **Private vs public.** Functions/classes not intended for external use should be prefixed with `_`. Public functions that are only called internally are a finding.
- **Whole-tree organization → § 2h.** This block focuses on entrypoint/CLI coherence. The full file-hierarchy assessment — cohesion/scoping, misplaced files, root clutter, god-module splits, flat-vs-nested balance, test-mirrors-source, and the concrete prioritized `from -> to` reorganization moves — lives in [`codebase-assessment.md`](codebase-assessment.md) § 2h (Phase A), fed by the cheap tree signals in that file's Part 1. Run it for any reorganization finding heavier than a single misplaced entrypoint.

**Cross-repo coherence:**

- When multiple repos in the portfolio have CLIs, verify they follow the same conventions: same argument names for the same concepts, same output formats, same exit code semantics.
- Flag gratuitous differences between sibling CLIs.

### 3.13 Documentation Freshness (Non-Negotiable)

- **Check that docs match code.** README, BLUEPRINT, generated API docs, architecture diagrams — verify they reflect current state. Stale docs that describe removed features or outdated CLI commands are findings.
- **Auto-generation hooks.** For documentation that should be auto-generated (API docs, CLI help, diagram renders), verify the generation hook exists in pre-commit or CI. Missing auto-generation = finding.
- **Detect manual maintenance debt.** If docs are manually maintained and frequently drift from code, recommend adding auto-generation. Propose specific hooks (e.g., `typer-cli generate` for CLI docs, mermaid pre-commit for diagrams).

### 3.14 Silenced Quality Signals (Non-Negotiable)

Hunt for manually suppressed code quality signals — these represent deliberate decisions to hide problems.

- **Lowered coverage thresholds.** Check `fail_under` values, `--no-cov` usage.
- **Suppressed lint rules.** Grep for `# noqa`, `# type: ignore`, `# pragma: no cover`. Each must be justified.
- **Excluded files from pre-commit.** Check `exclude:` patterns — justified or deferred?
- **Relaxed per-file-ignores.** Check broad patterns in ruff config. To test whether a rule is stale, remove it from the config block and run the full `ruff check <glob>` — not `ruff check --select <rule>`, which ignores the project's `preview` and `select = ["ALL"]` config and produces false "stale" results. A rule is stale only if zero violations surface when the full project config runs with that rule removed.
- **Missing hooks.** Compare against the infrastructure baseline.
- **Stale type-checker allowlists.** `ty`/`mypy`/`pyright` allowlists for unresolved imports accumulate — third-party libs get proper stubs over time. Test each entry by removing it and re-running the type checker; zero new errors = stale.
- **Companion skill violations.** When `ac-python` or `ac-django` are loaded, verify the codebase follows their conventions (integration-first testing, fat models, proper typing, correct manager usage).

### 3.14b Ratchet a Structural Rule onto Grandfathered Debt

When a structural rule — an import contract, a complexity bound, a "no raw HTTP outside this module" check — has many pre-existing violations, neither a big-bang cleanup nor a warn-only check is ideal: the cleanup is risky and a warn-only check never converges. Prefer a deterministic check with a committed baseline *count* that can only decrease — new violations fail CI, and the baseline is lowered as cleanup proceeds until it reaches zero. Recommend this shape when a rule is worth enforcing but has too many existing violations to fix at once.

### 3.15 Override Contract Verification (Non-Negotiable)

For overlay/plugin architectures with composed classes (e.g., `OverlayMetadata`, `OverlayConfig`), verify that every method the overlay defines actually overrides a base class method with the same name. Concrete check:

```bash
# List overlay methods (excluding private):
grep -n 'def ' <overlay>/overlay/*.py | grep -v '__'
# For each, verify the name exists on the base class:
grep -n 'def <method_name>' <core>/overlay.py
```

A method on the subclass with no match on the base class can leave the caller invoking the base class no-op. Use the Rule 9 and Rule 17 routing in SKILL.md § 1.6 to distinguish a broken override from an inactive extension that needs a decision. Bulk renames (MR→PR, sync→fetch) are the #1 cause of broken overrides: one side gets renamed, the other doesn't, and tests pass because they test each side in isolation.

### 3.16 Routing Completeness After Skill Extraction (Non-Negotiable)

When a skill is extracted from another (e.g., `e2e` from `test`), verify the routing infrastructure was updated. Use the Rule 9 and Rule 17 routing in SKILL.md § 1.6 for missing routes.

1. **Keyword maps.** Check `_AGENT_TASK_KEYWORDS` — the extracted skill's keywords must move to their own entry, not stay on the parent.
2. **Phase maps.** Check `_PHASE_TO_SKILL` — the extracted skill needs its own phase entry.
3. **Agent definitions.** Check `agents/*.md` — there must be an agent that lists the extracted skill in its `skills:` frontmatter.
4. **Orchestrator routing.** Check the orchestrator's keyword→agent table — extracted skill keywords must route to the correct agent.
5. **Keyword overlap.** Both parent and child should not trigger on the same keywords — the parent should drop the extracted keywords.
6. **`subagent_safe` consistency.** If the skill is `subagent_safe: false`, it must NOT appear only on agents that are sub-agents with no main-conversation path.

### 3.17 Minimal Configurable & Pluggable Surface (Non-Negotiable)

Judge the surface a change **adds**. The question is not "is this codebase's total surface small" — it is "does this change widen a setting or an extension point, and is the widening earned?"

Surface is paid per implementation and per call site, not once at the definition. An abstract member added to serve one subclass is a tax on every other subclass, present and future, and it is paid again at every implementation written after it. A flag read in four places is not two states but up to four interacting ones, and only some of them get tested. A base class whose contract is wide stops being changeable at all — every change to it breaks every implementer, so it ossifies at whatever shape the earliest implementations happened to need. Regression risk is the symptom; the disease is a surface nobody can move.

**A setting or config value:**

- **Can the behaviour be derived instead of configured?** A setting whose correct value is always computable from something already known is a bug with a knob on it. Remove it.
- **How many places read it?** Every additional reader is a behaviour that can diverge from the others. Prefer one reader that resolves the setting into a value the rest of the code consumes.
- **Is the type the narrowest that expresses the variation?** A free-form string where three values are legal is wider than an enum, and the extra width is entirely failure modes.
- **Does one flag gate several unrelated behaviours?** That is a coupling wearing a setting's clothes. Split it, or remove the need for it.
- **Is any combination of values invalid?** Then the surface is already too wide — make the invalid state unrepresentable instead of validating it at runtime.

**An abstract class, Protocol, hook, or plugin contract:**

- **Is every abstract member required by every implementation?** One that only a single implementation fills meaningfully does not belong on the base — push it down into that implementation, or into a separate, narrower protocol.
- **Is the contract the narrowest shape that expresses the variation?** A single `resolve(x) -> y` beats five lifecycle hooks whenever the five are only ever called in one order.
- **What does the base force implementations to know?** Internal types, ordering rules and lifecycle details leaked into the contract are things that can never change afterwards.
- **Is a minimal correct implementation short?** If the smallest useful subclass is long, the base is pushing work onto implementers that it should be doing itself.
- **Can an implementation stay silent about what it does not care about?** Defaults covering the common case are what keep a contract narrow in practice.

**Refactor triggers.** These are prescriptions, not observations — when one fires, fix it in this review (Rule 9) rather than recording it.

| Symptom | Fix |
| --- | --- |
| The surface grew to accommodate one caller | Push the specialisation into that caller and revert the base |
| A parameter, hook or setting exists only so one call site can opt out of a behaviour | The behaviour belongs in the caller, not behind a flag |
| Two settings are never varied independently | They are one setting |
| An abstract member has an identical implementation in every subclass | It is a concrete method on the base |
| An abstract member is `pass` or `NotImplementedError` in most subclasses | It does not belong on the base |

**Boundary with a design-time architecture pass.** Where the portfolio has one, it already asks two adjacent questions this check does not repeat: which consumers are affected when an existing contract changes, and whether the varying part belongs in the harness at all or in data/config. This check assumes those answers and asks the next one — given the variation does belong behind a setting or an extension point, is the surface expressing it as small as it can be?

---

## Phase 4 — Quality Review

### 4.1 Production-Grade Standard

Every skill should be production-grade: clear writing, consistent formatting, no TODO/FIXME/HACK unaddressed.

### 4.2 Attribution

Proper credit for external sources as a `## References` section.

### 4.3 Agent Agnosticism Check

Grep for platform-specific terms (agent brand names, paths, tool names). Classify each hit and generalize where needed.

### 4.4 Attention to Detail

Typos, grammar, inconsistent capitalization, broken/outdated links, stale references.

### 4.5 Formatting Consistency

Consistent heading hierarchy, list style, code block annotations, YAML frontmatter.

### 4.6 Skill Authoring Best Practices

Evaluate against [`references/skill-authoring-best-practices.md`](skill-authoring-best-practices.md). Key checks: frontmatter spec, conciseness, progressive disclosure, degrees of freedom, consistent terminology, scripts over prose, evaluation-driven development.

---

## Phase 6 — Regression Review

### 6.1 Commit

Always commit after implementation. Suggest squashing fixup commits. **Never rewrite settled commits.**

### 6.2 Second Pass

Full second review pass. Changes can introduce regressions: broken cross-references, new duplication, formatting inconsistencies.

**Scope the re-review to the nature of the delta.** When already-reviewed code is revised, calibrate the depth: a mechanical, docs-only, or merge-conflict-resolution edit only needs that delta re-verified — re-reading settled, already-approved work is wasted effort. New or changed *logic*, however small, gets a fresh pass; "it's just a small change" is how regressions slip through. This refines, and does not contradict, the full second pass above: that pass is for the first complete review of a change; this calibrates *re*-review after an already-approved change is revised.

### 6.3 Pre-Commit Verification

Run `prek run --all-files`. Fix failures.

### 6.4 Final Commit

If the second pass produced fixes, create a follow-up commit. Run pre-commit again.

### 6.5 Definition of Done

**"Done" means re-running this review on the same scope produces zero new findings.** Before claiming complete:

1. Re-run Phases 2-4 mentally on every file changed.
2. If any check would produce a new finding, fix it now.

### 6.6 Retro & Iteration

Run retro skill if available. If user requests iteration, loop back to Phase 1 with narrower focus. Stop when a pass produces zero findings.
