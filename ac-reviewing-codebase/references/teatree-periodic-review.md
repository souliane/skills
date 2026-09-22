# Teatree Periodic Architectural Review

Read this reference only when Teatree dispatches `ac-reviewing-codebase` as an
`architectural_review`-phase task. It is the Teatree-specific adapter for the
canonical review workflow, not a second skill.

## Mode and Precedence

This unattended mode reviews one overlay's whole tree for accumulated drift. The
scanner trigger supplies the instruction and scope, so there is no user prompt to
parse and no interactive scope-confirmation step. This reference replaces the
generic Phase 0 scope and checkout setup where they conflict; use the canonical
skill's quality principles, cross-review checks, implementation discipline, and
completion standard everywhere else.

Teatree has three complementary review tiers:

| Tier | When | Scope | Mechanism |
| --- | --- | --- | --- |
| `architecture-design` | Before code is written | Proposed change | Design pre-flight in the worktree |
| `check_antipatterns.py` | Every pull request | Changed diff | Deterministic `grep_hint` checks |
| `ac-reviewing-codebase` | Periodic cadence | Whole tree | Judgment pass ending in one reviewed pull request |

The first two tiers catch problems introduced by one change. This tier catches
drift that becomes visible only across changes: a module crossing a health
threshold incrementally, architectural prose becoming stale, or repeated local
choices forming a repository-wide anti-pattern. Do not repeat greppable checks or
re-litigate design checks that the earlier tiers already own.

## Dispatch Contract

`ArchitecturalReviewScanner` queues this skill after the configured cadence or
merge-count threshold. Treat these values as runtime configuration, not constants
copied into the skill. The queued task has:

- phase `architectural_review`;
- a synthetic ticket with `issue_url == "architectural-review://<overlay>"`;
- the configured `architectural_review_skill` as the skill to load; and
- no ordinary user issue whose prose can redefine the assignment.

The frontmatter dependencies are load-bearing in this mode:
`architecture-design` defines the earlier design tier and `review` defines the
per-change review and BLUEPRINT-tightness rules. They are provided by Teatree's
plugin even though this canonical skill is installed through APM.

## Environment and Worktree

`teatree.core.modelkit.phase_tools.tools_for_phase("architectural_review")` is
the authority for the live tool grant. The phase needs file reads, tree search,
shell, and write/edit access to implement confirmed findings. It deliberately
does not receive unmetered sub-agent dispatch.

The dispatch starts in the overlay's main Teatree clone. Read the tree and run
read-only Git archaeology there, but never mutate that shared clone. On the first
confirmed finding, create a dedicated worktree and branch from `origin/main`:

```bash
git worktree add -b review-fixes/<slug> --no-track ../ac-review origin/main
```

Perform every edit, test, commit, and push in that worktree. `--no-track` is
required: without it the new branch tracks `origin/main`, which either makes a
plain push target `main` or causes Git to refuse because the branch names differ.

No checkout, no shell, or no required write tool is a dispatch fault. Stop and
return `needs_user_input` with the missing capability as an INTERNAL reason; do
not turn an infrastructure fault into an owner question.

## Review Focus

### 1. Walk the judgment-tier catalog

Read `docs/generated/antipattern-catalog.md`, generated from
`src/teatree/quality/antipatterns.yaml`. The YAML catalog is the source of truth.
Inspect every entry whose `detection` is `judgement`; skip `greppable` entries
already enforced per pull request. Do not copy the complete list into this
reference: a second list would drift from the catalog.

Start every pass with the recurring high-yield shapes:

- `unknown-reported-as-verdict`: distinguish a negative result from a failed or
  stale read.
- `vacuous-guard`: name a mutation that should make each claimed guard fail,
  perform it when safe, and treat a guard that cannot be made red as the finding.
- `shipped-inert`: inspect the live value and activation path, not only a source
  default that may never be in force.

Then re-check this standing set:

