"""Validated revenue growth analytics using synthetic product events.

This script intentionally uses the Python standard library so the portfolio
artifact can run in a lightweight review environment. It validates a user-event
extract, then computes funnel conversion, cohort retention, revenue segments,
and churn-risk status.
"""

from __future__ import annotations

import csv
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable


LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ANALYSIS_DATE = date(2026, 4, 30)

FUNNEL_STEPS = ["visit", "signup", "activation", "trial", "paid"]
ACTIVE_EVENTS = {"activation", "trial_started", "paid_conversion", "product_active", "expansion"}
REVENUE_EVENTS = {"paid_conversion", "product_active", "expansion"}


class RevenueValidationError(Exception):
    """Raised when deterministic revenue analytics validation fails."""


@dataclass(frozen=True)
class ValidationResult:
    name: str
    failing_rows: int
    detail: str = ""


def read_events(path: Path = DATA_DIR / "user_events_sample.csv") -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def month_key(value: date) -> str:
    return value.strftime("%Y-%m")


def month_diff(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + (end.month - start.month)


def safe_divide(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def to_float(value: str | float | None) -> float:
    return float(value or 0)


def validate_events(events: list[dict[str, str]]) -> list[ValidationResult]:
    required_columns = {
        "event_id",
        "user_id",
        "event_date",
        "acquisition_channel",
        "account_segment",
        "event_name",
        "funnel_step",
        "revenue_amount",
    }
    results: list[ValidationResult] = []

    missing_columns = required_columns - set(events[0]) if events else required_columns
    results.append(ValidationResult("required_columns_present", len(missing_columns), ",".join(sorted(missing_columns))))

    event_ids = [event["event_id"] for event in events]
    duplicate_event_ids = len(event_ids) - len(set(event_ids))
    results.append(ValidationResult("unique_event_id", duplicate_event_ids))

    bad_events = []
    bad_revenue_events = []
    for event in events:
        parse_date(event["event_date"])
        funnel_step = event["funnel_step"]
        revenue_amount = to_float(event["revenue_amount"])
        if funnel_step and funnel_step not in FUNNEL_STEPS:
            bad_events.append(event["event_id"])
        if revenue_amount < 0 or (revenue_amount > 0 and event["event_name"] not in REVENUE_EVENTS):
            bad_revenue_events.append(event["event_id"])
    results.append(ValidationResult("valid_funnel_steps", len(bad_events), ",".join(bad_events)))
    results.append(ValidationResult("valid_revenue_events", len(bad_revenue_events), ",".join(bad_revenue_events)))

    journey_failures = []
    step_dates = first_funnel_step_dates(events)
    for user_id, steps in step_dates.items():
        previous_date = None
        previous_step = None
        for step in FUNNEL_STEPS:
            current_date = steps.get(step)
            if current_date and previous_date and current_date < previous_date:
                journey_failures.append(f"{user_id}:{previous_step}>{step}")
            if current_date:
                previous_date = current_date
                previous_step = step
    results.append(ValidationResult("funnel_step_order", len(journey_failures), ",".join(journey_failures)))

    failing = [result for result in results if result.failing_rows > 0]
    if failing:
        details = "; ".join(f"{result.name}={result.detail or result.failing_rows}" for result in failing)
        raise RevenueValidationError(f"Event validation failed: {details}")
    return results


def first_funnel_step_dates(events: Iterable[dict[str, str]]) -> dict[str, dict[str, date]]:
    step_dates: dict[str, dict[str, date]] = defaultdict(dict)
    for event in events:
        step = event["funnel_step"]
        if not step:
            continue
        event_date = parse_date(event["event_date"])
        current = step_dates[event["user_id"]].get(step)
        if current is None or event_date < current:
            step_dates[event["user_id"]][step] = event_date
    return step_dates


def build_funnel_summary(events: list[dict[str, str]]) -> list[dict[str, object]]:
    step_dates = first_funnel_step_dates(events)
    top_users = len([user_id for user_id, steps in step_dates.items() if "visit" in steps])
    prior_users = None
    rows = []
    for step in FUNNEL_STEPS:
        users = sum(1 for steps in step_dates.values() if step in steps)
        rows.append(
            {
                "funnel_step": step,
                "users": users,
                "conversion_from_prior_step": round(safe_divide(users, prior_users), 4) if prior_users is not None else 1.0,
                "conversion_from_top": round(safe_divide(users, top_users), 4),
            }
        )
        prior_users = users
    return rows


def build_channel_summary(events: list[dict[str, str]]) -> list[dict[str, object]]:
    users_by_channel: dict[str, set[str]] = defaultdict(set)
    paid_by_channel: dict[str, set[str]] = defaultdict(set)
    revenue_by_channel: dict[str, float] = defaultdict(float)
    for event in events:
        if event["funnel_step"] == "visit":
            users_by_channel[event["acquisition_channel"]].add(event["user_id"])
        if event["funnel_step"] == "paid":
            paid_by_channel[event["acquisition_channel"]].add(event["user_id"])
        revenue_by_channel[event["acquisition_channel"]] += to_float(event["revenue_amount"])

    rows = []
    for channel in sorted(users_by_channel):
        visitors = len(users_by_channel[channel])
        paid_customers = len(paid_by_channel[channel])
        rows.append(
            {
                "acquisition_channel": channel,
                "visitors": visitors,
                "paid_customers": paid_customers,
                "visitor_to_paid_rate": round(safe_divide(paid_customers, visitors), 4),
                "revenue_amount": round(revenue_by_channel[channel], 2),
            }
        )
    return rows


def first_signup_dates(events: list[dict[str, str]]) -> dict[str, date]:
    signups: dict[str, date] = {}
    for event in events:
        if event["event_name"] != "signup":
            continue
        event_date = parse_date(event["event_date"])
        current = signups.get(event["user_id"])
        if current is None or event_date < current:
            signups[event["user_id"]] = event_date
    return signups


def build_cohort_retention(events: list[dict[str, str]]) -> list[dict[str, object]]:
    signup_dates = first_signup_dates(events)
    cohort_users: dict[str, set[str]] = defaultdict(set)
    active_users: dict[tuple[str, int], set[str]] = defaultdict(set)
    revenue: dict[tuple[str, int], float] = defaultdict(float)

    for user_id, signup_date in signup_dates.items():
        cohort_users[month_key(signup_date)].add(user_id)

    for event in events:
        user_id = event["user_id"]
        if user_id not in signup_dates or event["event_name"] not in ACTIVE_EVENTS:
            continue
        signup_date = signup_dates[user_id]
        event_date = parse_date(event["event_date"])
        months_since_signup = month_diff(signup_date, event_date)
        if months_since_signup < 0:
            continue
        key = (month_key(signup_date), months_since_signup)
        active_users[key].add(user_id)
        revenue[key] += to_float(event["revenue_amount"])

    rows = []
    for cohort_month in sorted(cohort_users):
        max_month = max([month for (cohort, month) in active_users if cohort == cohort_month] or [0])
        for months_since_signup in range(max_month + 1):
            key = (cohort_month, months_since_signup)
            cohort_size = len(cohort_users[cohort_month])
            active_count = len(active_users.get(key, set()))
            rows.append(
                {
                    "signup_cohort_month": cohort_month,
                    "months_since_signup": months_since_signup,
                    "cohort_users": cohort_size,
                    "active_users": active_count,
                    "logo_retention_rate": round(safe_divide(active_count, cohort_size), 4),
                    "retained_revenue": round(revenue.get(key, 0.0), 2),
                }
            )
    return rows


def build_user_segments(events: list[dict[str, str]]) -> list[dict[str, object]]:
    first_signup = first_signup_dates(events)
    first_paid: dict[str, date] = {}
    last_active: dict[str, date] = {}
    revenue: dict[str, float] = defaultdict(float)
    profile: dict[str, dict[str, str]] = {}

    for event in events:
        user_id = event["user_id"]
        profile.setdefault(
            user_id,
            {
                "acquisition_channel": event["acquisition_channel"],
                "account_segment": event["account_segment"],
            },
        )
        event_date = parse_date(event["event_date"])
        if event["event_name"] == "paid_conversion":
            first_paid[user_id] = min(first_paid.get(user_id, event_date), event_date)
        if event["event_name"] in ACTIVE_EVENTS:
            last_active[user_id] = max(last_active.get(user_id, event_date), event_date)
        revenue[user_id] += to_float(event["revenue_amount"])

    rows = []
    for user_id in sorted(profile):
        lifetime_revenue = revenue[user_id]
        paid_date = first_paid.get(user_id)
        active_date = last_active.get(user_id)
        if lifetime_revenue >= 1000:
            revenue_segment = "high_value"
        elif lifetime_revenue > 0:
            revenue_segment = "paid"
        elif user_id in first_signup:
            revenue_segment = "activated_or_prospect"
        else:
            revenue_segment = "visitor_only"

        if paid_date is None:
            lifecycle_status = "not_paid"
        elif active_date and (ANALYSIS_DATE - active_date).days > 45:
            lifecycle_status = "churn_risk"
        else:
            lifecycle_status = "active_paid"

        rows.append(
            {
                "user_id": user_id,
                "acquisition_channel": profile[user_id]["acquisition_channel"],
                "account_segment": profile[user_id]["account_segment"],
                "signup_date": first_signup.get(user_id).isoformat() if user_id in first_signup else None,
                "paid_conversion_date": paid_date.isoformat() if paid_date else None,
                "last_active_date": active_date.isoformat() if active_date else None,
                "lifetime_revenue": round(lifetime_revenue, 2),
                "revenue_segment": revenue_segment,
                "lifecycle_status": lifecycle_status,
            }
        )
    return rows


def summarize_growth(events: list[dict[str, str]]) -> dict[str, object]:
    validation_results = validate_events(events)
    funnel = build_funnel_summary(events)
    paid_customers = next(row["users"] for row in funnel if row["funnel_step"] == "paid")
    visitors = next(row["users"] for row in funnel if row["funnel_step"] == "visit")
    segments = build_user_segments(events)
    total_revenue = sum(row["lifetime_revenue"] for row in segments)
    churn_risk_customers = sum(1 for row in segments if row["lifecycle_status"] == "churn_risk")
    return {
        "event_count": len(events),
        "validation_checks": len(validation_results),
        "visitors": visitors,
        "paid_customers": paid_customers,
        "visitor_to_paid_rate": round(safe_divide(paid_customers, visitors), 4),
        "total_revenue": round(total_revenue, 2),
        "churn_risk_customers": churn_risk_customers,
        "funnel": funnel,
        "channel_summary": build_channel_summary(events),
        "cohort_retention": build_cohort_retention(events),
        "customer_segments": segments,
    }


def run_analysis() -> dict[str, object]:
    LOGGER.info("Loading synthetic revenue growth events")
    return summarize_growth(read_events())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(run_analysis(), indent=2, sort_keys=True))
