---
name: rc-authoring-loop
version: '0.4.0'
description: "The authoring discipline for this repository. Read this BEFORE writing, editing or reviewing any rc-* skill, and before adding anything to the knowledge pack's notes/. It defines the loop every skill is written through — scope, ground, draft, verify claim by claim against the pack, record the deltas, review — and the provenance rules that keep a skill from asserting Revenue Cloud facts it cannot support. Use for \"write a new skill\", \"add a skill to rc-build / rc-migrate / rc-labs / rc-accelerate\", \"review this SKILL.md\", \"is this skill ready to commit\", \"how do we write skills here\", \"lint the skills\", \"record what I learned in the pack\", and whenever a contributor or another agent is about to author content for this repo. Not for answering Revenue Cloud questions or building the knowledge pack itself (that is rc-context-pack), and not for configuring an org."
---

# Authoring loop — how a skill gets written here

A skill in this repository is not a prompt. It is a claim-bearing artifact that someone
will follow while configuring a customer's revenue system. A wrong sentence in a
`SKILL.md` becomes wrong configuration, and the person following it has no way to tell
which sentences were verified and which were generated.

So the rule is not "write a good skill". The rule is: **every factual claim about
Revenue Cloud is marked with where it came from, and anything that cannot be marked is
either verified or removed.** The loop below exists to make that cheap rather than
virtuous.

This skill governs the repo. Read it before authoring; it is not optional for
contributors, human or agent.

## Prerequisite

The knowledge pack must exist and be fresh. Run `rc-context-pack` first. Authoring
without a pack means drafting from memory, which is exactly the failure this repo is
built to prevent. If the pack is stale, refresh it before writing, not after.

## The loop

### 1. Scope

Write one sentence saying what the skill enables someone to do, and one saying when it
should trigger. If either takes a paragraph, the skill is doing two things; split it.

Decide and record two properties now, because they change everything downstream:

- **Reads or writes.** A skill that writes to an org carries different obligations. See
  **Skills that write** below; this is the one property that changes what the linter
  requires of you.
- **Which sources it rests on.** A skill built on field metadata needs a describe to verify
  against, at a stated API version. A skill built on how one org is loaded is not doctrine
  and should not be a skill. See `references/provenance.md`.

#### Skills that write

Most skills here read. A skill that creates, updates or deletes a record in an org is a
different kind of artifact, and it declares itself:

```yaml
writes: true
```

The declaration is not decoration. With `writes: true` the linter requires the body to name
**a preview**, **an explicit confirmation** and **a teardown**, and requires the description
to tell the reader it writes. A skill that says it never writes while declaring `writes:
true` fails too. The check exists because these three are what make a write reversible, and
a skill that omits one of them in its text will omit it in practice.

Do not re-implement the write cycle. `rc-org-writer` in `rc-core` is the contract — spec
format, the preview / apply / verify / teardown cycle, marking, idempotency, and the
create-only fields that make correction a delete. A build skill emits a spec and runs it
through those phases; what belongs in the spec is domain doctrine and belongs to the build
skill. There is one answer to "how do we write to an org here", and it lives in one place
for the same reason the pack does: if every build skill invents its own level of care, the
loosest one sets the standard.

A read-only skill still says so, in the description and in the guardrails. That line is
what makes the write-capable ones legible as the exception.

### 2. Ground

Before drafting, collect what the pack already knows about the topic: the relevant
describes under `orgs/<alias>/describe/`, the matching section of the developer guide,
and any existing `notes/`. Read them. The point of the pack is that this step is a file
read and not a search.

If the pack has nothing on the topic, that is the finding. Either extend the pack first,
or write the skill with the gap marked explicitly.

### 3. Draft

Write the `SKILL.md` body. Keep it under roughly 500 lines; push detail into
`references/` and repetitive work into `scripts/`. See `assets/SKILL-template.md` for the
shape and `references/frontmatter.md` for the conventions this repo uses.

Draft freely. Do not stop to verify every sentence while writing — that is the next step,
and interleaving them produces a hedged, unreadable skill.

### 4. Verify, claim by claim

Go back through the draft and mark every factual claim about Revenue Cloud. For each one,
resolve it to `DOCS`, `PLATFORM`, `ORG`, or none of them.

`references/provenance.md` defines what counts as a claim, the three sources and how to mark
them. The short version: object names, field names, picklist values, writability, API
versions, behaviour and limits are claims; design advice, procedure and arithmetic performed
from a definition are not.

