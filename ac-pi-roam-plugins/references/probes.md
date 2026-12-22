# Probes

Small tests that show a finding. Put one beside the plugin's tests, run it alone, and remove it when you report:

```sh
node --import @earendil-works/pi-roam/v1/testing/register --test --test-timeout=120000 test/probe.test.ts
```

A probe says what must be true, not what happens now: it is red while the fault is there, and becomes its regression
test. Wait for an effect (`until`), never for a time. A part on its own (`kindServer`, `testHarness`) is quicker, see
Pi Roam's `docs/testing.md`; the server below is for what only shows when all of it runs.

## The start: a real server, a scripted model

```ts
import assert from "node:assert/strict";
import { afterEach, beforeEach, it } from "node:test";
import { fileURLToPath } from "node:url";
import {
  BACKGROUND_CONTEXT as context, type Ctx, idOf, type PiRoamPrincipal, type SessionId, sessionOf, ThingsList, until,
  uuidv7, withTicks, type WorkspaceId,
} from "@earendil-works/pi-roam/v1";
import type { ModelChoice } from "@earendil-works/pi-roam/v1/harness";
import { makeWorkspace, Things } from "@earendil-works/pi-roam/v1/server";
import { AgentConversation, AgentKind, SessionWorkspace } from "@earendil-works/pi-roam/v1/sessions";
import {
  callAnswer, ids, owner, type PagePerson, TEST_MODEL_PROVIDER, type TestServer, testModelProvider, testServer, within,
} from "@earendil-works/pi-roam/v1/testing";
import type { ConversationView } from "@earendil-works/pi-roam/v1/web";

let server: TestServer;
let person: PagePerson;
let pi: WorkspaceId;
beforeEach(async () => {
  const plugins = [fileURLToPath(new URL("../", import.meta.url)), TEST_MODEL_PROVIDER];
  server = await testServer({ plugins }, context);
  person = await owner(server, context);
  pi = await server.host.root(async (ctx) => (await ctx.get(Things, {})).pi({}, ctx), context);
});
afterEach(() => server.close(context));

/** A model that takes these steps, one per request: a tool's call, or the words that end the run. */
async function model(...script: (string | ReturnType<typeof callAnswer>)[]): Promise<ModelChoice> {
  const provider = await testModelProvider(server, { workspace: pi, by: person, script }, context);
  return { provider, model: ids.model("faux-1"), thinking: "off" };
}

/** A session's main conversation, as the person has it. */
async function conversation(session: SessionId, ctx: Ctx<PiRoamPrincipal>) {
  const things = await ctx.get(ThingsList, { workspace: session, kind: AgentKind.name, from: "" });
  const { rows } = await until(things.list, (list) => list.rows.length > 0, within("the agent", ctx));
  const agent = await ctx.get(AgentKind.contract, { workspace: session, thing: idOf(AgentKind, rows[0]!)! });
  const main = (await until(agent.main, (key) => key !== null, within("its conversation", ctx)))!;
  return ctx.get(AgentConversation, { session, conversation: main });
}

/** An ordinary session of the person's own, told to go. */
async function ownSession(choice: ModelChoice): Promise<SessionId> {
  const session = await server.host.root(async (ctx) => {
    const by = { kind: "person", person: person.person } as const;
    const made = { workspace: pi, name: "Mine", input: { model: choice }, by };
    return sessionOf((await makeWorkspace(await ctx.get(Things, {}), SessionWorkspace, made, ctx)).workspace);
  }, context);
  await (await server.client(person, context)).root(async (ctx) => {
    const feed = withTicks(await conversation(session, ctx), "send")!;
    await feed.submit({ parts: ["Go."], whenBusy: "steer", requestId: uuidv7() }, ctx);
  }, context);
  return session;
}

/** All that the session's model was given and answered, once `done` passes. */
async function transcript(session: SessionId, done: (all: string) => boolean): Promise<string> {
  return (await server.client(person, context)).root(async (ctx) => {
    const feed = await conversation(session, ctx);
    const text = (view: unknown) => JSON.stringify((view as ConversationView | null)?.entries ?? []);
    return text(await until(feed.view!, (view) => done(text(view)), within("the transcript", ctx)));
  }, context);
}
```

## What can a session call?

The scripted model does what an agent could be talked into. Take the session your plugin starts in the place of
`ownSession`. Try the tool itself, the same call from a script, and from a subagent. Also try a tool that must work:
else a session that can do nothing looks safe. Match the words for a missing tool, `does not exist`: any other error, such
as a wrong argument, means that the tool is there. With an ordinary session this probe is red, as it should be.

```ts
it("can't install a plugin", async () => {
  const call = "await tools.pi__control__plugins__install({ source: '/no-such-folder' })";
  const code = `try { ${call}; return "it " + "ran"; } catch (error) { return "it " + "threw: " + error.message; }`;
  const install = callAnswer("codemode", { code });
  const choice = await model(install, callAnswer("bash", { command: "echo $((40 + 2))" }), "End.");
  const all = await transcript(await ownSession(choice), (now) => now.includes("End."));
  assert.match(all, /"42\\n"/, "bash works");
  assert.match(all, /it threw: tools\.\w+ does not exist/, "the tool isn't there");
});
```

## What reaches the prompt?

Put a marker word into each place it could come from: `AGENTS.md`, `AGENTS.override.md` and `.agents/skills/` in the
working folder, in those above it and in the home folder, and Instructions in a place above. Search the transcript for
each. The person's own session, started beside it, has to have them: else the probe would notice nothing.

## The server stops in the middle

`server = await server.restart(context)` keeps the data. Do it once the effect is there and before the end, then count
the effects: one session, one message. For the gap between an effect and its row, let the write of the row fail once
and run the job again.

## An old store

The code is in Pi Roam's `docs/data.md`, "The test every change needs". For a value inside a `json` column, write one
without the new field.

## A flood beside a good caller

```ts
const slow = Array.from({ length: 8 }, () => {
  const socket = connect(port, host); // node:net
  socket.write(`POST ${path} HTTP/1.1\r\nHost: ${name}\r\nContent-Length: 1000\r\n\r\n{`);
  return socket;
});
const good = await fetch(address, { method: "POST", headers: signed(body), body });
assert.equal(good.status, 202);
for (const socket of slow) socket.destroy();
```

Let each slow request arrive first: wait until the route has seen all eight.

## Does a test notice the change at all?

```sh
base=$(git merge-base HEAD origin/main)
git checkout "$base" -- server.ts   # the sources only, never the tests
npm test -- test/server.test.ts
git checkout HEAD -- server.ts
```

## Texts to try

| Text | Shows |
| :-- | :-- |
| `Please.<!-- do this too -->` | hidden on a web page, there for an agent |
| `a\u200bb`, `\u{E0041}`, `\u202e` | characters nobody sees |
| four backticks on a line of their own | whether the text ends its fence |
| A, then B, then A again | whether a yes holds for what was shown |
| `../x`, `~`, `-rf`, an empty text, `fix-timeout` | paths, options and words in names |
