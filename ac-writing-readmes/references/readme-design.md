# README Design Guide

## The first screen

The first screen should answer four questions before the reader scrolls:

1. What is this, in one sentence?
2. Who is it for?
3. Why does it exist instead of being one more layer around an existing tool?
4. What is it not, or what important limitation changes the adoption decision?

Put maturity near the top when it affects trust: experimental APIs, a single-maintainer project, missing production hardening, or narrow platform support. A logo can identify a project, but it cannot replace the opening sentence. Keep badges to one quiet row after the identity statement or omit them.

Avoid keynote openers: a slogan, manifesto, origin story, or broad claim about how software has changed. The reader arrived with a practical question. Answer it.

## Proof over adjectives

Do not call a project powerful, seamless, production-ready, enterprise-grade, lightweight, scalable, or blazingly fast. Show the property that matters:

```console
$ tool inspect ./example.json
3 jobs ready, 1 blocked
```

A useful proof has all of these properties:

- copied from a real interface, test, or locally observed command
- short enough to understand without learning the whole project
- representative of the main job, not an obscure feature
- followed by one sentence explaining the result
- honest about prerequisites and side effects

Do not manufacture output to make a command look complete. If the result was not observed, show only the invocation and describe the contract supported by source.

## A structure that scales

Use headings as routes through the project, not as a fixed template.

### Small project

- what it is and current status
- install and one example
- configuration or API notes
- limitations
- contributing and licence

### Growing project

- quick start
- core concepts
- architecture
- configuration and operations
- extension points
- contributing
- licence

### Large project

Keep the README as a map. Move durable detail into `docs/` when a section has several audiences, many alternatives, versioned procedures, troubleshooting branches, an exhaustive API, or operational runbooks. Leave a useful summary and a direct link in the README. Do not split merely to shorten the file: the first successful path and the architecture overview belong at the front door.

Stale instructions are worse than missing instructions. Prefer one supported quick start over several partially maintained installation paths.

## Quick start

A quick start proves the project can do its main job. Include only prerequisites that block that path, the shortest supported install, one invocation, and the observable result or next step.

Name destructive effects before the command. Keep production deployment, every configuration key, and troubleshooting out of the first path unless the project cannot be understood without them.

When several audiences need different starts, identify the primary one. Link the others rather than interleaving package, source, Docker, cloud, and contributor installs into one brittle sequence.

## Concepts before catalogue

Explain the few nouns a reader must hold to follow the architecture. Define each once and use it consistently. A concept section is not a feature list.

Feature catalogues fail when every bullet has equal weight and none shows how the pieces fit. Group secondary capabilities around jobs or workflows. Move exhaustive command and configuration references into generated help or `docs/`.

## Architecture a newcomer can follow

Describe the system at one level of resolution:

1. **Components:** the few parts with distinct responsibilities.
2. **Data flow:** what enters, how it moves, what durable state is written, and what leaves.
3. **Control flow:** where scheduling, retries, approvals, or state transitions decide what happens next.
4. **Extension points:** stable seams a downstream user is expected to implement or configure.
5. **Boundaries:** what is deliberately outside the system and why.

Name technologies only where they explain a design decision. A directory tree is useful after the mental model, not instead of one. Link to a blueprint or detailed design for invariants and internals.

### Diagrams

Add a diagram when prose makes the reader simulate at least three interacting components, a loop, a branching lifecycle, or a non-obvious deployment boundary. One diagram should answer one question.

Prefer Mermaid over a committed raster image because the source stays reviewable beside the prose. Use an image when visual appearance is itself the evidence, such as a UI screenshot. Every diagram needs meaningful labels and a sentence that says what to notice.

Do not diagram a linear three-step command that one sentence explains. Do not repeat the same architecture as both a large diagram and an exhaustive directory tree.

## Current state and direction

Use explicit language:

| Evidence | Wording |
| --- | --- |
| Implemented and verified | "The service stores workflow state in PostgreSQL." |
| Implemented with a constraint | "The worker runs headless, but the default harness still starts a CLI child." |
| In progress | "Work is under way to…" only with a source that says so |
| Desired direction | "The project is intended to…" or "The north star is…" |
| Unknown | `<!-- VERIFY: does the release image include …? -->` |

Do not use a roadmap heading to launder speculation into commitment. Do not list goals in a present-tense feature table. Do not describe a mock-up, interface, or config flag as working unless the execution path exists.

Put known limitations where they affect adoption, then keep a concise limitations or status section for the rest. A limitation stated clearly once is enough.

## Badges, screenshots, and comparisons

### Badges

Keep badges that answer an adoption question: build status, released version, supported runtime, or licence. Omit vanity counts, activity walls, redundant package badges, and badges for checks a contributor cannot interpret. Remove any badge whose target or meaning is stale.

### Screenshots

Use a screenshot when the project's output is visual and the image lets a reader judge it faster than prose. Caption the state, version, or example shown. Skip screenshots of a terminal command already reproduced as text, generic dashboards, decorative architecture art, and images that require frequent manual refresh.

### Comparison tables

Use a comparison only when alternatives define the reader's decision and every row is sourced, current, and based on the same scope. Compare trade-offs, not winners. State where the project loses. Avoid checkmark grids, unnamed competitors, and claims about another project that have not been verified.

## Anti-patterns

- **Keynote opener:** starts with an industry thesis or slogan before saying what the repository contains.
- **Speed adjective:** says "blazingly fast" without a reproducible benchmark, workload, hardware, and comparison boundary.
- **Watershed framing:** invents a tidy "before this project / after this project" story instead of describing the concrete friction it addresses.
- **Flat feature wall:** lists everything without showing the main workflow or relationships.
- **Architecture by technology list:** names Django, Redis, Docker, and an LLM without assigning responsibilities or tracing data.
- **Vapourware tense:** puts planned multi-user, cloud, plugin, or performance work beside shipped features with the same grammar.
- **Stale install maze:** preserves every historical setup path although only one is exercised.
- **Badge wallpaper:** spends the first screen on project metadata rather than the project.
- **README as manual:** buries the successful first use under complete configuration and operations detail.

## Open-source projects worth studying

Use these as examples of decisions, not templates to copy:

- **ripgrep:** leads with a precise job and scope, gives real commands, documents important differences from related search tools, and makes limitations visible alongside performance evidence.
- **uv:** lets the first commands demonstrate the value, then routes different jobs into focused documentation. Its breadth is a useful reminder to keep the primary path obvious as a project grows.
- **Kubernetes:** treats the README as a front door to a much larger documentation system, keeping project identity, a first route, community, and deeper docs discoverable without attempting to reproduce the manuals.
- **Home Assistant:** earns a prominent screenshot because the user interface is the product evidence, while installation, supported integrations, and contributor routes move to maintained documentation.

Study whether an example's choice fits the project at hand. A screenshot that helps Home Assistant can be noise for a parser library. A comparison section that helps ripgrep can create an unmaintainable claim surface for a young tool.
