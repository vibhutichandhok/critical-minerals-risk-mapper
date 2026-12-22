# Critical Minerals Risk Mapper

A small Python tool that scores supply-chain concentration and chokepoint risk for critical minerals.

![Risk chart](risk_real.png)

Given country shares of global supply for each material at each stage (mining, refining), it reports:

- how concentrated each stage is (HHI and top-supplier share),
- which stage is the **chokepoint** (the most concentrated one),
- a 0-100 risk score that can also use import reliance and substitutability,
- which countries dominate the chokepoints across a basket of materials.

I built it because, from my work on critical minerals processing at CEEW, the binding constraint is often refining, not mining. A mining-only view misses that.

## Results (2025 data)

| Material | Chokepoint stage | Top supplier | Share | Risk score |
|---|---|---|---|---|
| Gallium | refining | China | 99% | 98 |
| Rare earths | refining | China | 85% | 72 |
| Tungsten | mining | China | 79% | 62 |
| Lithium | refining | China | 70% | 49 |

For rare earths, China holds about 69% of mining but 85% of separation. For lithium, it holds about 21% of mining but 70% of refining. Concentration sits further downstream than a mining-only view suggests.

## Quick start

```bash
pip install -r requirements.txt
python risk_mapper.py --data data/real_data.csv --chart risk.png
python -m pytest
```

`data/demo_synthetic.csv` and `data/demo_meta.csv` are made-up demo files (the tool prints a warning when it sees them). Use `data/real_data.csv` for real results.

## Input format

`--data` CSV, one row per material, stage and country:

| column | meaning |
|---|---|
| material | e.g. gallium |
| stage | mining or refining |
| country | country name, or `Other` for the remainder |
| share_pct | share of global supply, in percent. Must sum to about 100 per material and stage |
| source | where the number came from |
| year | data year |

`--meta` CSV (optional): `material, import_reliance_pct (0-100), substitutability (1 = easy to replace, 5 = no substitute)`.

## Data sources

- Mining shares: USGS Mineral Commodity Summaries 2026 (2025 estimates).
- Refining shares: IEA Global Critical Minerals Outlook 2026 (top refiner's share only).
- Gallium: USGS primary low-purity production, treated as the refining stage because gallium is recovered during alumina processing.

## Data gaps

- **Germanium is excluded.** USGS publishes no country-level production table for germanium because most producers do not report output.
- **Refining rows list only the top refiner plus "Other"**, because I could not verify a full country split.
- **Tungsten has no refining row**, so its chokepoint shows as mining. Adding processing data (APT) would likely raise its score.
- Lithium "Other" is derived as the world total minus the listed countries.

## Design choices and trade-offs

- **Two stages, not one.** Concentration is scored for mining and refining separately, and the more concentrated stage is the chokepoint. Trade-off: it ignores later stages such as magnet or wafer manufacturing.
- **HHI plus top-supplier share.** HHI captures overall concentration. Top share is easier to read. I report both.
- **"Other" is excluded from HHI.** The remainder is many small suppliers, so counting it as one supplier would overstate concentration. This makes HHI a lower bound, which matters most for the refining rows.
- **Score = weighted blend** of concentration (50%), import reliance (25%) and substitutability (25%) by default. The weights are my judgement, not an established standard. They are set in `DEFAULT_WEIGHTS`. Without a meta file, the score is concentration only, as in the results above.
- **Static snapshot.** It uses one year of data, with no prices, stocks, trade flows or export-control events.

## Limitations

- Results depend entirely on input data quality. Public sources differ in definitions, coverage and year.
- Country-level shares do not show company-level concentration within a country.
- With these four materials China leads every ranking, so the country-exposure table is not very informative yet. Adding materials with different leaders (for example cobalt or nickel) would fix that.
- A high score flags where to look, not a forecast of a supply disruption.

## Possible next steps

- Add cobalt, nickel and graphite.
- Add company-level concentration at each stage.
- Track export-control and licence announcements as an event layer.
- Add a sensitivity check showing how rankings move as the weights change.