The three sources differ by how far they travel, and getting this wrong is what makes a skill
read as doctrine when it is somebody's configuration:

- `DOCS` — the v68 guide. Best practice and intended behaviour. This is what structures the
  body of a skill.
- `PLATFORM` — field metadata verified by describe: writability, picklist values and
  labels, required, defaults. It comes from the managed package, so it is the same in any org
  on the same API version. **It carries that version and never names an org**, and the linter
  fails a marker written without one.
- `ORG` — counts, distributions, how one org is loaded. It structures nothing. In a
  `SKILL.md` it is legitimate for exactly two things: showing where the guide and reality
  disagree, and declaring what could not be verified. Everything else goes to `notes/`.

**No `SKILL.md` names an org** — not in a table, a header, an anchor, an example or a
footnote, and the linter fails the build on it. The rule follows from the categories: a
PLATFORM claim does not need the org because the metadata is the same everywhere, and an ORG
claim does not belong in the body. A sentence that needs the org's name to stand up is
telling you it is not doctrine.

A claim that resolves to neither has three honest endings, and only three:

- Verify it, and mark it.
- Rewrite it as advice rather than fact ("I'd model this as..." instead of "RCA stores this in...").
- Delete it.

"Leave it, it's probably right" is not one of them. The probability that a plausible
Revenue Cloud sentence is correct is not high enough to spend a customer's implementation on.

#### Count every quantifier

A claim carrying **all**, **none**, **every**, **each**, **neither**, **no two** or **any
two** is a claim about a set, and it is verified by counting the set — against the table
printed underneath it, or against the describe it came from. Do the count; do not eyeball it.

This is a separate step because the failure has a signature: the generalisation overshoots
by one notch and the evidence sitting directly below it disproves the sentence. "Renamed on
each of the three" above a table where two of the three agree. "Does not mean the same thing
on any two of them" above a table showing two identical rows. "Quantity 10 falls in no tier"
where four quantities do. Each one is a correct observation stated one step too strongly, and
each is caught by reading the writer's own table back to them.

Prefer the counted form. "Two of the three share it and the order is the odd one out" is both
true and more useful to a reader than "all three differ", because it is what they can keep in
their head.

**What the linter's version of this does not catch**, with the case that proved it. The check
fires on quantifier words near a table. It does **not** fire on a bare cardinal asserting a
total over an enumeration, and rc-bundles shipped "the two read-only role picklists ... carry
18 values between them" above a six-row table. The real figure is nine values over four
fields: 18 counted the same nine twice, once on the component and once on the relationship
type. The table under it was also missing three of the nine, so neither the number nor the
enumeration was right, and nothing complained.

Extending the check to compare a cardinal against the row count of a table in the same
section was tried and rejected: across the repo it produced seven findings and all seven were
false, because prose near a table almost always counts a different dimension than the table's
rows — the objects in its columns, the sections above it, an org-wide total. A check that is
wrong every time trains people to ignore the linter, which costs more than the miss. So this
one stays manual, and the rule is:

> A number that totals an enumeration is verified against the enumeration, written out in
> full, in the same place. If the list is too long to write out, the number is a claim about
> a describe and is cited as one.

Watch particularly for a total that spans **two fields holding the same vocabulary**. A
picklist projected onto another object does not double the vocabulary, and counting both
copies is the easiest way to produce a confident wrong number.

#### An instrument that is not independent of what it measures

A check is worth exactly what its independence is worth. Three of this repository's worst
bugs were one bug: the reading came from, or passed through, the thing being measured, so
agreement was guaranteed and carried no information.

| What was read | What it actually measured |
|---|---|
| a delete's own reply | that the CLI had replied, not that the record was gone. Teardown reported four deletions that never happened |
| a freshness verdict for a check that could not run | that the script reached the end, not that the pack was fresh. It printed `fresh` while an SSL failure skipped its only external check |
| a pricing engine fed its own prior output | that the engine echoes its input. An unmodified quote model comes back carrying the values it arrived with |

The third is the most dangerous because it looks most like a test. A quote read from an
org, calculated without modification and compared against itself, agrees perfectly and
proves only that nothing crashed. **An oracle that does not control its inputs measures the
record, not the engine.**

Two rules already written here are the same class, which is how you know it is one: *take
the baseline before the first write*, below, and *two orgs from one build are one
observation*, in the pack's `notes/sibling-orgs.md`. Neither was recognised as an instance
at the time.

