# README Review Checklist

## Reader fit

- [ ] The first sentence says what the project is and who it is for.
- [ ] The opening explains why it exists and one important non-goal or limitation.
- [ ] The primary reader has one obvious next action.
- [ ] Jargon is defined once and terms keep one meaning.

## Evidence and honesty

- [ ] Every capability and architectural claim has a current source.
- [ ] Every command, snippet, path, prerequisite, and expected result was copied or verified.
- [ ] Adjectives were replaced with demonstrations, measurements, or plain descriptions.
- [ ] Current state, in-progress work, and direction are visibly separate.
- [ ] Known limitations appear before they can surprise an adopter.
- [ ] Every `VERIFY` comment is precise and included in the handoff.
- [ ] No attribution, generated-by line, fabricated metric, or unsupported comparison remains.

## Structure

- [ ] The quick start is the shortest supported path to the main job.
- [ ] Concepts precede architecture when the architecture depends on project-specific nouns.
- [ ] Architecture covers components, data flow, extension points, and deliberate boundaries at newcomer resolution.
- [ ] A diagram or screenshot answers a question prose cannot answer as quickly.
- [ ] Detailed manuals, exhaustive configuration, and operational branches live in `docs/` with direct links.
- [ ] Contributing guidance and the licence are easy to find.

## Editing quality

- [ ] The README follows `ac-writing-blog-posts` universal voice rules and the selected author profile.
- [ ] No keynote opener, hype, watershed story, feature wall, badge wallpaper, or repeated caveat remains.
- [ ] Each paragraph helps the reader decide, start, understand, operate, or contribute.
- [ ] Links and anchors resolve locally. Remote links are not called verified unless checked.
- [ ] Existing useful facts were preserved or deliberately moved to a linked document.

## Maintenance rule

Whenever code changes a public interface, re-check the README in the same change. This includes:

- install and upgrade paths
- commands, flags, APIs, configuration keys, defaults, and output
- prerequisites, supported versions, and deployment shape
- architecture components, data flow, state transitions, and extension points
- maturity, limitations, security boundaries, and roadmap status
- screenshots, diagrams, badges, comparisons, links, and file trees

If a section cannot stay current through ordinary review, make it generated, move the volatile detail to maintained docs, or remove it. A stale example is a failing example.
