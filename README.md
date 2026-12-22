# Critical Minerals Risk Mapper

A small Python tool that scores supply-chain concentration and chokepoint risk for critical minerals.

Given country shares of global supply for each material at each stage (mining, refining), it reports:

- how concentrated each stage is (HHI and top-supplier share),
- which stage is the **chokepoint** (the most concentrated one),
- a 0-100 risk score that can also use import reliance and substitutability,
- which countries dominate the chokepoints across a basket of materials.

I built it because, from my work on critical minerals processing at CEEW, the binding constraint is often refining, not mining. A mining-only view misses that.

## Quick start

```bash
pip install -r requirements.txt
python risk_mapper.py --data data/demo_synthetic.csv --meta data/demo_meta.csv --chart risk.png
python -m pytest
```

## Important: the demo data is synthetic

`data/demo_synthetic.csv` uses made-up numbers for "Material A/B/C" to show how the tool works. The tool prints a warning whenever the `source` column starts with `SYNTHETIC`. To get real results, replace it with data from the sources below.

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

- Mining shares: USGS Mineral Commodity Summaries
- Refining shares: IEA Global Critical Minerals Outlook
- Import reliance: [add your source, e.g. Ministry of Mines / DGCI&S trade data]

## Design choices and trade-offs

- **Two stages, not one.** Concentration is scored for mining and refining separately, and the more concentrated stage is the chokepoint. Trade-off: it ignores later stages such as magnet or wafer manufacturing.
- **HHI plus top-supplier share.** HHI captures overall concentration. Top share is easier to read. I report both.
- **"Other" is excluded from HHI.** The remainder is many small suppliers, so counting it as one supplier would overstate concentration. This makes HHI a lower bound.
- **Score = weighted blend** of concentration (50%), import reliance (25%) and substitutability (25%) by default. The weights are my judgement, not an established standard. They are set in `DEFAULT_WEIGHTS` and easy to change. Without a meta file, the score is concentration only.
- **Static snapshot.** It uses one year of data, with no prices, stocks, trade flows or export-control events.

## Limitations

- Results depend entirely on input data quality. Public sources differ in definitions, coverage and year.
- Country-level shares do not show company-level concentration within a country.
- A high score flags where to look, not a forecast of a supply disruption.

## Possible next steps

- Add company-level concentration at each stage.
- Track export-control and licence announcements as an event layer.
- Add a sensitivity check showing how rankings move as the weights change.