**So before trusting a check, name what would make it disagree.** If nothing would — the
reading is produced by the subject, or the verdict is produced by the check merely
finishing, or the input is the subject's own output — it is not a check. Rebuild it so the
answer comes from somewhere the subject cannot reach: ask the org, carry an `unknown`
state, construct the input.

#### Money is compared with a tolerance, and `compare.py` owns both of them

`scripts/compare.py` holds the repository's two numeric comparisons and, more usefully, the
difference between them. `same_number` asks *is this the value we sent*, tolerating only the
error a float round trip introduces. `money_equal` asks *did this come out to the amount
expected*, tolerating half a cent. Confusing them is how a test passes that should not, so
pick by the question and not by the type.

It lives beside these rules because it used to live inside one skill's private plumbing,
and was therefore rewritten — wrong — twice. The version that shipped would have reported a
list price read back as `799.8000000000001` against `799.8` as a finding.

#### Take the baseline before the first write

A count offered as evidence is taken **before the first apply**, and any count taken after
one excludes what the run created. Otherwise the run is inside its own sample.

It cost a published number here. *"`IsQuantityEditable: true` goes with a null scale method
in 87 cases out of 87"* was wrong: the figure is 85 of 85. The two extra rows were
components that same run had just created, carrying the very rule the count was offered as
evidence for. Re-querying after teardown gave the clean figure, and the correlation survived
— which is luck, not method.

This is a cousin of *a write cycle is not verified by its own logs*, and the difference
matters because the fixes are different. There the datum is **false**: a teardown reported
deletions that never happened, and asking the org replaced a lie with the truth. Here every
datum is **true** and the sample is contaminated; asking the org again proves nothing,
because the run's own records answer the query too. The fix is a baseline taken earlier, or
a filter that excludes the run. Neither rule does the other's job, so a skill that follows
only one of them can still publish a confident wrong number.

#### No catalog data in a SKILL.md

A skill carries no catalog content from any org: no product names, no SKUs or product
codes, no prices, no attribute names and no attribute values. What you cite from an org is
**structure, counts and field metadata** — which objects exist, how many rows of which
shape, what a describe says about a field. Worked examples use invented, generic names, and
say that they are invented.

The test is simple. If a claim needs a real name to stand up, it is not doctrine: it is an
implementation note about one customer, and it belongs in the pack, not in a skill.

Two reasons, and the second is the one people miss. Skills get published, shared and read
by people with no relationship to the org the examples came from. And an example built on
real catalog data quietly invites the reader to copy the catalog rather than the shape,
which is the opposite of what a skill is for — the shape travels to any org, the catalog
travels nowhere.

Counts are not catalog data and should stay. "272 component rows over 240 distinct child
products" is structure, and it is exactly the kind of evidence a reader needs to judge how
far to trust the example.

### 5. Record the deltas

Verification will turn up disagreements between the guide and the org. Those are the most
valuable output of the whole loop, and they are lost unless written down immediately.

For what the product supports in general, `DOCS` wins. For whether a field is writable,
required or read-only and what a picklist holds, `PLATFORM` wins — the describe is the org's
own answer and the guide is frequently behind it. Never average them, and never quietly
pick one.

Write each delta to `~/.claude/knowledge/revenue-cloud/notes/` with: what the guide says,
what the org shows, which org and when, and what a reader should do about it. One file per
topic, appended to over time. `references/notes-protocol.md` has the format and the rules
about what does *not* belong there.

The discipline that matters most: an ORG observation from a development or demo org is **not
doctrine**, and belongs in `notes/` rather than in a skill. Dev orgs carry leftovers from
experiments. Mark such observations as unvalidated until a customer org confirms them. A plausible pattern promoted to doctrine
from one dev org is worse than no note at all, because it reads as verified.

### 6. Review before commit

```bash
python3 scripts/lint_skill.py <path-to-skill-dir>
```

What the linter checks, in full, so you know what is left for you:

| | |
|---|---|
| frontmatter | present and well formed, `name` matching the directory, a `version` |
| description | 200 to 1024 characters, quoting trigger phrases and saying what the skill is **not** for. The ceiling matters because claude.ai rejects a longer one at upload while Claude Code loads it happily, so nothing else catches it |
| provenance | a bolded PLATFORM marker must carry an API version, written as `(v68 describe)`; claim-shaped sentences must have a `DOCS`/`ORG`/describe marker near them |
| no org named | a literal match against the aliases the pack knows and the ones this repo has used |
| quantifiers | a quantifier word within four lines of a table |
| writes: true | a preview, a confirmation and a teardown named in the body |
| shape | body length, no "when to use" heading, hedging ratio, every `references/` file mentioned, every script compiling and invoked from the body |