`gate-fails-open-on-error`, `silent-success-on-failure`, `silent-freeze`,
`long-io-holds-control-lock`, `destructive-op-outside-its-guard`,
`self-declared-identity-authorization`, and `silent-truncation-pagination`.

If a recurring shape is absent from the catalog, add it to the catalog in the
resulting change rather than creating another prose-only registry here.

### 2. Check BLUEPRINT tightness and staleness

Apply `skills/review/SKILL.md` section "Keep BLUEPRINT Tight" to the whole
`BLUEPRINT.md`, not merely the current diff. Flag prose that restates code instead
of architecture, stale or duplicated sections, and appendix-class detail in the
top-level document. Cross-check every architectural claim against the current
code. Correct unambiguous prose drift in this pass; escalate only a claim whose
underlying invariant requires a decision.

### 3. Prioritize what moved

Use the same history that drives the scanner's merge-count trigger: transitions
to `merged` or `delivered` since the last completed `architectural_review`
session. Rank modules touched by those merges first. Sample untouched areas as
budget permits, but do not spend the pass cold-reading a previously clean area
while recent changes remain unreviewed.

### 4. Verify findings from a refuted default

Every candidate finding starts refuted and ships only after positive
confirmation from the cited code. The verifier must not inherit the finder's
reasoning: record the claim and `file:line`, then re-derive it from that evidence
while actively asking what would kill it.

The dispatched phase cannot spawn sub-agents, so obtain independent eyes through
a cold second read with no inherited rationale. If a future tool grant explicitly
provides sub-agent dispatch, one independent verifier per finding is stronger but
remains conditional on that grant.

Execute executable claims. Write and run the test the defect predicts, and check
which assertion fails. A test that fails for a different reason refutes the
finding. Downgrade severity freely during verification. Drop anything not
positively confirmed; do not ship it as a low-confidence note.

### 5. Group and implement

Group confirmed instances by root cause: work one pull request can close together
is one unit. Search the complete open backlog before proposing a new issue so a
paginated first page does not hide an existing host ticket.

Implement every unambiguous unit in the worktree and carry the whole related batch
in one pull request. Use failing tests first where behavior is testable, commit by
root cause, and run the affected-test lane plus the repository's quality gates.
The phase ends with a pushed branch and an opened pull request, not a findings
report.

Use Teatree's `pr ensure-pr` seam after pushing. Do not force the cadence ticket
through the ordinary `pr create` FSM transition: that route requires worktree and
phase attestations the synthetic architectural-review ticket does not own. Never
use raw forge commands that bypass Teatree's PR path.

File a ticket only when implementation requires an architectural choice or the
catalog's preferred pattern is genuinely contested. Each proposed ticket needs
owner approval and must state `file:line`, expected versus actual behavior, the
catalog entry when applicable, and why this pass could not implement it. Size or
remaining token budget alone is not a reason to defer.

## Method Guardrails

- Page every list or fetch used as evidence. A result exactly equal to the page
  size is unfinished until proven otherwise.
- Probe from the environment the claim concerns. Confirm repository, worktree,
  container, database, and current directory before treating a measured value as
  fact.
- Without sub-agent dispatch, read each subsystem cold from its own code rather
  than carrying assumptions forward from the preceding subsystem.
- Every clean subsystem verdict must name the files and defect shapes checked.
- State what was not covered: sampling, skipped subsystems, exhausted budget,
  missing tools or credentials, and findings dropped during verification.

## Independent Merge Gate

This pass both reviews and authors its fixes, so it is the maker of the resulting
pull request. It must not merge that pull request or treat its own pass as the
independent review. The ordinary cold-review merge gate remains the checker.

## Completion

Return the branch, pushed commit, pull-request URL, disposition of every confirmed
finding, concrete coverage, and explicit omissions. A findings-only result, an
unverified finding, or a clean verdict without evidence is incomplete.
