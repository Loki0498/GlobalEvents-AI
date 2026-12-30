"""Compare quotations and check a person's decision. The rules are in CLAUDE.md."""

from datetime import date

from core.formatting import money

PRICE_POINTS, SETUP_POINTS, RATING_POINTS = 50, 25, 25
MOST_USEFUL_DAYS = 3
SHORTEST_REASON = 10


def compare(quotes: list[dict], event_date: date) -> list[dict]:
    """Return the quotations with scores and reasons, best first."""
    eligible_prices = [q["price"] for q in quotes if q["backup_power"]]
    lowest = min(eligible_prices, default=None)

    results = []
    for quote in quotes:
        days_early = (event_date - quote["ready_date"]).days
        result = {**quote, "days_early": days_early, "eligible": quote["backup_power"]}
        if result["eligible"]:
            price = lowest / quote["price"] * PRICE_POINTS
            setup = max(0, min(days_early, MOST_USEFUL_DAYS)) / MOST_USEFUL_DAYS * SETUP_POINTS
            rating = quote["rating"] / 5 * RATING_POINTS
            result["points"] = (price, setup, rating)
            result["score"] = round(price + setup + rating, 1)
        else:
            result["score"] = None
        results.append(result)

    results.sort(key=lambda r: (not r["eligible"], -(r["score"] or 0), r["price"]))
    for position, result in enumerate(results):
        result["best_match"] = position == 0 and result["eligible"]
        result["why"] = _why(result, results[0], lowest)
    return results


def _why(quote: dict, best: dict, lowest: int | None) -> str:
    """One plain reason for the result."""
    if not quote["eligible"]:
        return "No backup power, which is a must-have."
    if quote["best_match"]:
        if quote["price"] == lowest:
            return "Lowest price among vendors with backup power."
        return "Highest total for price, setup time and rating."
    difference = quote["price"] - best["price"]
    if difference > 0:
        return f"{money(difference)} more than {best['vendor']}."
    return f"Scores lower than {best['vendor']} for setup time or rating."


def decision_problems(vendor: dict | None, approver: str, reason: str) -> list[str]:
    """Return what must be fixed before a decision can be saved."""
    problems = []
    if vendor is None:
        problems.append("Choose a vendor.")
    elif not vendor["eligible"]:
        problems.append(f"{vendor['vendor']} is not eligible because it has no backup power.")
    if not approver.strip():
        problems.append("Enter your name.")
    if len(reason.strip()) < SHORTEST_REASON:
        problems.append(f"Give a reason of at least {SHORTEST_REASON} characters.")
    return problems
