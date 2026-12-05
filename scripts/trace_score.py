"""Score docs/TRACEABILITY.md: how much of the public R-Shift evidence the rebuild reproduces.

coverage(plane) = (BUILT + 0.5 * (PARTIAL + SHELL)) / (claims that are not N/A)
real-product share = sum(weight * public_reach * coverage), with weights and reach from docs/00-feasibility.md.
Writes the result between the trace_score markers in TRACEABILITY.md and prints it.
"""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "docs" / "TRACEABILITY.md"
CREDIT = {"BUILT": 1.0, "PARTIAL": 0.5, "SHELL": 0.5, "MISSING": 0.0}
# plane -> (name, weight, public reach on axis B) from 00-feasibility.md
PLANES = {
    "S": ("Staff app and portal", 0.12, 0.78),
    "M": ("Manager / HQ web", 0.35, 0.32),
    "O": ("Engines", 0.25, 0.40),
    "I": ("Integrations", 0.15, 0.18),
    "F": ("Edge and infra", 0.05, 0.55),
    "W": ("Marketing site", 0.03, 0.95),
}


def main() -> int:
    text = DOC.read_text()
    counts: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    missing: dict[str, list[str]] = collections.defaultdict(list)
    for m in re.finditer(r"^\| ([SMOIFW])(\d\d) \|.*\| (BUILT|PARTIAL|SHELL|MISSING|N/A) \|[^|]*\|$", text, re.M):
        plane, num, status = m.groups()
        counts[plane][status] += 1
        if status in ("MISSING", "PARTIAL", "SHELL"):
            missing[status].append(plane + num)

    rows = ["| Plane | Built | Partial | Shell | Missing | N/A | Coverage of public evidence | Public reach | Share of real product |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    tot_claims = tot_credit = ceiling = product = 0.0
    for p, (name, w, reach) in PLANES.items():
        c = counts[p]
        n = sum(c[k] for k in CREDIT)
        credit = sum(CREDIT[k] * c[k] for k in CREDIT)
        cov = credit / n if n else 0.0
        tot_claims += n
        tot_credit += credit
        ceiling += w * reach
        product += w * reach * cov
        rows.append(f"| {name} | {c['BUILT']} | {c['PARTIAL']} | {c['SHELL']} | {c['MISSING']} | {c['N/A']} | "
                    f"{100 * cov:.0f} % | {100 * reach:.0f} % | {100 * w * reach * cov:.1f} of {100 * w * reach:.1f} |")
    rows.append(f"| **Total** | | | | | | **{100 * tot_credit / tot_claims:.0f} %** of claims | | "
                f"**{100 * product:.1f} % of {100 * ceiling:.1f} %** |")
    summary = [
        "",
        f"- Claims scored: {int(tot_claims)} (N/A excluded). Unweighted coverage: **{100 * tot_credit / tot_claims:.0f} %**.",
        f"- Weighted: the rebuild reproduces **{100 * product:.1f} %** of the real product, out of the **{100 * ceiling:.1f} %** "
        f"that public evidence makes replicable, i.e. **{100 * product / ceiling:.0f} %** of the public ceiling.",
        f"- MISSING: {', '.join(missing['MISSING']) or 'none'}.",
        f"- PARTIAL: {', '.join(missing['PARTIAL']) or 'none'}. SHELL: {', '.join(missing['SHELL']) or 'none'}.",
        "",
    ]
    block = "\n".join(["<!-- trace_score:start -->", "", *rows, *summary, "<!-- trace_score:end -->"])
    DOC.write_text(re.sub(r"<!-- trace_score:start -->.*<!-- trace_score:end -->", block, text, flags=re.S))
    print("\n".join(rows + summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
