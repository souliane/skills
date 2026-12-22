# Traps

What Pi Roam 1.11.0 does, and what its docs don't warn of. "Tried" means a small plugin showed it; "read" means it
follows from the package's types and docs.

## Data

- **Reading a followed member once on the server.** `const { rows } = await until(held.list, () => true, ctx)`. By hand
  it is watch, value, stop, and the stop is missed when something between them throws. (Tried.)
- **A table takes no bytes.** `bytes()` exists, but only for a method's arguments and results; a column of it is refused
  when the plugin loads. Keep a few small pictures as base64 in a `str()` column, in a table that no list reads. (Tried.)
- **`summary` isn't in every list.** The rows of a Selection have it, those of `ThingsList` haven't. A page that needs the
  figures of many things takes a Selection instead of opening each one. (Tried.)
- **`Array.fromAsync` doesn't compile** with the plugin `tsconfig`, whose library is ES2024. Write one helper that
  collects `tx.rows(…)`, once. (Tried.)

## Sessions

- **`makeWorkspace` has no `key`**, though `makeThing` has. A server that stops between the make and your own row leaves a
  session nobody knows, and the next start makes a second. Store first that you are about to make it, put a mark in its
  name, and look for that mark after a restart. (Read.)
- **Silence isn't the end.** A session at rest may have failed, may wait for a person, or a person may write in it
  tomorrow. Let the agent end its work by calling a tool of yours with the result. (Read.)

## Holding a session to its work

By default a session's agents get every tool, all skills, the `AGENTS.md` files on their path and every connected system,
and may write to other sessions. A sentence in the prompt holds none of that back. A place of your own does: a workspace
kind whose `making` answers `showsThings: false` and the things it needs, each with `fixed: true`. Make the session in it.

- **Everything from above is hidden then,** also what somebody adds above later: tools, instructions, connected systems,
  and the machine and the model provider too. Show the few it needs, one by one (`Workspace`: `hideThing` with
  `shown: true`), before you make the session in it: a make that names a model not offered there is refused. (Tried.)
- **Except `MessagesKind`** (`/v1/agent-to-agent`): it stays shown, so agents of other sessions get through until the
  place has its own, switched off. (Tried.)
- **`fixed: true` works in `making` only.** `makeThing` refuses it anywhere below Pi, and in Pi nobody could remove the
  thing again. (The refusal: tried.)
- **A thing made in the session itself holds nothing:** its agents are Editor there and may change it. (Read.)
- **`mcp.json` files** come through a kind without an exported token: `"pi.mcp.files" as KindName`. (Tried.)

Prove the fence: a scripted model that calls a forbidden tool, also from a script, and an allowed one
([probes.md](probes.md#what-can-a-session-call)).
