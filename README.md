# Adoption Signals Digest

**A bi-weekly, automated Slack digest that turns raw CRM + product-usage data into prioritized, action-ready talking points for a Customer Success team.**

This repo documents the design and evolution of a system I conceived and built end-to-end: concept, data model, business rules, and iteration based on real team feedback. It's written up here for portfolio purposes: the code shown is illustrative pseudocode, not the production implementation, and all company/client/employee names below are fictional.

**[Try the interactive demo](https://claude.ai/code/artifact/ec4e2244-7443-4712-9a94-ccfd2f59580f)** (click into the thread to see the overflow pattern), or open `docs/index.html` locally.

---

## The problem

A B2B SaaS company's Customer Success (CS) team owned ~400 accounts across a dozen account managers. Two things were hard to see without manual digging:

1. **Good news worth acting on**: a client crossing a usage milestone, launching something new, or going live for the first time. These are natural, low-friction reasons to reach out and build the relationship, but nobody was tracking them systematically.
2. **Quiet accounts worth worrying about**: clients with no recent activity, no recent admin logins, no recent engagement. Early churn risk, invisible until the renewal conversation.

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
| **Went live** | A previously-created deliverable was published/went live in the last 15 days (tracked independently from "created": creation is not the same as live) |
| **New capability adopted** | Account used a specific product feature (e.g. "IdeaBoard") for the first time ever, not just recently |
| **Quiet account** | No new activity in 60+ days: surfaced as a check-in prompt, not a celebration |
| **Admin inactivity** | No admin/manager user has logged in for 30+ days |

Each account's bullet ends with its **last touch date**: the most recent personal contact (a call, an email, a meeting) logged against that account in the CRM, not a product-usage timestamp. Accounts within each section are sorted **oldest-touch-first**, so the owner's attention goes to the most overdue relationship, not just the most recent news. When an account has more than one signal at once, they're combined on a single line with a middle dot.

## Example output (fictional data)

```
📣 Celebration & Nurture digest: 16/11/2026

Here's the bi-weekly roundup of client wins worth celebrating and accounts
that could use a nurture touch, based on activity over the last two weeks.

@Jordan: 25 of 38 accounts triggered a signal this cycle

🎉 Celebrations
Stadt Ravensholm: crossed 1,000 registered members (currently 1,000+) · created 2 new projects, last touch date 03/11/2026
Dunmara City Council: published 1 project · now live, last touch date 06/11/2026
Comune di San Vitale: first use of IdeaBoard, last touch date 10/11/2026
Gemeente Ooievaarsveld: created 1 new project, last touch date 11/11/2026
City of Brackwell: first use of TownFund · created 1 new project, last touch date 13/11/2026

💊 Nurture
Nordwatt Energie AG: no new project activity in 60+ days, last touch date 21/09/2026
Stadt Dorngau: no admin activity in 30+ days, last touch date 29/10/2026
BrightGrid Utilities: no new project activity in 60+ days, last touch date 30/10/2026
Hollowmere kommun: no admin activity in 30+ days, last touch date 06/11/2026
Stadt Ehrenfeld: no new project activity in 60+ days, last touch date 10/11/2026

📎 Full lists (13 celebrations, 12 nurture) continue in thread.

Accounts are sorted by last touch date, never-touched first. In the thread:
celebrations are listed in full first, followed by nurture.
```

## How I built this

I didn't write the production code myself. I designed it: which signals were worth tracking, what counts as a milestone, how accounts should be prioritized, what the message should sound like. I built the actual implementation by directing an AI agent (Claude) the way I'd brief an engineer, except here the "engineer" reads a plain-language specification and runs it directly, rather than writing code I'd then maintain myself.

That's a different kind of building than writing code by hand, but it's still a real iteration loop: being precise about what I wanted, noticing when the output didn't match it, and reworking the spec until it did.

## Things I ran into and fixed

- **A milestone kept firing every single time**, instead of only the moment an account crossed it. I changed the logic so it only speaks up on the actual crossing.
- **A line once described an account using a feature it had never touched.** The agent had guessed instead of checking. I added a simple rule: nothing gets written unless there's a real record behind it.
- **Test and demo accounts were sneaking into the celebrations**, inflating the "new project" count. I taught it to recognize and skip them.
- **The digest once landed on a weekend**, which reads as low-effort. I adjusted the schedule so it always lands on the nearest working day.
- **Two account managers happened to share a first name**, and their digests briefly crossed into the same channel. Matching on full names fixed it.
- **With some owners managing 30+ accounts, one giant message got unreadable.** I settled on showing the five most important items per section up front, with the rest one click away in a thread.
- **Exact numbers can say more than intended about an account's actual scale.** Milestone counts are rounded down before they're shown (1,247 becomes "1,240+").

## Early impact

After the pilot had been running long enough to measure, I ran an internal analysis of the first results. The numbers below are rounded and generalized to protect confidential account-level data, and I'm deliberately carrying over the same caveats the original analysis used: this is suggestive, not proof, and was explicitly scheduled for a confirmatory re-test once the comparison group had caught up in exposure time.

- **The classification holds up.** Across roughly 190 accounts, "quiet" versus "celebrated" lined up with a consistent gap of about 3.7 points in actual platform health scores, and that gap held across every single account owner's book. The digest is pointing at the right accounts, not noise.
- **Early velocity signal.** Accounts exposed to the digest for about 12 weeks improved their health score roughly 13x faster per week than a comparison group exposed for only about 5 weeks. That's a promising early read, not a finished result: the comparison group was small, non-randomly assigned, and had far less exposure time, which is exactly why a re-test was already scheduled rather than calling it a win.
- **Not just the small accounts.** In the longest-running pilot books, roughly three-quarters of revenue sat on accounts that had improved since rollout, versus about a quarter in the comparison group. The signal wasn't concentrated in low-value accounts.

## Why this mattered

This moved the team from *reactive* account management (catching issues at renewal time) to *proactive* relationship management (celebrating wins and catching disengagement while there's still time to act on it): no new manual task added to anyone's week.

## Stack (generic)

- Scheduled job runner (cron-based trigger)
- CRM API (account ownership, relationship-health scores, last-touch dates)
- Product analytics data warehouse (SQL queries for usage events)
- Team chat API (message + threaded-reply delivery, per-channel routing)

---

*Concept, data model, and business rules designed and iterated by me. Code in this repo is illustrative pseudocode written for this portfolio writeup, not the original production source.*
