---
name: ac-pi-roam-plugins
description: Use when building, changing or reviewing a plugin for Pi Roam (@earendil-works/pi-roam). Sends you to Pi Roam's own guide, and adds what it doesn't say - what Pi Roam lacks, so that you don't search for it, traps that types and tests don't show, and how to review a plugin, with small tests that prove a fault. Not for using Pi Roam without writing code.
compatibility: Checked against Pi Roam 1.11.0. scripts/cli.py needs uv and an installed Pi Roam.
metadata:
  version: 0.1.0
  subagent_safe: true
---

# Building for Pi Roam

Checked against Pi Roam 1.11.0. This skill only adds to Pi Roam's own docs, and never repeats them.

## First: which version runs here?

`pi-roam --version`, or the version in `node_modules/@earendil-works/pi-roam/package.json`.

- **1.11.0:** use this skill as it is.
- **Another:** the docs of the installed version win. Look up each gap and each trap there before you rely on it.
  `scripts/cli.py check`, run where Pi Roam is installed, says which imports, names, kinds and headings used here are gone.
  It can't tell whether something behaves differently, or whether a gap has been filled.

## Building

1. Read Pi Roam's guide,
   [Writing a plugin](https://github.com/earendil-works/pi/blob/v1.11.0/apps/roam/docs/writing-plugins.md), and what it
   sends you to. [Recipes](https://github.com/earendil-works/pi/blob/v1.11.0/apps/roam/docs/recipes.md) goes by task: "I
   want …". Read the installed copy, `node_modules/@earendil-works/pi-roam/docs/`; in a Pi, `pi__docs__tools__read`
   (`pi:writing-plugins`, `pi:recipes`) gives the same. `target-api.md` is 1.2 MB: search it, never read it whole.
2. Before each new piece, a store, a list, a dialog, a queue, ask two things:
   - **Who has this already?** Search the recipes and the docs for the need, then the built-in plugins
     (`node_modules/@earendil-works/pi-roam/plugins/`), then this repository: by what it does, not by the name you would
     give it. Not found? See
     [What Pi Roam doesn't have](references/nothing-there.md).
   - **Who else will need it?** Two places in the plugin: one module, named after what it does. Another plugin: its
     contract. Nobody: leave it where it is used, as small as today's need.
3. Read the [traps](references/traps.md) once before you write server code or start a session.
4. Does the plugin steer agents, by an instruction, a prompt or a tool's description? Then measure a change, don't believe
   it: the same tasks with and without it, each run fresh, more than once. Pi's developers describe how in
   [Pi evals](https://github.com/earendil-works/pi/blob/v1.11.0/packages/evals/README.md). Take the method;
   the package itself is private to their repository.

A check, a limit or a sentence written a second time is a fault, even while both are right.

## Reviewing

[reviewing.md](references/reviewing.md) lists faults that types, linters and green tests let through, each with what to
look for and how to prove it. [probes.md](references/probes.md) has the tests to prove them with.

Mistakes in this skill, or a gap that Pi Roam has closed: tell the person you work for, and name the version.
