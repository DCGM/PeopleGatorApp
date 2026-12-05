"""Person life dates with a Wikidata time precision (#213).

A life date is stored as the first day of its period plus a precision on
Wikidata's scale (0 = billion years ... 9 = year, 10 = month, 11 = day). The API
accepts and produces year, month and day precision only: a date is written as
``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD`` and its precision follows that format
unless a coarser one is given explicitly.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, MutableMapping
from datetime import date, datetime
from enum import IntEnum

from people_gator_api.schemas.missing import MISSING, is_missing


class DatePrecision(IntEnum):
    """Wikidata time precisions the API accepts and produces."""

    YEAR = 9
    MONTH = 10
    DAY = 11


MIN_STORED_PRECISION = 0
"""Wikidata's coarsest precision (billion years); the stored scale is 0-11."""

LIFE_DATE_FIELDS = ("birth_date", "death_date")
PRECISION_SUFFIX = "_precision"
LIFE_DATE_PATTERN = r"^[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?$"
LIFE_DATE_FORMAT_MESSAGE = "dates must be YYYY, YYYY-MM or YYYY-MM-DD"
PERSON_DATES_MESSAGE = "death_date must not be earlier than birth_date"

_LIFE_DATE = re.compile(LIFE_DATE_PATTERN)


def precision_field(name: str) -> str:
    """``birth_date`` -> ``birth_date_precision``."""
    return name + PRECISION_SUFFIX


def parse_life_date(value: object) -> tuple[date, DatePrecision]:
    """Read a submitted life date as (period start, precision of its format).

    A ``date`` is a full day. Strings are ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``
    for a real calendar date from year 1.
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        return value, DatePrecision.DAY
    if isinstance(value, str) and _LIFE_DATE.fullmatch(value):
        year, month, day = (int(part) for part in (value[:4], value[5:7] or 1, value[8:10] or 1))
        try:
            start = date(year, month, day)
        except ValueError:
            raise ValueError(LIFE_DATE_FORMAT_MESSAGE) from None
        return start, DatePrecision(9 + value.count("-"))
    raise ValueError(LIFE_DATE_FORMAT_MESSAGE)


def period_start(value: date, precision: int) -> date:
    """First day of the year or month containing ``value``; days are unchanged.

    Coarser stored precisions use the year: the API never produces them.
    """
    if precision >= DatePrecision.DAY:
        return value
    if precision == DatePrecision.MONTH:
        return value.replace(day=1)
    return value.replace(month=1, day=1)


def format_life_date(value: date, precision: int) -> str:
    """``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD`` for the given precision."""
    text = value.isoformat()
    if precision >= DatePrecision.DAY:
        return text
    return text[:7] if precision == DatePrecision.MONTH else text[:4]


def normalize_life_dates(data: MutableMapping[str, object]) -> None:
    """Resolve submitted dates and optional precisions in a request in place.

    A present date gets its precision: the explicit one (year, month or day, no
    finer than the submitted format) or the one its format implies. The date
    becomes its period start. A null or absent date takes no precision.
    """
    for name in LIFE_DATE_FIELDS:
        key = precision_field(name)
        value = data.get(name, MISSING)
        precision = data.get(key)
        if is_missing(precision):
            precision = None
        if is_missing(value) or value is None:
            if precision is not None:
                raise ValueError(f"{key} requires {name}")
            if value is None:
                data[key] = None
            else:
                # A null precision without its date changes nothing, like omitting it.
                data.pop(key, None)
            continue
        start, derived = parse_life_date(value)
        if precision is None:
            precision = derived
        elif isinstance(precision, bool) or not isinstance(precision, int) or precision not in tuple(DatePrecision):
            raise ValueError(f"{key} must be 9 (year), 10 (month) or 11 (day)")
        elif precision > derived:
            raise ValueError(f"{key} must not be finer than {name}")
        data[name] = period_start(start, precision)
        data[key] = int(precision)


def format_life_dates(data: MutableMapping[str, object]) -> None:
    """Render stored dates at their precision for a response, in place.

    Values without a stored precision (older Weaviate mirrors) take the precision
    of their format; an already rendered value is kept.
    """
    for name in LIFE_DATE_FIELDS:
        key = precision_field(name)
        value = data.get(name)
        if value is None or is_missing(value):
            data[key] = None
            continue
        start, derived = parse_life_date(value)
        precision = data.get(key)
        precision = derived if precision is None or is_missing(precision) else int(precision)  # type: ignore[call-overload]
        data[name] = format_life_date(start, precision)
        data[key] = precision


def stored_life_date(value: object) -> date | None:
    """The period start of a stored, submitted or rendered life date."""
    return None if value is None or is_missing(value) else parse_life_date(value)[0]


def death_precedes_birth(
    birth_date: object, death_date: object, death_precision: int | None = None
) -> bool:
    """True when the death period ends before the birth period starts.

    A death known to its year or month only fails when that whole year or month
    precedes the birth: a death in ``1890`` is consistent with a birth on
    ``1890-05-03``.
    """
    birth = stored_life_date(birth_date)
    death = stored_life_date(death_date)
    if birth is None or death is None:
        return False
    if death_precision is None:
        death_precision = parse_life_date(death_date)[1]
    return death < period_start(birth, death_precision)


def validate_life_dates(values: Mapping[str, object]) -> None:
    """Reject a death period that ends before the birth period starts."""
    if death_precedes_birth(
        values.get("birth_date"),
        values.get("death_date"),
        values.get(precision_field("death_date")),  # type: ignore[arg-type]
    ):
        raise ValueError(PERSON_DATES_MESSAGE)


__all__ = [
    "DatePrecision",
    "LIFE_DATE_FIELDS",
    "LIFE_DATE_FORMAT_MESSAGE",
    "LIFE_DATE_PATTERN",
    "MIN_STORED_PRECISION",
    "PERSON_DATES_MESSAGE",
    "death_precedes_birth",
    "format_life_date",
    "format_life_dates",
    "normalize_life_dates",
    "parse_life_date",
    "period_start",
    "precision_field",
    "stored_life_date",
    "validate_life_dates",
]
