# Fund Finance Borrowing-Base and NAV Facility Simulator

Models the borrowing base behind funds financing facilities:
subscription lines secured on uncalled LP commitments, NAV facilities
secured on portfolio value, and hybrid / GP financing combining both
legs, across Europe and the US. Built for portfolio lifecycle
management work: monitoring transactions, availability and cure
amounts as LP quality, concentration and NAV move.

**Data: simulated.** `data/facilities.csv` contains 24 fictional fund
facilities (10 subscription lines, 6 NAV facilities, 8 hybrid/GP) with
commitments, drawn amounts, uncalled commitments, NAV, LP mix, top-LP
concentration and a NAV diversification factor. No real fund, LP or
bank data is used.

## Method

- **Subscription leg:** uncalled commitments weighted by LP-quality
  advance rates (90% investment-grade institutional, 85%
  pension/insurance, 65% family office, 50% other LP), with a
  haircut for single-LP concentration above a 25% cap.
- **NAV leg:** 35% maximum loan-to-value on NAV, scaled by a
  diversification factor (0.70 to 1.00) for portfolio concentration.
- **Borrowing base:** subscription leg, NAV leg, or both for hybrids,
  capped at the facility commitment. Availability is base less drawn;
  utilisation is drawn over base.
- **Stress:** top LP defaults (its uncalled commitment becomes
  ineligible) combined with a 20% NAV fall. Any drawn amount above
  the stressed base is reported as a cure / mandatory prepayment.

## Findings (simulated portfolio)

- $11,926m of commitments support a $10,510m borrowing base against
  $7,681m drawn, leaving $2,908m of availability at 77.9% median
  utilisation of the base. Headline commitments overstate usable
  liquidity by about 12% once advance rates and concentration
  haircuts are applied.
- Under the combined stress the median borrowing base falls 20.0%,
  and 7 of 24 facilities (29%) need a cure totalling $512m.
- Subscription lines are the fragile leg: 4 of 10 breach under stress
  ($380m of the $512m cure), versus 2 of 6 NAV facilities ($127m)
  and 1 of 8 hybrids ($5m), because a single LP default removes
  eligible collateral outright while hybrids fall back on the NAV leg.

Full per-facility results are in
`outputs/borrowing_base_results.csv` and the summary in
`outputs/summary.md`.

## How to run

```bash
python3 borrowing_base.py
```

Python 3 standard library only. Reads `data/facilities.csv`, writes
`outputs/borrowing_base_results.csv` and `outputs/summary.md`, and
prints the summary.

## Limitations

- Simulated static snapshot: no capital-call timing, LP funding
  behaviour, borrowing-base certificates, eligibility exclusions
  (defaulting/excused LPs, side letters) or FX on multi-currency lines.
- Advance rates, the 25% concentration cap and 35% NAV LTV are
  illustrative market-style assumptions, not any bank's policy.
- NAV is taken as reported; no look-through leverage, valuation lag
  or asset-level haircuts by strategy.
