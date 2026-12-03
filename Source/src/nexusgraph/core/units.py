"""Number parsing and unit/scale recognition for the Contradiction Radar.

The goal is to turn text such as ``"$4.6 million"``, ``"5,000 kW"``, ``"٦٨٫٥٪"`` or
``"620 tons per year"`` into a comparable quantity: a numeric value, a display unit,
a *dimension* (only quantities with the same dimension are compared) and a value in the
dimension's base unit (so 5 MW and 5,000 kW compare as equal).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .textnorm import normalize_arabic

# --------------------------------------------------------------------------- numbers
NUMBER_PATTERN = (
    r"(?<![\w.,\-/])"
    r"(?P<num>[-+]?(?:"
    r"\d{1,3}(?:,\d{3})+(?:\.\d+)?"  # 1,250,000.50
    r"|\d{1,3}(?:\.\d{3}){2,}(?:,\d+)?"  # 1.250.000 or 1.250.000,5
    r"|\d{1,3}(?:\.\d{3})+,\d+"  # 1.250,5
    r"|\d+(?:[.,]\d+)?"  # 68.5 / 68,5 / 50
    r"))"
    r"(?![.,]?\d)"
)
NUMBER_RE = re.compile(NUMBER_PATTERN)


def parse_number(text: str) -> Optional[float]:
    """Parse a number written with English or European separators."""
    s = text.strip().replace("+", "")
    if not s:
        return None
    neg = s.startswith("-")
    s = s.lstrip("-")
    try:
        if "," in s and "." in s:
            if s.rfind(",") > s.rfind("."):  # 1.250,5 (European)
                s = s.replace(".", "").replace(",", ".")
            else:  # 1,250.5
                s = s.replace(",", "")
        elif s.count(".") > 1:
            s = s.replace(".", "")
        elif s.count(",") > 1:
            s = s.replace(",", "")
        elif "," in s:
            head, tail = s.split(",")
            if len(tail) == 3 and head != "0":
                s = head + tail  # thousands separator
            else:
                s = head + "." + tail  # decimal comma
        value = float(s)
    except ValueError:
        return None
    return -value if neg else value


# --------------------------------------------------------------------------- units
@dataclass(frozen=True)
class UnitDef:
    display: str
    dim: str
    factor: float  # multiply to obtain the dimension's base unit


def _u(display: str, dim: str, factor: float = 1.0) -> UnitDef:
    return UnitDef(display, dim, factor)


# Symbols that must match with exact case (they are short and ambiguous otherwise).
CASE_SENSITIVE_UNITS: Dict[str, UnitDef] = {
    "W": _u("W", "power", 1.0),
    "kW": _u("kW", "power", 1e3),
    "MW": _u("MW", "power", 1e6),
    "GW": _u("GW", "power", 1e9),
    "TW": _u("TW", "power", 1e12),
    "kWe": _u("kW", "power", 1e3),
    "MWe": _u("MW", "power", 1e6),
    "Wp": _u("Wp", "power_peak", 1.0),
    "kWp": _u("kWp", "power_peak", 1e3),
    "MWp": _u("MWp", "power_peak", 1e6),
    "GWp": _u("GWp", "power_peak", 1e9),
    "kWth": _u("kWth", "power_th", 1e3),
    "MWth": _u("MWth", "power_th", 1e6),
    "Wh": _u("Wh", "energy", 1.0),
    "kWh": _u("kWh", "energy", 1e3),
    "MWh": _u("MWh", "energy", 1e6),
    "GWh": _u("GWh", "energy", 1e9),
    "TWh": _u("TWh", "energy", 1e12),
    "J": _u("J", "energy", 1 / 3600),
    "kJ": _u("kJ", "energy", 1e3 / 3600),
    "MJ": _u("MJ", "energy", 1e6 / 3600),
    "GJ": _u("GJ", "energy", 1e9 / 3600),
    "V": _u("V", "voltage", 1.0),
    "kV": _u("kV", "voltage", 1e3),
    "A": _u("A", "current", 1.0),
    "kA": _u("kA", "current", 1e3),
    "Hz": _u("Hz", "frequency", 1.0),
    "kHz": _u("kHz", "frequency", 1e3),
    "g": _u("g", "mass", 1e-3),
    "kg": _u("kg", "mass", 1.0),
    "t": _u("t", "mass", 1e3),
    "kt": _u("kt", "mass", 1e6),
    "Mt": _u("Mt", "mass", 1e9),
    "L": _u("L", "volume", 1e-3),
    "l": _u("L", "volume", 1e-3),
    "mL": _u("mL", "volume", 1e-6),
    "m3": _u("m³", "volume", 1.0),
    "m³": _u("m³", "volume", 1.0),
    "Nm3": _u("Nm³", "gas_volume", 1.0),
    "Nm³": _u("Nm³", "gas_volume", 1.0),
    "m2": _u("m²", "area", 1.0),
    "m²": _u("m²", "area", 1.0),
    "km2": _u("km²", "area", 1e6),
    "km²": _u("km²", "area", 1e6),
    "ha": _u("ha", "area", 1e4),
    "mm": _u("mm", "length", 1e-3),
    "cm": _u("cm", "length", 1e-2),
    "m": _u("m", "length", 1.0),
    "km": _u("km", "length", 1e3),
    "Pa": _u("Pa", "pressure", 1e-5),
    "kPa": _u("kPa", "pressure", 1e-2),
    "MPa": _u("MPa", "pressure", 10.0),
    "s": _u("s", "time", 1 / 3600),
    "h": _u("h", "time", 1.0),
    "pp": _u("pp", "percentage_points", 1.0),
    "°C": _u("°C", "temp_c", 1.0),
    "ºC": _u("°C", "temp_c", 1.0),
    "° C": _u("°C", "temp_c", 1.0),
    "°F": _u("°F", "temp_f", 1.0),
    "K": _u("K", "temp_k", 1.0),
}

# Longer words, matched case-insensitively (keys are lower case, Arabic normalised).
WORD_UNITS: Dict[str, UnitDef] = {
    "%": _u("%", "percent"),
    "percent": _u("%", "percent"),
    "per cent": _u("%", "percent"),
    "pct": _u("%", "percent"),
    "percentage points": _u("pp", "percentage_points"),
    "بالمئه": _u("%", "percent"),
    "بالمائه": _u("%", "percent"),
    "في المئه": _u("%", "percent"),
    "في المائه": _u("%", "percent"),
    "kwh/kg": _u("kWh/kg", "energy/mass", 1e3),
    "watt": _u("W", "power", 1.0),
    "watts": _u("W", "power", 1.0),
    "kilowatt": _u("kW", "power", 1e3),
    "kilowatts": _u("kW", "power", 1e3),
    "megawatt": _u("MW", "power", 1e6),
    "megawatts": _u("MW", "power", 1e6),
    "gigawatt": _u("GW", "power", 1e9),
    "gigawatts": _u("GW", "power", 1e9),
    "واط": _u("W", "power", 1.0),
    "كيلوواط": _u("kW", "power", 1e3),
    "كيلو واط": _u("kW", "power", 1e3),
    "ميغاواط": _u("MW", "power", 1e6),
    "ميجاواط": _u("MW", "power", 1e6),
    "ميغا واط": _u("MW", "power", 1e6),
    "ميجا واط": _u("MW", "power", 1e6),
    "جيجاواط": _u("GW", "power", 1e9),
    "غيغاواط": _u("GW", "power", 1e9),
    "كيلوواط ساعه": _u("kWh", "energy", 1e3),
    "ميغاواط ساعه": _u("MWh", "energy", 1e6),
    "ميجاواط ساعه": _u("MWh", "energy", 1e6),
    "ton": _u("t", "mass", 1e3),
    "tons": _u("t", "mass", 1e3),
    "tonne": _u("t", "mass", 1e3),
    "tonnes": _u("t", "mass", 1e3),
    "metric tons": _u("t", "mass", 1e3),
    "kilogram": _u("kg", "mass", 1.0),
    "kilograms": _u("kg", "mass", 1.0),
    "kgs": _u("kg", "mass", 1.0),
    "طن": _u("t", "mass", 1e3),
    "اطنان": _u("t", "mass", 1e3),
    "كغ": _u("kg", "mass", 1.0),
    "كجم": _u("kg", "mass", 1.0),
    "كيلوغرام": _u("kg", "mass", 1.0),
    "كيلوجرام": _u("kg", "mass", 1.0),
    "litre": _u("L", "volume", 1e-3),
    "litres": _u("L", "volume", 1e-3),
    "liter": _u("L", "volume", 1e-3),
    "liters": _u("L", "volume", 1e-3),
    "لتر": _u("L", "volume", 1e-3),
    "م3": _u("m³", "volume", 1.0),
    "متر مكعب": _u("m³", "volume", 1.0),
    "hectare": _u("ha", "area", 1e4),
    "hectares": _u("ha", "area", 1e4),
    "هكتار": _u("ha", "area", 1e4),
    "هكتارات": _u("ha", "area", 1e4),
    "م2": _u("m²", "area", 1.0),
    "متر مربع": _u("m²", "area", 1.0),
    "دونم": _u("dunum", "area", 1e3),
    "دونمات": _u("dunum", "area", 1e3),
    "dunum": _u("dunum", "area", 1e3),
    "dunums": _u("dunum", "area", 1e3),
    "km": _u("km", "length", 1e3),
    "كم": _u("km", "length", 1e3),
    "bar": _u("bar", "pressure", 1.0),
    "barg": _u("bar", "pressure", 1.0),
    "bara": _u("bar", "pressure", 1.0),
    "mbar": _u("mbar", "pressure", 1e-3),
    "psi": _u("psi", "pressure", 0.0689476),
    "بار": _u("bar", "pressure", 1.0),
    "degc": _u("°C", "temp_c", 1.0),
    "deg c": _u("°C", "temp_c", 1.0),
    "درجه مئويه": _u("°C", "temp_c", 1.0),
    "sec": _u("s", "time", 1 / 3600),
    "seconds": _u("s", "time", 1 / 3600),
    "min": _u("min", "time", 1 / 60),
    "minutes": _u("min", "time", 1 / 60),
    "hr": _u("h", "time", 1.0),
    "hrs": _u("h", "time", 1.0),
    "hour": _u("h", "time", 1.0),
    "hours": _u("h", "time", 1.0),
    "day": _u("days", "time", 24.0),
    "days": _u("days", "time", 24.0),
    "week": _u("weeks", "time", 168.0),
    "weeks": _u("weeks", "time", 168.0),
    "month": _u("months", "time", 730.0),
    "months": _u("months", "time", 730.0),
    "year": _u("years", "time", 8760.0),
    "years": _u("years", "time", 8760.0),
    "yr": _u("years", "time", 8760.0),
    "yrs": _u("years", "time", 8760.0),
    "ساعه": _u("h", "time", 1.0),
    "ساعات": _u("h", "time", 1.0),
    "يوم": _u("days", "time", 24.0),
    "ايام": _u("days", "time", 24.0),
    "اسبوع": _u("weeks", "time", 168.0),
    "اسابيع": _u("weeks", "time", 168.0),
    "شهر": _u("months", "time", 730.0),
    "اشهر": _u("months", "time", 730.0),
    "شهور": _u("months", "time", 730.0),
    "سنه": _u("years", "time", 8760.0),
    "سنوات": _u("years", "time", 8760.0),
    "عام": _u("years", "time", 8760.0),
    "اعوام": _u("years", "time", 8760.0),
    # countable things compare as plain numbers
    "units": _u("", "count"),
    "unit": _u("", "count"),
    "items": _u("", "count"),
    "pcs": _u("", "count"),
    "pieces": _u("", "count"),
    "people": _u("", "count"),
    "persons": _u("", "count"),
    "employees": _u("", "count"),
    "staff": _u("", "count"),
    "jobs": _u("", "count"),
    "households": _u("", "count"),
    "homes": _u("", "count"),
    "users": _u("", "count"),
    "customers": _u("", "count"),
    "students": _u("", "count"),
    "vehicles": _u("", "count"),
    "شخص": _u("", "count"),
    "اشخاص": _u("", "count"),
    "موظف": _u("", "count"),
    "موظفا": _u("", "count"),
    "وظيفه": _u("", "count"),
    "وظائف": _u("", "count"),
    "وحده": _u("", "count"),
    "وحدات": _u("", "count"),
    "طالب": _u("", "count"),
    "طالبا": _u("", "count"),
    "منزل": _u("", "count"),
}

# Units that may appear after "/" or "per" (denominators of rates).
DENOMINATORS: Dict[str, UnitDef] = {
    "h": _u("h", "time", 1.0),
    "hr": _u("h", "time", 1.0),
    "hour": _u("h", "time", 1.0),
    "d": _u("day", "time", 24.0),
    "day": _u("day", "time", 24.0),
    "week": _u("week", "time", 168.0),
    "month": _u("month", "time", 730.0),
    "mo": _u("month", "time", 730.0),
    "y": _u("yr", "time", 8760.0),
    "yr": _u("yr", "time", 8760.0),
    "year": _u("yr", "time", 8760.0),
    "a": _u("yr", "time", 8760.0),
    "annum": _u("yr", "time", 8760.0),
    "kg": _u("kg", "mass", 1.0),
    "t": _u("t", "mass", 1e3),
    "ton": _u("t", "mass", 1e3),
    "tonne": _u("t", "mass", 1e3),
    "kwh": _u("kWh", "energy", 1e3),
    "mwh": _u("MWh", "energy", 1e6),
    "m2": _u("m²", "area", 1.0),
    "m²": _u("m²", "area", 1.0),
    "m3": _u("m³", "volume", 1.0),
    "m³": _u("m³", "volume", 1.0),
    "nm3": _u("Nm³", "gas_volume", 1.0),
    "nm³": _u("Nm³", "gas_volume", 1.0),
    "l": _u("L", "volume", 1e-3),
    "litre": _u("L", "volume", 1e-3),
    "liter": _u("L", "volume", 1e-3),
    "kw": _u("kW", "power", 1e3),
    "mw": _u("MW", "power", 1e6),
    "kwp": _u("kWp", "power_peak", 1e3),
    "mwp": _u("MWp", "power_peak", 1e6),
    "capita": _u("capita", "count", 1.0),
    "unit": _u("unit", "count", 1.0),
    "سنه": _u("yr", "time", 8760.0),
    "عام": _u("yr", "time", 8760.0),
    "ساعه": _u("h", "time", 1.0),
    "يوم": _u("day", "time", 24.0),
    "شهر": _u("month", "time", 730.0),
    "كغ": _u("kg", "mass", 1.0),
    "كجم": _u("kg", "mass", 1.0),
    "طن": _u("t", "mass", 1e3),
    "م2": _u("m²", "area", 1.0),
    "م3": _u("m³", "volume", 1.0),
}

# Annualisation words after a unit ("620 t per year", "٦٢٠ طن سنويا").
PER_YEAR_WORDS = ("per year", "a year", "annually", "per annum", "each year", "سنويا", "سنويه", "في السنه", "في العام",
                  "بالسنه", "كل عام", "كل سنه")

# --------------------------------------------------------------------------- currency & scale
CURRENCY_PREFIXES: Dict[str, str] = {
    "US$": "USD",
    "$": "USD",
    "USD": "USD",
    "€": "EUR",
    "EUR": "EUR",
    "£": "GBP",
    "GBP": "GBP",
    "JOD": "JOD",
    "JD": "JOD",
    "SAR": "SAR",
    "AED": "AED",
    "EGP": "EGP",
    "QAR": "QAR",
    "KWD": "KWD",
    "CHF": "CHF",
    "¥": "JPY",
}
CURRENCY_SUFFIXES: Dict[str, str] = {
    "usd": "USD",
    "us dollars": "USD",
    "dollars": "USD",
    "dollar": "USD",
    "eur": "EUR",
    "euro": "EUR",
    "euros": "EUR",
    "gbp": "GBP",
    "jod": "JOD",
    "jd": "JOD",
    "sar": "SAR",
    "aed": "AED",
    "egp": "EGP",
    "qar": "QAR",
    "kwd": "KWD",
    "chf": "CHF",
    "دولار": "USD",
    "دولارا": "USD",
    "دولارات": "USD",
    "يورو": "EUR",
    "دينار": "JOD",
    "دينارا": "JOD",
    "دنانير": "JOD",
    "ريال": "SAR",
    "ريالا": "SAR",
    "درهم": "AED",
    "جنيه": "EGP",
}

SCALE_WORDS: Dict[str, float] = {
    "thousand": 1e3,
    "million": 1e6,
    "millions": 1e6,
    "mn": 1e6,
    "mln": 1e6,
    "billion": 1e9,
    "billions": 1e9,
    "bn": 1e9,
    "trillion": 1e12,
    "الف": 1e3,
    "الاف": 1e3,
    "مليون": 1e6,
    "ملايين": 1e6,
    "مليار": 1e9,
    "مليارات": 1e9,
}
# Single-letter scales only accepted when glued to the number ("50k") or after a currency ("$5m").
LETTER_SCALES: Dict[str, float] = {"k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6, "b": 1e9, "B": 1e9, "bn": 1e9}


@dataclass
class Quantity:
    value: float  # value as written, including scale words (e.g. 4.6 million -> 4_600_000)
    unit: str  # display unit ("MW", "%", "USD", "t/yr", "")
    dim: str  # comparison dimension ("power", "percent", "cur:USD", "", ...)
    base: float  # value converted to the dimension's base unit
    end: int  # index in the source string right after the quantity
    text: str  # quantity exactly as it appeared
    unit_in_text: bool = False  # True when ``text`` already shows the unit/currency


def _alternation(keys: List[str]) -> str:
    return "|".join(re.escape(k) for k in sorted(keys, key=len, reverse=True))


_CS_RE = re.compile(r"\s?(?P<u>" + _alternation(list(CASE_SENSITIVE_UNITS)) + r")(?![^\W\d_])")
_WORD_RE = re.compile(r"\s?(?P<u>" + _alternation(list(WORD_UNITS)) + r")(?![^\W\d_])", re.IGNORECASE)
_DEN_RE = re.compile(
    r"\s?(?:/|\bper\s+|\bper-|\ba\s+|\bfor\s+each\s+)\s?(?P<d>" + _alternation(list(DENOMINATORS)) + r")(?![^\W\d_])",
    re.IGNORECASE,
)
_PER_YEAR_RE = re.compile(r"\s?(?:" + _alternation(list(PER_YEAR_WORDS)) + r")(?![^\W\d_])", re.IGNORECASE)
_SCALE_RE = re.compile(r"\s?(?P<s>" + _alternation(list(SCALE_WORDS)) + r")(?![^\W\d_])", re.IGNORECASE)
_LETTER_SCALE_RE = re.compile(r"(?P<s>bn|[kKmMbB])(?![^\W\d_])")
_CUR_SUFFIX_RE = re.compile(r"\s?(?P<c>" + _alternation(list(CURRENCY_SUFFIXES)) + r")(?![^\W\d_])", re.IGNORECASE)
_CUR_PREFIX_RE = re.compile(r"(?:^|(?<=[\s(:=،]))(?P<c>" + _alternation(list(CURRENCY_PREFIXES)) + r")\s?$")


def currency_before(text_before: str) -> Optional[Tuple[str, int]]:
    """Return (currency code, length of prefix) if text ends with a currency symbol/code."""
    m = _CUR_PREFIX_RE.search(text_before) if text_before else None
    if not m:
        return None
    return CURRENCY_PREFIXES[m.group("c")], len(m.group(0))


def _norm_key(s: str) -> str:
    return normalize_arabic(s).lower()


def read_quantity(line: str, num_start: int, num_end: int, currency: Optional[str] = None,
                  prefix_text: str = "") -> Optional[Quantity]:
    """Read the quantity starting at a number match in ``line``.

    ``prefix_text`` is a currency symbol/code written before the number ("$", "USD ").
    """
    value = parse_number(line[num_start:num_end])
    if value is None:
        return None
    pos = num_end
    scale = 1.0

    # glued single-letter scale (50k, 5m after currency, 2bn)
    m = _LETTER_SCALE_RE.match(line, pos)
    if m and (m.group("s") in ("k", "K", "bn") or currency):
        scale = LETTER_SCALES[m.group("s")]
        pos = m.end()
    else:
        m = _SCALE_RE.match(line, pos)
        if m:
            scale = SCALE_WORDS[_norm_key(m.group("s"))]
            pos = m.end()
            if currency is None:
                # "5 million dollars", "٥ ملايين دولار"
                c = _CUR_SUFFIX_RE.match(line, pos)
                if c:
                    currency = CURRENCY_SUFFIXES[_norm_key(c.group("c"))]
                    pos = c.end()

    unit: Optional[UnitDef] = None
    if currency is None:
        c = _CUR_SUFFIX_RE.match(line, pos)
        if c:
            currency = CURRENCY_SUFFIXES[_norm_key(c.group("c"))]
            pos = c.end()
    if currency is None:
        mw = _WORD_RE.match(line, pos)
        mc = _CS_RE.match(line, pos)
        # prefer the longest match
        if mw and (not mc or mw.end() >= mc.end()):
            unit = WORD_UNITS.get(_norm_key(mw.group("u")))
            pos = mw.end()
        elif mc:
            unit = CASE_SENSITIVE_UNITS[mc.group("u")]
            pos = mc.end()

    value *= scale
    if currency is not None:
        display, dim, factor = currency, f"cur:{currency}", 1.0
    elif unit is not None:
        display, dim, factor = unit.display, unit.dim, unit.factor
    else:
        display, dim, factor = "", "", 1.0

    # rates: "/kWh", "per year", "سنويا"
    md = _DEN_RE.match(line, pos)
    if md and (unit is not None or currency is not None):
        den = DENOMINATORS[_norm_key(md.group("d"))]
        display = f"{display}/{den.display}" if display else f"/{den.display}"
        dim = f"{dim}/{den.dim}"
        factor = factor / den.factor
        pos = md.end()
    else:
        my = _PER_YEAR_RE.match(line, pos)
        if my and (unit is not None or currency is not None):
            display = f"{display}/yr"
            dim = f"{dim}/time"
            factor = factor / 8760.0
            pos = my.end()

    if dim == "count":
        dim, display = "", ""
    raw = line[num_start:pos].strip()
    shown = (prefix_text + raw) if prefix_text else raw
    unit_in_text = bool(prefix_text) or pos > num_end and bool(re.search(r"[^\d\s.,+\-]", line[num_end:pos]))
    return Quantity(value=value, unit=display, dim=dim, base=value * factor, end=pos, text=shown,
                    unit_in_text=unit_in_text)


_PAREN_UNIT_RE = re.compile(r"[(\[]\s*(?P<u>[^()\[\]]{1,14}?)\s*[)\]]")


_LABEL_SCALES = {"k": 1e3, "thousand": 1e3, "thousands": 1e3, "'000": 1e3, "000": 1e3, "000s": 1e3,
                 "m": 1e6, "mn": 1e6, "mln": 1e6, "million": 1e6, "millions": 1e6, "mio": 1e6,
                 "bn": 1e9, "b": 1e9, "billion": 1e9, "billions": 1e9,
                 "الف": 1e3, "الاف": 1e3, "مليون": 1e6, "ملايين": 1e6, "مليار": 1e9}


def _currency_with_scale(raw: str) -> Optional[Tuple[str, float]]:
    """'USD m', 'm USD', '$m', 'kUSD', "JOD '000", 'مليون دينار' -> (currency, scale)."""
    text = normalize_arabic(raw).strip()
    m = re.fullmatch(r"(?i)(k|m|mn|b|bn)(usd|eur|gbp|jod)", text.replace(" ", ""))
    if m:
        return CURRENCY_PREFIXES.get(m.group(2).upper(), m.group(2).upper()), _LABEL_SCALES[m.group(1).lower()]
    m = re.fullmatch(r"([$€£])\s*(k|m|mn|bn|b)", text, re.IGNORECASE)
    if m:
        return CURRENCY_PREFIXES[m.group(1)], _LABEL_SCALES[m.group(2).lower()]
    parts = [p for p in re.split(r"[\s,]+", text) if p]
    if len(parts) != 2:
        return None
    for cur_part, scale_part in ((parts[0], parts[1]), (parts[1], parts[0])):
        code = CURRENCY_PREFIXES.get(cur_part) or CURRENCY_SUFFIXES.get(cur_part.lower())
        scale = _LABEL_SCALES.get(scale_part.lower())
        if code and scale:
            return code, scale
    return None


def unit_from_label(label: str) -> Optional[Tuple[str, str, float, str]]:
    """Find a unit written in a label, e.g. ``"Solar capacity (MW)"`` -> (MW, power, 1e6, label without unit)."""
    for m in _PAREN_UNIT_RE.finditer(label):
        raw = m.group("u").strip()
        cleaned = re.sub(r"\s{2,}", " ", (label[: m.start()] + label[m.end():])).strip(" -:")
        scaled = _currency_with_scale(raw)
        if scaled:
            code, factor = scaled
            return raw, f"cur:{code}", factor, cleaned
        if raw in CURRENCY_PREFIXES:
            code = CURRENCY_PREFIXES[raw]
            return code, f"cur:{code}", 1.0, cleaned
        key = _norm_key(raw)
        if key in CURRENCY_SUFFIXES:
            code = CURRENCY_SUFFIXES[key]
            return code, f"cur:{code}", 1.0, cleaned
        norm_raw = normalize_arabic(raw)
        probe = read_quantity("1 " + norm_raw, 0, 1)
        if probe and probe.end == len("1 " + norm_raw) and (probe.unit or probe.dim):
            return probe.unit, probe.dim, probe.base, cleaned
    return None


def format_value(value: float) -> str:
    """Human-friendly number: thousands separators, up to 4 significant decimals."""
    if value != value:  # NaN
        return "—"
    if abs(value) >= 1e15:
        return f"{value:.3e}"
    if float(value).is_integer():
        return f"{int(value):,}"
    txt = f"{value:,.4f}".rstrip("0").rstrip(".")
    return txt
