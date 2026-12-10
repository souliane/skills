# What Makes a Post Good

A checklist for the shaping step. The rules in `SKILL.md` win where they are
stricter (sources, first person, tone).

## Checklist

- **Open with one sentence that states the claim or the question.** No
  background first.
- **One visual per idea,** placed right after the paragraph that introduces it.
- **Headings are plain claims or contrasts,** not labels like "Results".
- **Show 2-4 concrete cases side by side, with real numbers,** instead of an
  abstract claim. Numbers come from a source, as `SKILL.md` requires.
- **One headline number, once, in a callout.** The other figures go in a table.
- **Put detail and full data in a collapsible section** (dev.to:
  `{% details %}`), so the main path stays short.
- **Captions and alt text carry the point.** Many readers only look at the
  figures.
- **Define each term on first use** with a short everyday analogy, then keep it
  to one meaning for the whole post.
- **Say what failed and what you changed.** Only real failures, from the author
  or the history.
- **Medium sentences to explain, short ones for the point to remember.**
- **"I" for what you did, "you" for advice,** within the "First Person" limits
  in `SKILL.md`.
- **End with one or two lines the reader keeps,** not a recap.
- **Motion only for one idea,** with a static fallback (a still image, or
  `prefers-reduced-motion` on a page you host).

## Diagrams

- **Only when it beats a table.** A diagram earns its place when it shows what a
  table or a bullet list cannot: an order, a cycle, things that send the work
  back, parts that depend on each other. Two boxes side by side, or a list in a
  frame, are a table: use a table or bullets. Never draw one because it looks
  nicer.
- **Look for the story over time.** Most technical posts describe something that
  moves: one item going through steps, with events that interrupt it or send it
  back, and what catches each event. Draw that: the main path in one column, the
  events beside it, arrows for where each one sends the work. This is usually the
  diagram worth drawing, and it should be proposed without the author asking.
- **The diagram is the post at a glance.** Someone who only looks at it gets the
  whole argument: the problem, the main ideas, the conclusion. A diagram that only
  repeats the headings is decoration; drop it or redo it.
- **Every box comes from the post's own text.** No idea, label or framing that the
  post does not state.
- **Clean at blog width (about 700 pixels).** One sans-serif font, short lines
  that do not wrap mid-phrase, one small palette, a list in one box rather than a
  tall stack of boxes, no arrow that suggests something the post does not say.
  With Mermaid, set the theme in an `%%{init: ...}%%` line (`theme: base`,
  `fontFamily`, `wrappingWidth`) and style nodes with `classDef`.
- **Sharp and readable everywhere.** Export at two to three times the display
  width (a column is about 700 pixels, so 1,400 to 2,100 pixels wide) and on a
  white background, never transparent: dark text disappears in a dark theme.
- **Render it and look at it before showing it.** Then send the image to the author
  for review, next to the current version when you replace one.

## Examples worth reading

- [FreeHand](https://microsoft.github.io/FreeHand/): one hand-written HTML page
  with a scroll-driven SVG comic, charts drawn from data, and a reduced-motion
  fallback. Its confident tone is not the humble tone this skill asks for.
- [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
  and [Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents):
  one static diagram per pattern, terms defined with analogies, and honest lists
  of what failed.

## Platform: dev.to

Sources: the [editor guide](https://dev.to/p/editor_guide) and the forem
sanitizer, `RENDERED_MARKDOWN_SCRUBBER` in
[`app/services/markdown_processor.rb`](https://github.com/forem/forem/blob/main/app/services/markdown_processor.rb)
(checked 2026-12-09; re-check before relying on it).

Works:

- Markdown, images and GIFs.
- `{% embed URL %}` for CodePen, StackBlitz, YouTube, GitHub and many more.
- `{% details Summary %}...{% enddetails %}` for a collapsible section. Use the
  liquid tag; raw `<details>` is not on the allowed tag list.
- `<figcaption>` for image captions.

Stripped:

- `<script>`, `<style>`, raw `<iframe>`.
- Most inline SVG: paths, circles, lines and polygons keep their geometry, but
  `rect` and `use` lose `x`/`y`, `text` and `animate` elements and the
  `transform`, `style` and `class` attributes are removed, and filter elements
  lose their attributes. Export diagrams as images.
- Animation therefore ships only as a GIF or MP4, or through an embed.
