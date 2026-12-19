---
name: lean-review
description: Review a diff, audit a whole repo, or collect the `shortcut:` debt ledger, like the senior developer who will be paged when it breaks. Finds bugs, security and data-loss risks, scale problems, missing tests, real slowness, and code that should not exist. Use when asked to review a change, PR or branch, audit a codebase, or list deferred shortcuts. Reports only; changes no code.
---

# Lean Review

Three modes, all report-only: **review** a change, **audit** a repo, or collect the **debt** ledger. Order of importance: correct, safe, holds under load, tested, fast, lean. Lean still matters: every extra line must be read, tested and fixed later.

This is the tier 2 self-review procedure of `code-verification`, and a full report the user asked for: give it in full. Cite this pack's rules by ID when a finding breaks one (`frontend-standards H6`).

Adapted from Ponytail (MIT, © 2026 DietrichGebert); see `.agents/THIRD_PARTY_NOTICES.md`.

## 1. Understand first

**Review mode.** Review what the user names: uncommitted or staged changes, a branch, a PR, or files. Nothing named: the uncommitted changes, or the last commit if there are none. Read the diff, then the code it touches: callers of every changed function, the functions it calls, the tests. A change can break code it does not touch. When a signature, return value or behavior changes, grep every caller.

**Audit mode.** Audit what the user names: a folder, a package, or the whole repo. Read the README, build and deploy config, dependency list, entry points (main, routes, handlers, jobs, CLI commands) and tests. In a big repo, go deep where a mistake costs the most (input from users, money, auth, data writes, background jobs, shared state), not file by file, and say what you did not read.

**Both.** Trace the real flow: where data comes in, what is stored, what goes out. Find the expected load in the repo (README, deploy config): one person running a script, or many users and processes at once. Judge scale against that, and say which load you assumed. Read the project's `agentic/` documents if they exist: a change that contradicts an approved document is a finding.

## 2. Look for

1. **Bug:** wrong result, crash, missed edge case (empty, zero, last item, rounding, time zones), a caller broken by the change, a fix applied in one caller while the shared function stays broken (`minimal-change` H2), the same rule applied differently in two places.
2. **Risk:** security holes (injection, weak randomness, secrets in code, missing checks on user input), data loss (errors swallowed, writes in the wrong order, no transaction).
3. **Scale:** fine for one user, wrong for many: check-then-write races, the same work done by every process, memory or lists that only grow, a query per item, O(n²) on big input, per-process state that must be shared.
4. **Missing test:** risky logic (a branch, a parser, money, security, data writes, a bug fix) with no test that fails when it breaks (`minimal-change` H3). One good test, not coverage.
5. **Speed:** big slowdowns are problems. Small wins (work repeated in a hot loop) are suggestions.
6. **Lean:** code that should not exist or should be smaller.
   - delete: dead code, unused options, flags and config, speculative features
   - reuse: the repo already has this helper (name the path)
   - stdlib / native: the standard library or platform already does it; a dependency doing what a few lines can
   - yagni: an interface with one implementation, a wrapper that only passes calls through, config nobody sets
   - merge: near-copies that must change together
   - split: one function doing several unrelated jobs. Split by job, never by line count.

## 3. Check before you report

- Every finding needs a concrete case: "this input or situation leads to this wrong result". No case, no finding.
- Re-read the lines and confirm: the caller exists, the value can really be empty. Before calling code unused, grep the whole tree, including tests, fixtures, config, and string or dynamic references.
- A `shortcut:` comment that names its limit (`minimal-change` H5) is a decision, not a finding, unless the expected load already crosses it.
- Propose the smallest fix that works. Prefer fixes that delete code. Never add layers, frameworks or config the problem does not need.
- No style taste, no "consider", no vague worries.

## 4. Output

Very simple English: short sentences, everyday words. Explain a technical term the first time you use it. The reader may never have seen this code.

Start with `What this change does:` (review) or `What this repo does:` plus the load you assumed (audit), in two or three sentences.

Then the findings in three groups, skipping empty groups:
- **Must fix:** bug, security, data loss, breaks at the expected load, violates a hard rule.
- **Should fix:** risky code without a test, real slowness, duplication, a function that mixes jobs, code that should not exist.
- **Nice to have:** small speed-ups, shorter forms.

Number findings across all groups, so the user can say "fix 2 and 5". In audit mode, at most 20; say how many smaller ones you left out. Every finding has four parts, one or two short sentences each:

```md
2. **Orders land on the wrong day** (`billing/close_day.py:40-52`)
   - **What this is:** At midnight this job closes the day and bills that day's orders.
   - **Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.
   - **Fix:** Compute the day once in the shop's time zone. One line, nothing else changes.
   - **If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.
```

End with:
- `Verdict:` `Ship.`, `fix 1 and 3 first.`, or (audit) healthy or what to fix first.
- `Lean: -<N> lines possible.` when lean findings exist.
- `Not checked:` what mattered and could not be checked or run (`code-verification` H2).

Nothing found: the opening lines, then `Looks good. Ship.` (or `Healthy. Nothing to fix.`) and one line on what you checked.

Per `code-verification` H3, findings are reported before anything is fixed. Fix only what the user picks.

## 5. Debt mode

Every deliberate shortcut carries a comment `shortcut: <the limit>, <when to upgrade>` (`minimal-change` H5). Collect them so a deferral cannot quietly become permanent.

Scan, skipping `.git` and everything `.gitignore` ignores:

```sh
git grep --untracked --exclude-standard -nE '(#|//|/[*]|--) ?shortcut:'
```

Outside a git repository, use `git grep --no-index --exclude-standard` with the same pattern. Add comment prefixes your stack uses. If the user names their own marker (`TODO`, `HACK`), grep for that instead. Skip hits that are not a deferral (a note about a keyboard shortcut).

One row per marker, grouped by file:

`<file>:<line>, <what was simplified>. ceiling: <the limit>. upgrade: <the trigger>.`

Tag any marker that names no upgrade trigger `no-trigger`: those are the ones that rot. End with `<N> markers, <M> with no trigger.` Nothing found: `No shortcut debt.` Write the ledger to a file only when asked.
