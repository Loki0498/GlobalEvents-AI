"""Show money and dates the same way on every page."""

from datetime import date


def money(amount: int) -> str:
    """Indian format: 535000 becomes ₹5,35,000."""
    sign = "-" if amount < 0 else ""
    digits = str(abs(int(amount)))
    last_three, rest = digits[-3:], digits[:-3]
    groups = []
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return f"{sign}₹{','.join([*groups, last_three])}"


def day(value: date) -> str:
    """22 Jan 2027, with no leading zero."""
    return f"{value.day} {value:%b %Y}"


def count(number: int, word: str) -> str:
    """1 check, 2 checks."""
    return f"{number} {word}" if number == 1 else f"{number} {word}s"
