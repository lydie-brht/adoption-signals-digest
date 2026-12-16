"""
Illustrative pseudocode for the Adoption Signals Digest.

This is a from-scratch reconstruction written for a portfolio writeup -
it shows the SHAPE of the logic (signal computation, stateless dedup,
sorting, overflow), not the original production source or data schema.
All names/tools are generic/fictional.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass
class Account:
    name: str
    owner: str
    last_touch: date
    relationship_score: float  # lower = more at-risk
    usage_count: int
    new_projects_15d: int
    went_live_15d: bool
    days_since_activity: int
    channel_id: str


MILESTONE_BANDS = [50, 100, 500, 1_000, 10_000, 20_000, 50_000]


def milestone_band(count: int) -> int:
    """Highest band crossed by `count`, or 0 if none."""
    crossed = [b for b in MILESTONE_BANDS if count >= b]
    return max(crossed, default=0)


def previous_run_date(today: date) -> date:
    """Stateless lookback: bi-weekly schedule means prev run is ~14 days back."""
    return today - timedelta(days=14)


def round_down_with_plus(n: int) -> str:
    """Privacy-conscious display: never show an exact count."""
    step = 10
    rounded = (n // step) * step
    return f"{rounded:,}+"


def compute_signals(account: Account, usage_history: dict[date, int], today: date) -> list[str]:
    """Return the list of signal strings for one account, or [] if none fired."""
    signals = []

    # Milestone: fires only on the run where the band actually changes (no DB needed)
    prev_count = usage_history.get(previous_run_date(today), 0)
    if milestone_band(account.usage_count) > milestone_band(prev_count):
        band = milestone_band(account.usage_count)
        signals.append(f"crossed {band:,} registered users (currently {round_down_with_plus(account.usage_count)})")

    if account.went_live_15d:
        signals.append("published a project - now live")
    elif account.new_projects_15d == 1:
        signals.append("created 1 new project")
    elif account.new_projects_15d > 1:
        signals.append(f"created {account.new_projects_15d} new projects")

    if account.days_since_activity >= 60:
        signals.append("no new activity in 60+ days (check-in opportunity)")

    return signals


def sort_most_urgent_first(accounts: list[Account]) -> list[Account]:
    """At-risk accounts (lowest relationship score, then oldest touch) float to the top."""
    return sorted(accounts, key=lambda a: (a.relationship_score, a.last_touch))


def build_digest(owner: str, accounts: list[Account], top_n: int = 5) -> tuple[str, str | None]:
    """Returns (main_message, overflow_thread_reply_or_None)."""
    ordered = sort_most_urgent_first(accounts)
    main, overflow = ordered[:top_n], ordered[top_n:]

    lines = [f"📣 Celebration & Nurture digest - @{owner}", f"{len(accounts)} accounts have a signal this run", ""]
    for a in main:
        lines.append(f"• {a.name} - last touch {a.last_touch:%d/%m/%Y}")

    overflow_msg = None
    if overflow:
        overflow_lines = [f"{a.name} - last touch {a.last_touch:%d/%m/%Y}" for a in overflow]
        overflow_msg = "\n".join(overflow_lines)

    return "\n".join(lines), overflow_msg
