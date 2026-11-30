"""How this repository decides two values are the same. One implementation.

It lives here, beside the authoring rules, rather than inside one skill's plumbing,
because that is where it was and that is why it was rewritten wrong twice. A
comparison rule buried in a private module is a rule the next skill reinvents.

Import it from anywhere:

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]
                          / "rc-core/skills/rc-authoring-loop/scripts"))
    from compare import same_number, money_equal

Two functions, and the difference between them is the whole point.

`same_number` asks "is this the value we sent", and tolerates only the error a
float round trip introduces. `0.1 + 0.2` is `0.30000000000000004`, and a list
price read back as `799.8000000000001` against `799.8` is the same number wearing
a different last bit -- not a finding. Its tolerance is relative and tiny, so a
difference of one cent is still a difference.

`money_equal` asks "did this come out to the amount expected", and tolerates
rounding to the cent. Use it to compare a computed figure against a declared one.
Never use it to decide whether a field came back as written: half a cent of slack
there hides a real change.

Getting these two confused is how a test passes that should not. Pick by the
question, not by the type.
"""

from __future__ import annotations

import math

# A float round trip, nothing more. 799.8000000000001 vs 799.8 is 1.4e-16 apart.
REPRESENTATION_TOLERANCE = 1e-9
# Half a cent. Enough for a rounding difference, not enough to hide one.
MONEY_TOLERANCE = 0.005


def _as_float(value):
    """A float, or None when the value is not numeric. Booleans are not numbers
    here: True == 1 is true in Python and false in every question we ask."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def same_number(a, b, tolerance: float = REPRESENTATION_TOLERANCE) -> bool:
    """Is `b` the same number as `a`, allowing for float representation only?

    Returns False when either side is not a number, so a caller can fall through
    to its own comparison rather than treating "not numeric" as "not equal".
    """
    x, y = _as_float(a), _as_float(b)
    if x is None or y is None:
        return False
    return math.isclose(x, y, rel_tol=tolerance, abs_tol=tolerance)


def money_equal(a, b, tolerance: float = MONEY_TOLERANCE) -> bool:
    """Did these come out to the same amount, to within half a cent?

    For an expectation against a result. Not for deciding whether a field was
    stored as written -- `same_number` is that question.
    """
    x, y = _as_float(a), _as_float(b)
    if x is None or y is None:
        return False
    return abs(x - y) <= tolerance


def money(value) -> str:
    """One way of printing an amount, so two reports of the same number look the
    same. `None` prints as `none`, not as `0.00`, because they are not the same
    finding."""
    f = _as_float(value)
    return "none" if f is None else f"{f:,.2f}"
