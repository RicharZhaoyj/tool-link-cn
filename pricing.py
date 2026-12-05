"""Evidence gate for published price comparisons."""

import re
from urllib.parse import urlsplit

_USD = re.compile(r"\$\d+(?:\.\d{1,2})?\Z", re.ASCII)


def verified_discount(tool):
    """Return a discount only when the exact USD pair was verified together.

    The comparison is an editorial record of a single plan, billing basis and
    eligibility, including a public source for both prices. A raw originalPrice
    or a known subscription period is never evidence by itself.
    """
    comparison = tool.get("priceComparison")
    if not isinstance(comparison, dict):
        return None
    if any(not isinstance(comparison.get(key), str) or not comparison[key].strip()
           for key in ("plan", "billingBasis", "eligibility", "sourceUrl")):
        return None
    try:
        source = urlsplit(comparison["sourceUrl"])
        if source.scheme != "https" or not source.hostname:
            return None
    except ValueError:
        return None
    current, reference = tool.get("price"), tool.get("originalPrice")
    if (current != comparison.get("currentPrice")
            or reference != comparison.get("referencePrice")
            or not all(isinstance(value, str) and _USD.fullmatch(value)
                       for value in (current, reference))):
        return None
    p, o = (int(value[1:].partition(".")[0]) * 100
            + int(value[1:].partition(".")[2].ljust(2, "0"))
            for value in (current, reference))
    if not 0 < p < o:
        return None
    percent = ((o - p) * 200 + o) // (2 * o)
    return percent if 0 < percent < 100 else None
