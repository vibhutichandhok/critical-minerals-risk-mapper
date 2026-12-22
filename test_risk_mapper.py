import pandas as pd
import pytest

from risk_mapper import (hhi, load_supply, stage_concentration, score_materials,
                         country_exposure)


def test_hhi_single_supplier_is_maximum():
    assert hhi([100]) == 10000


def test_hhi_two_equal_suppliers():
    assert hhi([50, 50]) == 5000


def test_load_supply_rejects_shares_not_summing_to_100(tmp_path):
    f = tmp_path / "bad.csv"
    f.write_text("material,stage,country,share_pct,source,year\nM,mining,X,60,t,2025\n")
    with pytest.raises(ValueError):
        load_supply(f)


def test_remainder_rows_excluded_from_hhi():
    df = pd.DataFrame({"material": ["M"] * 3, "stage": ["mining"] * 3,
                       "country": ["X", "Y", "Other"], "share_pct": [60, 30, 10]})
    conc = stage_concentration(df)
    assert conc.loc[0, "hhi"] == 60 ** 2 + 30 ** 2
    assert conc.loc[0, "top_country"] == "X"


def test_chokepoint_is_most_concentrated_stage_and_ranking_orders_by_risk():
    df = pd.DataFrame({
        "material": ["A"] * 4 + ["B"] * 4,
        "stage": ["mining", "mining", "refining", "refining"] * 2,
        "country": ["X", "Y", "X", "Y"] * 2,
        "share_pct": [50, 50, 90, 10, 50, 50, 60, 40],
    })
    scores = score_materials(stage_concentration(df))
    assert scores.loc[0, "material"] == "A"
    assert scores.loc[0, "chokepoint_stage"] == "refining"


def test_country_exposure_counts_materials():
    scores = pd.DataFrame({"material": ["A", "B"], "top_country": ["X", "X"],
                           "top_share_pct": [90.0, 60.0]})
    assert country_exposure(scores).loc["X", "materials"] == 2
  

def test_meta_raises_score_for_import_dependent_hard_to_substitute_material():
    df = pd.DataFrame({
        "material": ["A"] * 2 + ["B"] * 2,
        "stage": ["mining"] * 4,
        "country": ["X", "Y"] * 2,
        "share_pct": [70, 30, 70, 30],
    })
    meta = pd.DataFrame({"material": ["A", "B"],
                         "import_reliance_pct": [100, 0],
                         "substitutability": [5, 1]})
    scores = score_materials(stage_concentration(df), meta)
    assert scores.loc[0, "material"] == "A"
    assert scores.loc[0, "risk_score"] > scores.loc[1, "risk_score"]
