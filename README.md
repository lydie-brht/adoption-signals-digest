# Adoption Signals Digest

**A bi-weekly, automated Slack digest that turns raw CRM + product-usage data into prioritized, action-ready talking points for a Customer Success team.**

This repo documents the design and evolution of a system I conceived and built end-to-end: concept, data model, business rules, and iteration based on real team feedback. It's written up here for portfolio purposes - the code shown is illustrative pseudocode, not the production implementation, and all company/client/employee names below are fictional.

**[Try the interactive demo](https://claude.ai/code/artifact/ec4e2244-7443-4712-9a94-ccfd2f59580f)** (click into the thread to see the overflow pattern), or open `docs/index.html` locally.

---

## The problem

A B2B SaaS company's Customer Success (CS) team owned ~400 accounts across a dozen account managers. Two things were hard to see without manual digging:

1. **Good news worth acting on** - a client crossing a usage milestone, launching something new, or going live for the first time. These are natural, low-friction reasons to reach out and build the relationship, but nobody was tracking them systematically.
2. **Quiet accounts worth worrying about** - clients with no recent activity, no recent admin logins, no recent engagement. Early churn risk, invisible until the renewal conversation.

Account managers were relying on memory and ad-hoc CRM browsing to catch either signal. Nothing surfaced it to them proactively, and nothing prioritized *which* quiet client to check on first.

## The idea

A scheduled job that:
- Pulls account ownership + relationship-health data from the CRM
- Pulls usage/activity events from the product's analytics warehouse
- Computes a small set of well-defined **signals** per account (milestones, new activity, going-quiet)
- Groups them by account owner, **sorts by urgency** (most at-risk first), and
- Posts a digest to each owner's team-chat channel, twice a month, with deep links straight into the relevant CRM record or product page

No new dashboard to check. The information comes to the owner, pre-sorted, pre-filtered, with a one-click path to act on it.

## Signals shipped

| Signal | Definition |
|---|---|
| **Usage milestone** | Account crosses a meaningful usage threshold (e.g. 50 / 100 / 500 / 1,000 / 10,000 registered users) since the last run |
| **New project created** | Account created a new deliverable/project in the last 15 days |
| **Went live** | A previously-created deliverable was published/went live in the last 15 days (tracked independently from "created" - creation ≠ live) |
| **New capability adopted** | Account used a product capability for the first time ever (vs. just recently) |
| **Quiet account** | No new activity in 60+ days - surfaced as a check-in prompt, not a celebration |
| **Admin inactivity** | No admin/manager user has logged in for 30+ days |

Each account's bullet ends with its last-touch date, and accounts within each section are sorted **oldest-touch-first** so the owner's attention goes to the most overdue relationship, not just the most recent news.

## Example output (fictional data)

```
📣 Celebration & Nurture digest - @Jordan
3 of 41 accounts have a signal this run

🎉 Celebrations (2)
• Riverside Co-op - crossed 1,000 registered users (currently 1,000+) - last touch 02/09/2026
• Maple & Co - published 1 new project - now live - last touch 28/08/2026

💊 Nurture (1)
• Dunmore Logistics - no new activity in 60+ days (check-in opportunity) - last touch 14/06/2026

_Accounts are ordered with the ones most in need of attention first._
```

## Built and run as an AI agent, not a script

The production job isn't a traditional codebase. Every run is executed by an LLM agent, reading a structured specification I authored and iterated like a piece of software, not a one-off prompt. That choice is the real engineering substance of this project, and it brought its own discipline:

**Spec-as-code.** The full decision logic (signal definitions, thresholds, sort order, formatting rules, edge cases) lives in one versioned natural-language specification the agent executes on every run. I treated it the way I'd treat a function: named inputs, explicit rules, documented edge cases, a change log.

**Guardrails against hallucination.** An LLM agent will happily describe something plausible that isn't backed by real data if the spec leaves room for it. Early on it invented a signal from a loosely joined record. The fix was a hard constraint in the spec: no signal renders without a real, linkable source record behind it. No record, no line. This is the same discipline as input validation in conventional code, just applied to a prompt.

**Regression testing a prompt.** Changes to the spec were verified with byte-level diffs against the live deployed version before and after each edit, and validated against real test sends, the same rigor as a code review and a staging deploy, adapted to a system where the "binary" is a prompt string.

**Debugging prompt drift.** The agent's live output quietly reverted to an older formatting pattern weeks after the spec had explicitly changed it, most likely pattern-matching on old messages still visible in the channel history rather than on the current spec. Diagnosing that (and hardening the spec with explicit, repeated "hard rule" callouts at the exact point of drift) is a debugging skill specific to LLM-executed systems: the failure mode isn't a stack trace, it's a subtly wrong sentence in a Slack message.

**Designing for statelessness.** Because the agent has no memory between runs, every piece of logic that would normally lean on a database (has this milestone already fired, which run is "previous") had to be re-derivable from timestamps and a known schedule alone. That constraint shaped the architecture from day one.

In short: the AI isn't a feature bolted onto this project, it's the runtime. Specifying, testing, and hardening its behavior with the same rigor as conventional software is the skill on display here.

## Engineering challenges and how they were solved

**Stateless milestone dedup.** A milestone shouldn't fire every single run once an account has crossed it - only the run where the crossing actually happens. Rather than maintain a separate state store, the system computes "current band" vs. "band as of the previous scheduled run" directly from timestamped usage events, using the known bi-weekly schedule to derive the previous-run cutoff date. If the band changed, it fires; if not, it stays silent. No database required.

**Avoiding noisy/spurious signals.** An early version free-generated a "new capability" line even when there was no concrete record backing it (hallucinated from loosely-joined data). Fixed by requiring every signal to carry a real foreign-key reference before it's allowed to render - a signal with no linkable source record is dropped, never invented.

**Test/demo data exclusion.** Internal test and demo accounts were polluting the new-project signal. Fixed with a whole-token filter on project naming (matching `test`, `copy`, `demo`, etc. as standalone segments) so legitimate projects with similar substrings weren't falsely excluded.

**Working-day aware scheduling.** A send landing on a weekend reads as low-effort. The job is scheduled with shadow trigger days around the 1st and 15th, and a gate step only allows the "real" send to go out on the nearest weekday, with all other trigger days exiting silently.

**Routing collisions.** Two account owners shared a first name, and name-based channel routing sent both of their digests to the same channel. Fixed by falling back to full-name matching wherever a collision is possible - a small thing, but a good reminder that routing logic should never assume uniqueness it hasn't verified.

**Overflow without noise.** Showing every signal for every account in one message doesn't scale past a handful of accounts. The digest shows the top 5 highest-priority items per section in the main message, with the remainder posted as a threaded reply - keeping the main channel view skimmable while nothing is lost.

**Privacy-conscious numbers.** Exact user counts can reveal more than intended about a client's actual scale. Milestone counts are always rounded down to the nearest round number with a "+" suffix (e.g. 1,247 → "1,240+"), never shown exact.

## Why this mattered

This moved the team from *reactive* account management (catching issues at renewal time) to *proactive* relationship management (celebrating wins and catching disengagement while there's still time to act on it) - without adding a single manual task to anyone's week.

## Stack (generic)

- Scheduled job runner (cron-based trigger)
- CRM API (account ownership, relationship-health scores, last-touch dates)
- Product analytics data warehouse (SQL queries for usage events)
- Team chat API (message + threaded-reply delivery, per-channel routing)

---

*Concept, data model, and business rules designed and iterated by me. Code in this repo is illustrative pseudocode written for this portfolio writeup, not the original production source.*
