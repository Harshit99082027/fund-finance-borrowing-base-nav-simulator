"""Fund finance borrowing-base simulator: subscription lines, NAV and hybrids.

For each simulated fund facility, computes the borrowing base from
uncalled LP commitments (advance rates by LP quality, concentration cap)
and/or NAV (LTV cap), then stresses LP default and NAV falls to size
availability, utilisation and any cure (mandatory prepayment) amount.
Stdlib only.
"""
import csv, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADVANCE = {"ig_institutional": 0.90, "pension_insurance": 0.85,
           "family_office": 0.65, "other_lp": 0.50}   # advance rate on uncalled commitments
CONC_CAP = 0.25          # single-LP concentration cap, share of borrowing base
NAV_LTV = 0.35           # max loan-to-value on NAV leg

def borrowing_base(r, nav_shock=0.0, drop_top_lp=False):
    """Return (borrowing base $m, subscription leg, NAV leg)."""
    uncalled = float(r["uncalled_commitments_usd_m"])
    top_lp = float(r["top_lp_share_pct"]) / 100
    if drop_top_lp:      # top LP defaults: its uncalled commitment is ineligible
        uncalled *= (1 - top_lp)
    eligible = sum(uncalled * float(r[f"lp_{k}_pct"]) / 100 * adv for k, adv in ADVANCE.items())
    # Concentration: eligible value attributable to top LP capped at CONC_CAP of base.
    # Approximate by haircutting the excess share of uncalled above the cap.
    excess = max(0.0, top_lp - CONC_CAP) if not drop_top_lp else 0.0
    sub_leg = eligible * (1 - excess)
    nav = float(r["nav_usd_m"]) * (1 - nav_shock)
    nav_leg = NAV_LTV * nav * float(r["nav_diversification_factor"])
    ftype = r["facility_type"]
    if ftype == "subscription_line": base = sub_leg
    elif ftype == "nav_facility":    base = nav_leg
    else:                            base = sub_leg + nav_leg   # hybrid / GP financing
    return min(base, float(r["facility_commitment_usd_m"])), sub_leg, nav_leg

def main():
    rows = list(csv.DictReader(open(ROOT / "data" / "facilities.csv")))
    out = []
    for r in rows:
        drawn, commit = float(r["drawn_usd_m"]), float(r["facility_commitment_usd_m"])
        base, sub, nav = borrowing_base(r)
        s_base, _, _ = borrowing_base(r, nav_shock=0.20, drop_top_lp=True)
        out.append({**r, "borrowing_base_usd_m": round(base, 1),
                    "subscription_leg_usd_m": round(sub, 1), "nav_leg_usd_m": round(nav, 1),
                    "availability_usd_m": round(max(base - drawn, 0), 1),
                    "utilisation_of_base_pct": round(100 * drawn / base, 1) if base else "",
                    "stress_borrowing_base_usd_m": round(s_base, 1),
                    "stress_base_haircut_pct": round(100 * (1 - s_base / base), 1) if base else "",
                    "stress_cure_amount_usd_m": round(max(drawn - s_base, 0), 1),
                    "stress_breach": "YES" if drawn > s_base else "NO"})
    (ROOT / "outputs").mkdir(exist_ok=True)
    with open(ROOT / "outputs" / "borrowing_base_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

    breaches = [o for o in out if o["stress_breach"] == "YES"]
    by_type = defaultdict(list)
    for o in out: by_type[o["facility_type"]].append(o)
    lines = ["# Output summary (simulated data)", "",
             f"- Facilities modelled: {len(out)} (subscription lines, NAV facilities, hybrids/GP financing; Europe and US).",
             f"- Total commitments ${sum(float(o['facility_commitment_usd_m']) for o in out):,.0f}m; "
             f"drawn ${sum(float(o['drawn_usd_m']) for o in out):,.0f}m; "
             f"borrowing base ${sum(o['borrowing_base_usd_m'] for o in out):,.0f}m; "
             f"availability ${sum(o['availability_usd_m'] for o in out):,.0f}m.",
             f"- Median utilisation of borrowing base: {statistics.median(o['utilisation_of_base_pct'] for o in out):.1f}%.",
             f"- Combined stress (top LP default + NAV -20%): median base haircut "
             f"{statistics.median(o['stress_base_haircut_pct'] for o in out):.1f}%; {len(breaches)} of {len(out)} facilities "
             f"({100*len(breaches)/len(out):.0f}%) would need a cure/prepayment totalling "
             f"${sum(o['stress_cure_amount_usd_m'] for o in out):,.0f}m.",
             "", "## By facility type", "",
             "| Facility type | Count | Commitments $m | Borrowing base $m | Median utilisation | Stress breaches | Cure $m |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for t, os_ in sorted(by_type.items()):
        lines.append(f"| {t} | {len(os_)} | {sum(float(o['facility_commitment_usd_m']) for o in os_):,.0f} | "
                     f"{sum(o['borrowing_base_usd_m'] for o in os_):,.0f} | "
                     f"{statistics.median(o['utilisation_of_base_pct'] for o in os_):.1f}% | "
                     f"{sum(o['stress_breach']=='YES' for o in os_)} | {sum(o['stress_cure_amount_usd_m'] for o in os_):,.0f} |")
    lines += ["", "## Largest stress cure amounts", "",
              "| Fund | Type | Region | Drawn $m | Stress base $m | Cure $m |",
              "|---|---|---|---:|---:|---:|"]
    for o in sorted(out, key=lambda o: -o["stress_cure_amount_usd_m"])[:8]:
        lines.append(f"| {o['fund']} | {o['facility_type']} | {o['region']} | {float(o['drawn_usd_m']):,.0f} | "
                     f"{o['stress_borrowing_base_usd_m']:,.0f} | {o['stress_cure_amount_usd_m']:,.0f} |")
    (ROOT / "outputs" / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
