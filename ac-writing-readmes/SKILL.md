---
name: ac-writing-readmes
description: Use when creating or rewriting a README for an open-source project that needs a clearer purpose, quick start, technical design, architecture, scope, project status, or contributor path.
metadata:
  version: 0.0.1
  subagent_safe: true
---

# Writing Project READMEs

Write a useful front door to an open-source project. A reader should quickly understand what the project is, whether it fits their problem, how to try it, how it works, and how mature it is.

## Dependencies

**REQUIRED:** Use `ac-writing-blog-posts` for its universal voice rules: humble, non-pretentious, honest, straight, short, human, and free of marketing. Defer to those rules rather than restating them here.

Read the author's voice through the same mechanism as that skill:

1. Read `~/.ac-writing-blog-posts.yml`.
2. Resolve `styles_dir`, expanding `~`. If unset, use `ac-writing-blog-posts/styles/`.
3. Read the selected base profile and any relevant variant exactly as `ac-writing-blog-posts` specifies.

If no profile exists, write in the universal voice. Do not create or modify a profile unless asked.

## Rules

- Read the repository's `AGENTS.md` or `CLAUDE.md` before editing.
- Ground every capability, command, requirement, and architectural claim in current source files or explicit user input.
- Separate `shipped`, `direction`, and `unknown` while researching. Never turn direction into present tense.
- Mark a material unresolved claim with `<!-- VERIFY: precise question -->`, or omit it. Never fill a gap with a plausible guess.
- Copy runnable examples from real interfaces, tests, or help output. Do not invent APIs, flags, URLs, package names, or expected output.
- Keep project-specific facts in the README, never in this public skill.
- Do not add attribution, generated-by text, testimonials, fabricated metrics, or unsupported comparisons.
- Preserve useful existing material unless the rewrite makes it easier to find elsewhere.

## Proportionate Authoring Dialogue

A README is a reference surface, not a personal essay. Keep the dialogue shorter than the blog-post workflow.

- If purpose, primary reader, or maturity is materially unclear, ask one focused question per turn. Prefer concrete choices and stop once the answer changes no major section.
- When the user supplies a detailed brief and authoritative project sources, treat those as the answers and draft directly.
- For an existing README, first report the proposed information architecture in a few lines if it requires a significant repositioning. For a draft-only request with an explicit structure, proceed without another approval round.
- Ask for prose preferences only when the loaded voice profile and repository context do not settle them.

## Workflow

### 1. Build the evidence map

Read the current README fully, then inspect package metadata, CLI entry points, configuration, examples, tests, deployment files, architecture documents, contribution guidance, and licence. For each load-bearing statement, retain a source path or explicit user statement.

Keep three working buckets:

| Bucket | Meaning | README treatment |
| --- | --- | --- |
| Shipped | Present in code or verified documentation | State plainly and show proof |
| Direction | Explicit plan, aspiration, or roadmap | Put under status, roadmap, or direction |
| Unknown | Conflicting or insufficient evidence | Verify, mark with a comment, or omit |

### 2. Design for the reader's decisions

Read [`references/readme-design.md`](references/readme-design.md) in full. Choose only the sections this project earns. The usual order is:

1. first screen: identity, audience, reason, scope, status
2. one real quick-start path
3. concepts and architecture needed to understand the example
4. configuration and operating constraints
5. limitations and direction
6. contributing, deeper docs, and licence

### 3. Draft proof-first

Show the smallest real command or snippet that demonstrates the project's main job. Explain what happened and where the reader should look next. Replace adjectives with evidence. Keep architecture at newcomer resolution: components, data flow, extension points, and deliberate boundaries.

### 4. Verify the draft

- Re-read every command and code example against its source. Run safe local help or smoke commands when practical.
- Walk every paragraph and identify its evidence source. Delete, qualify, or mark unsupported claims.
- Check links and file paths locally. Do not claim remote links work without verifying them.
- Read the assembled README once for repetition and cut anything that does not help a reader decide, start, understand, operate, or contribute.

### 5. Review and hand off

Read [`references/review-checklist.md`](references/review-checklist.md) and complete it before presenting the draft. Report unresolved `VERIFY` comments explicitly.

If editing the real README, show the diff. If the user asked for a draft elsewhere, do not touch the real repository.

## References

- [`references/readme-design.md`](references/readme-design.md) — first screen, scalable structure, proof, architecture, visual material, examples, and anti-patterns
- [`references/review-checklist.md`](references/review-checklist.md) — final review and the code-change maintenance rule
