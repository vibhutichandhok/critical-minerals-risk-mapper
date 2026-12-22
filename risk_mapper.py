"""Critical minerals supply-chain risk mapper.

Reads country shares of global supply for each material and stage (mining,
refining), then reports how concentrated each stage is, which stage is the
chokepoint, and a 0-100 risk score.

Usage:
    python risk_mapper.py --data data/demo_synthetic.csv --meta data/demo_meta.csv --chart risk.png
"""
import argparse
import sys

import pandas as pd

REQUIRED_COLUMNS = ["material", "stage", "country", "share_pct", "source", "year"]
# Rows with these country names are treated as a fragmented remainder, not one big supplier.
REMAINDER = {"other", "others", "rest of world", "row"}
DEFAULT_WEIGHTS = {"concentration": 0.5, "import_reliance": 0.25, "substitutability": 0.25}


def load_supply(path):
    """Load and validate the supply-share table."""
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df["share_pct"] = pd.to_numeric(df["share_pct"], errors="raise")
    if (df["share_pct"] < 0).any():
        raise ValueError("share_pct cannot be negative")
    sums = df.groupby(["material", "stage"])["share_pct"].sum()
    bad = sums[(sums < 99) | (sums > 101)]
    if not bad.empty:
        raise ValueError(f"Shares must sum to about 100 for each material and stage. Check:\n{bad}")
    return df


def hhi(shares_pct):
    """Herfindahl-Hirschman Index on a 0-10,000 scale. Input is shares in percent."""
    return float(sum(s ** 2 for s in shares_pct))


def stage_concentration(df):
    """HHI, top supplier and top share for every material and stage.

    Remainder rows ('Other') are excluded from HHI. This gives a lower bound,
    because the remainder is made of many small suppliers.
    """
    rows = []
    for (material, stage), g in df.groupby(["material", "stage"]):
        named = g[~g["country"].str.lower().isin(REMAINDER)]
        top = named.loc[named["share_pct"].idxmax()]
        rows.append({
            "material": material,
            "stage": stage,
            "hhi": hhi(named["share_pct"]),
            "top_country": top["country"],
            "top_share_pct": float(top["share_pct"]),
        })
    return pd.DataFrame(rows)


def score_materials(conc, meta=None, weights=None):
    """Combine the chokepoint stage's concentration with optional context into a 0-100 score.

    meta columns: material, import_reliance_pct (0-100), substitutability (1 = easy to
    substitute, 5 = no substitute). Without meta, the score is concentration only.
    """
    weights = dict(weights or DEFAULT_WEIGHTS)
    choke = conc.loc[conc.groupby("material")["hhi"].idxmax()].copy()
    choke = choke.rename(columns={"stage": "chokepoint_stage"})
    choke["conc_score"] = choke["hhi"] / 10000

    if meta is not None:
        choke = choke.merge(meta, on="material", how="left")
        choke["import_score"] = choke["import_reliance_pct"] / 100
        choke["subst_score"] = (choke["substitutability"] - 1) / 4
        parts = {"concentration": "conc_score", "import_reliance": "import_score",
                 "substitutability": "subst_score"}
    else:
        parts = {"concentration": "conc_score"}

    total_w = sum(weights[k] for k in parts)
    choke["risk_score"] = sum(weights[k] / total_w * choke[col] for k, col in parts.items()) * 100
    cols = ["material", "chokepoint_stage", "top_country", "top_share_pct", "hhi", "risk_score"]
    return choke[cols].sort_values("risk_score", ascending=False).reset_index(drop=True)


def country_exposure(scores):
    """How many materials each country dominates at the chokepoint stage."""
    return (scores.groupby("top_country").agg(materials=("material", "count"),
                                              avg_top_share_pct=("top_share_pct", "mean"))
            .sort_values(["materials", "avg_top_share_pct"], ascending=False))


def plot_scores(scores, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 0.6 * len(scores) + 1.5))
    s = scores.iloc[::-1]
    bars = ax.barh(s["material"], s["risk_score"], color="#1F3864")
    for bar, (_, r) in zip(bars, s.iterrows()):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f"{r['top_country']} {r['top_share_pct']:.0f}% ({r['chokepoint_stage']})",
                va="center", fontsize=8)
    ax.set_xlim(0, 125)
    ax.set_xlabel("Risk score (0-100)")
    ax.set_title("Supply-chain risk by material (label: top supplier at chokepoint stage)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True, help="CSV of country shares by material and stage")
    p.add_argument("--meta", help="Optional CSV of import reliance and substitutability")
    p.add_argument("--chart", help="Optional path for a PNG bar chart")
    a = p.parse_args(argv)

    supply = load_supply(a.data)
    if supply["source"].astype(str).str.upper().str.startswith("SYNTHETIC").any():
        print("WARNING: input contains SYNTHETIC demo data. Do not read these results as real.\n")
    meta = pd.read_csv(a.meta) if a.meta else None
    scores = score_materials(stage_concentration(supply), meta)

    pd.options.display.float_format = "{:.1f}".format
    print(scores.to_string(index=False))
    print("\nCountry exposure at chokepoint stages:")
    print(country_exposure(scores).to_string())
    if a.chart:
        plot_scores(scores, a.chart)
        print(f"\nChart saved to {a.chart}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
