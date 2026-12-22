# What Pi Roam doesn't have

Searched for by need in the docs, the exported names and the built-in plugins of 1.11.0. A quick look at the docs before you
build is still worth it: a part may be there under another name. Build the smallest thing on the right.

| Missing | The smallest thing that does it |
| :-- | :-- |
| **A schedule** | [a due time and one loop](#a-schedule) |
| **A message to a phone, by mail or push** | a service of yours, called from a job |
| **A `key` for making a session or a place** | [a mark in its name](traps.md#sessions) |
| **A limit on a session's time, or on how many run** | your own clock and count over the sessions' rows |
| **Whether a machine has room** | a small probe (load, memory, disk) through `env.exec` before a start |
| **Ports, names, databases per session** | a `beforeTool` hook that sets variables before each command |
| **Writing to a repository** (work trees, commits, pushes) | `git` as a program; `Vcs` (`/v1/vcs`) only reads |
| **A session's answer in a fixed shape** | a kind put into the session, whose one tool takes the report |
| **A check of a webhook's signature** | yours: bound the body, compare the HMAC over its raw bytes in constant time (Node's `timingSafeEqual`) before anything else, answer at once, work in a job whose `key` is the delivery's id. For a plain secret token there is `matchesHash` (`/v1/server`) |
| **To act for a person later** | their id with the row, `host.root(fn, ctx, { principal })` for the call; ask their right again each time |
| **Times ahead in words** ("in 2 hours") | `Intl.RelativeTimeFormat`; `TimeAgo` (`/v1/web/sessions`) knows only the past |
| **A date picker** | `<Input type="date">` |
| **Charts** | a few SVG elements, or an HTML widget; Elanor's `Meter` for one value |
| **A toast** | `ErrorLine` under the control; Elanor's `Notice` in the page, and `announce` for a screen reader |
| **A list sorted by dragging** | an order column with "Up" and "Down" |
| **Older versions of a document** | a row per version, as `plugins/html-widgets/store.ts` does |
| **Search in my own texts** | `prefix` in a query, `matchesWords` over a whole list |
| **Smaller pictures** | let the page scale them; `fitImages` is for a model's input |
| **CSV, PDF, spreadsheets** | a route that answers bytes |
| **A limit on how often somebody calls** | your own count per caller |
| **An uninstall hook** | none: your rows stay, and count again when the plugin is back |

## A schedule

A table with a due time, its index, and one loop. A restart loses nothing, and a row that fails doesn't hold up the others:

```ts
self.onLive(async (ctx) => {
  for (;;) {
    const now = query(Due).where((row) => lte(row.dueAt, epochNow())).orderBy((row) => row.dueAt);
    for (const { poll } of (await due.page(now, 50, ctx)).items) {   // due = self.table(Due), index ["dueAt", "poll"]
      try {
        await close(poll, ctx);                                      // its commit moves or deletes the row
      } catch (error) {
        ctx.abortSignal?.throwIfAborted();
        reportError(`acme.polls: ${poll} wasn't closed; tried again later`, error, ctx);
        await self.tx(async (tx) => { tx.update(due, { poll }, { dueAt: later() }); return null; }, ctx);
      }
    }
    await sleep(30_000, ctx);
  }
});
```

- Store the next time in the commit that ends a run. Decide what happens to a time missed while the server stood still:
  once, or not at all.
- For a time of day keep the zone's name and compute with `Temporal.ZonedDateTime` (Node 26): a day may have 23 hours.
- One time for the whole plugin that a restart may forget, such as the next refresh, needs no table: `CheckSchedule`
  (`/v1/server/providers`) waits for it, pauses and resumes.