It catches shape, not truth, and three of its checks are narrower than they look. The human
review is not optional:

- **Org names**: the check is a literal match against known aliases. An org it has never
  heard of passes. Read for it anyway.
- **Provenance markers**: only the bolded PLATFORM form is matched, and only for the API
  version. A claim stated in plain prose is invisible to the check and still needs a source.
- **Quantifiers**: only words near a table. A bare cardinal totalling an enumeration — "18
  values between them" — is not caught, and that is the one that shipped. See **Count every
  quantifier** for why extending it was tried and rejected.
- Does every Revenue Cloud fact carry one of the three sources?
- Is the skill free of catalog data — product names, SKUs, prices, attribute names and values?
- If it writes: can every record it creates be found again and removed, and does the body say how?
- Is every unverifiable thing stated as unverifiable, in the body, where a reader will see it?
- Would someone following this skill configure something that works?
- If it writes to an org: is there a preview step, and can it be run twice safely?

#### The prose is verified against the code, not against itself

A body can be internally consistent, fully sourced, lint-clean, and still describe a script
that does something else. Nothing above catches that. The linter reads the `SKILL.md` and
never opens `scripts/`, and a reader checking the body against the body will agree with it.

An audit on 2026-11-30 found **ten** such disagreements. Nine were between a body and a
script, across **eight** distinct script files; the tenth was a `references/` file still
carrying a fact a later run had disproved. Four shapes recur, and the first is the one to
expect:

- **a sentence that was true when written.** "Re-queries every record in the log" was right
  before lookups were logged. The code grew a distinction and the sentence did not.
- **a list that stopped keeping up.** This step's own description of the linter omitted
  seven checks added after it was written, and then told a reviewer to do three of them by
  hand.
- **a claim the script never implemented.** One body promised a check against the live org's
  API version from a script that took no org argument and never made the call.
- **a snippet nobody ran.** A spec example used inline `{braces}`, which this repo's parser
  turns into a string, so anyone copying it got a type error instead of a line number.

**So: for every command a body shows and every claim it makes about what a script does, open
the script.** It is slower than reading the prose and it is the only thing that finds these.
Pay particular attention where a body uses *every*, *always* or *never* about a script's
behaviour, and where a body and a `references/` file say the same thing twice — one of the
two copies will drift first.

At **nine** skills, a manual pass over each new or changed skill is enough and no check
should be built for this. What would change the answer is the pass being skipped because it
has become long; automate it the first time it is skipped, not before.

#### Example specs are verified in two halves

An example spec ships with `<ANGLE-BRACKET>` stand-ins, so "it validates" and "it is correct"
are different claims and a single run cannot establish both.

1. **As shipped, it must be refused**, naming the placeholders. Every skill here that loads
   a spec calls the same `placeholder_error`, so the sentence is the same in all of them.
2. **With the placeholders substituted, it must be otherwise well formed.** Without this
   half, a spec could be broken in some other way and the refusal would hide it.

Run both before a commit that touches an example spec, from a clean clone rather than the
working tree.

Then commit. One skill per commit, with the deltas found in the message body. That history
is how you later reconstruct why a skill says something surprising.

## Anti-patterns

**Drafting from memory because the pack was slow to read.** The resulting skill is
indistinguishable from a verified one by anyone downstream. This is the failure mode the
repo exists to prevent and it is the easiest one to slip into.

**Hedging everything.** "May", "typically" and "in some cases" sprayed over a skill is not
provenance, it is the absence of it. Mark the claim or cut it.

**A description that only says what the skill does.** Triggering happens on the
description alone. It must also carry the phrasings a user would actually type. Skills
under-trigger far more often than they over-trigger, so write the description a little
pushier than feels natural.

**Encoding one org's configuration as the way Revenue Cloud works.** Especially from a
dev org. Say which org, and say when.

**Letting a script overwrite `notes/`.** Notes are the only part of the pack that cannot
be regenerated. Scripts append; they never rewrite.

## For agents other than Claude

Same loop, no exceptions. If your agent cannot read the pack, it cannot author for this
repo — have it draft and hand the draft to something that can verify, rather than
committing an unverified skill. See `AGENTS.md` at the repo root.
