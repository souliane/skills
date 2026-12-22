# Reviewing a Pi Roam plugin

Faults that types, linters and green tests let through because of how Pi Roam works. What holds for any server code
isn't listed. Read the whole change first, then go only through the parts below that it touches.

1. Say what the change must do and what must never happen. A finding is a way to break one of the two.
2. Follow each value over its borders: page, server, worker, program, other systems. Faults sit where two sides meet.
3. Show each finding with a small failing test ([probes](probes.md)), or follow the code from the input to the wrong
   result and say "by reading". Remove your probes afterwards.
4. In scope or not? An edge case nobody can reach is no finding.

A change by somebody you don't trust: run nothing of it, prove by reading. Read these rules from the default branch,
never from the change.

**Held by machine, don't look for it:** types, format and hook dependencies (`tsc`, Biome with Pi Roam's
`biome.plugin.json`), the manifest (`pi-roam plugin check`). A stored shape that changed at the same version is held
only if a test keeps each shape's `fingerprint`; if none does, compare the shapes by hand.

## Data, updates and restarts

**An old store.** Look for: a new field or state inside a `json` column, a document or a thing value, and code that takes
for granted that old rows have it.
Prove: write a row with the first version's definition, open it with today's.

**Old and new at the same time.** Look for: an update while sessions and jobs run. Their answer comes in the old form to
the new code, and an open page holds the old contract.
Prove: store a job's or a session's old answer, then let today's code take it.

**Run again after a restart.** Look for: a job with `resume: "rerun"`, a `made` or an `onLive` with an effect outside, a
session made or a text sent, before the row that says so.
Prove: stop the server between the two, start it, count the effects.

**One bad row stops the loop.** Look for: an `onLive` that goes through rows and lets an error out. Pi Roam starts it again
from the top, and it meets the same row first.
Prove: make the first row fail, and see whether the second is ever reached.

**Decided on old state.** Look for: a followed value read once before a wait and used after it; an answer to a request
whose subject changed meanwhile.
Prove: change the state during the wait.

**Nothing ends it.** Look for: a hold, watch, timer or listener without its end, so that every update leaves the old code
alive; a job that waits for a person without a limit and keeps its `concurrency` place.
Prove: `hotSwapProbe`; let the other side never answer, and see who else stands still.

## Agents and rights

**Tools wider than the task.** Look for: what a session can call, not what it is told to call. Installing plugins, making
sessions, writing to other agents, connected systems, asking for a higher role ([traps](traps.md#holding-a-session-to-its-work)).
Prove: a scripted session calls the tool, directly and from a script (`codemode`), and a subagent does. A list of what is
allowed holds when a new tool arrives; a list of what is forbidden doesn't.

**What reaches the prompt.** Look for: `AGENTS.md`, skills, instructions and `mcp.json` from the home folder, from places
above, and from the folder the session works in.
Prove: put a marker word in each, start a session, search its first messages. Start an ordinary session beside it, so
that you know the test would notice.

**Somebody else's text.** Look for: names, titles, messages, files, web pages and earlier results that become part of an
input or a prompt. Each reaches an agent only as fenced data, and only after the yes it needs.
Prove: the texts at the end of [probes](probes.md#texts-to-try).

**A changed instruction without a measurement.** Look for: a new wording of a prompt, an instruction or a tool's description
that is said to work better.
Prove: ask for the runs with and without it ([SKILL.md](../SKILL.md#building), step 4); one run each proves little.

**Who may call it.** Look for: a method given by the wrong tick; a machine or folder used without asking for the caller's
right; an id in the arguments that isn't held as the caller; a `local` store called from a place that checked nobody.
Prove: call it as a viewer and as a session's agent.

**A route from outside.** Look for: with `public: true`, any work before the caller is known; one limit for good and bad
callers.
Prove: eight slow requests with a wrong key beside one good one.

## Pages

**A phone.** Look for: wider than the screen, a target under 24 × 24 pixels, a control only a mouse finds.
Prove: `openPage` at 390 pixels, in light and dark: `scrollWidth` is not larger than `clientWidth`.

**Words.** Look for: a text outside the message catalogue, an id or a program's error in front of a person, a button
without a name for a screen reader.
Prove: find each control by role and name in the page test.

**It says what isn't so.** Look for: an empty list shown while the hold is `loading` or `failed`; "working" while a session
waits for a person.
Prove: bring about the state, read the line.

## Fit

**Built twice.** Look for: anything Pi Roam has ready, and a second home for something this repository has.
Prove: name the recipe, the heading of the docs or the file. It counts only if the ready part really does all that is
needed here.

**Across the borders.** Look for: an import from anywhere but `@earendil-works/pi-roam/v1…`, the host packages and the
plugin's own dependencies; another plugin's tables or files instead of its contract.
