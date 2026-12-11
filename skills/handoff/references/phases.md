# Phases

Read this when the spec should be split for several workers. Most specs don't need phases: one worker, or the main agent, can implement them in one pass. Add a `## Phases` section only when the work has independent parts that are worth running in parallel, or when it is too large to review at once.

## What a phase is

A phase is a vertical slice: it lands working, observable behavior through every layer it needs, and can be reviewed and reverted on its own. Before writing one, check that:

- you can demo it when it lands, not only after a later phase;
- the tree is green and coherent if the work stops after it;
- one reviewer can hold the whole phase at once.

A phase that fails one of these is usually two phases, or half of one. Types, then services, then endpoints is layering, not phasing.

## Parallel phases

Two phases share a wave and run at the same time only when neither needs anything the other creates and their `Owns` lists share no file. When both need the same interface, land a small contract phase with just that interface first, then fan out. When both need the same file, run them in sequence.

## Format

Append `## Phases` after `## Validation`. `delegate` reads it, so keep these field names:

```markdown
## Phases

Wave 1: phase 1
Wave 2: phases 2, 3 in parallel

### Phase 2 — <short-name>
- Wave: 2
- Depends on: phase 1
- Owns: `src/cart/add.ts`, `src/cart/add.test.ts`
- Lands: <the behavior that is observable once this phase is in>
- Acceptance: <the spec's criteria this phase meets, and the test cases Files names for its files>
- Gate: <the Validation items that prove this phase: commands, fail-first check, review risks with the check that catches each, journeys>
```

- **Owns** names every file the phase creates or edits. A file missing from the list is a merge conflict nobody planned for.
- **Gate** copies items from Validation; it does not invent checks. Every Validation item belongs to at least one gate, so nothing is left unrun.
- Keep phase names short: `delegate` uses them in branch names.
