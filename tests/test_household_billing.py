"""Household-level billing: every household pays for its own monthly use.

The finance model used to bill each household as the village's average
household. Under block and band tariffs that understates income when only some
households cook (a cooking household sits in the dear block, a non-cooking one
in the cheap block, and their average sits in between). These tests pin the
household-level method that replaced it.
"""
import numpy as np
import pytest

import final_cfg
from model import (MONTH_EDGES, _band_rate, band_rates, household_revenue,
                   household_served_monthly, simulate, tariff_revenue)
from run_scenarios import make_load_builder
from solar_resource import synthetic_years

RES = synthetic_years("rwanda")[2015]
SIZING = {"pv_kw": 120.0, "battery_kwh": 320.0, "connections": 300, "households": 300}


def _cfg(site="rwanda", billing="household"):
    cfg = final_cfg.country_cfg(site)
    cfg["tariff"] = {**cfg["tariff"], "billing": billing}
    return cfg


@pytest.mark.parametrize("site", ["rwanda", "kenya"])
def test_vectorised_band_rates_match_the_scalar_rule(site):
    t = final_cfg.country_cfg(site)["tariff"]
    k = np.concatenate([np.linspace(0, 160, 641), [20, 30, 50, 100, 1e5]])
    assert band_rates(k, t) == pytest.approx([_band_rate(x, t) for x in k])


def test_household_billing_is_the_default():
    assert final_cfg.country_cfg("rwanda")["tariff"]["billing"] == "household"
    assert final_cfg.country_cfg("kenya")["tariff"]["billing"] == "household"


def test_served_energy_is_shared_among_households_without_loss():
    b = make_load_builder(_cfg(), 300, 0.5, 0.0, 42)
    nc, ck = b.households_monthly(1)
    parts = {"appliances": b.noncooking_in_year(1), "cooking": b.cooking_in_year(1)}
    served = 0.9 * (parts["appliances"] + parts["cooking"])
    hh, _ = household_served_monthly(served, parts, {"appliances": nc, "cooking": ck})
    assert hh.sum(axis=0) == pytest.approx(np.add.reduceat(served, MONTH_EDGES[:-1]))
    # a household's appliance and cooking use keep their own proportions
    assert hh[0] == pytest.approx(0.9 * (nc[0] + ck[0]), rel=1e-9)


def test_identical_households_give_the_mean_household_bill():
    """When every household uses the same, the two methods must agree."""
    cfg = _cfg()
    served = np.full(8760, 300 * 30 * 12 / 8760)       # 30 kWh a month each
    hh = np.full((300, 12), 0.0)
    for m, (a, z) in enumerate(zip(MONTH_EDGES[:-1], MONTH_EDGES[1:])):
        hh[:, m] = served[a:z].sum() / 300
    assert household_revenue(hh, None, cfg, "flat") == pytest.approx(
        tariff_revenue(served, cfg, "flat", 300))


def test_mean_switch_reproduces_the_old_method():
    """billing="mean" gives exactly what a builder without household detail
    gives, which is the old mean-household rule (tariff_revenue)."""
    b = make_load_builder(_cfg(), 300, 0.5, 0.0, 42)
    plain = lambda y: b(y)                  # carries no household detail
    mean, _ = simulate(_cfg(billing="mean"), SIZING, b, RES)
    old, _ = simulate(_cfg(), SIZING, plain, RES)
    assert mean.revenue_households.tolist() == pytest.approx(
        old.revenue_households.tolist(), rel=1e-12)


def test_half_cooking_village_earns_more_billed_household_by_household():
    """Rwanda's blocks are convex, so billing each household on its own use
    earns at least as much as billing the average household (Jensen); with
    half the village cooking the gap is large."""
    b = make_load_builder(_cfg(), 300, 0.5, 0.0, 42)
    hh_df, hh_m = simulate(_cfg("rwanda", "household"), SIZING, b, RES)
    mn_df, mn_m = simulate(_cfg("rwanda", "mean"), SIZING, b, RES)
    assert hh_df.revenue_households.sum() > 1.3 * mn_df.revenue_households.sum()
    assert hh_m["npv"] > mn_m["npv"]
    assert hh_m["lcoe"] == pytest.approx(mn_m["lcoe"])      # costs do not depend on billing


def test_billing_method_hardly_matters_when_every_household_cooks():
    b = make_load_builder(_cfg(), 300, 1.0, 0.0, 42)
    hh_df, _ = simulate(_cfg("rwanda", "household"), SIZING, b, RES)
    mn_df, _ = simulate(_cfg("rwanda", "mean"), SIZING, b, RES)
    assert hh_df.revenue_households.sum() == pytest.approx(
        mn_df.revenue_households.sum(), rel=0.03)


def test_daytime_discount_lowers_household_bills():
    cfg = _cfg()
    cfg["tariff"] = {**cfg["tariff"], "daytime_discount_per_kwh": 0.05}
    b = make_load_builder(cfg, 300, 1.0, 0.3, 42)
    flat, _ = simulate(cfg, SIZING, b, RES, tariff_mode="flat")
    tou, _ = simulate(cfg, SIZING, b, RES, tariff_mode="tou")
    assert tou.revenue_households.sum() < flat.revenue_households.sum()


def test_daytime_discount_is_a_credit_so_income_is_linear_in_it():
    """ensemble.py extrapolates the break-even discount from two small
    discounts, so income must fall in proportion to the discount."""
    b = make_load_builder(_cfg(), 300, 1.0, 0.5, 42)
    rev = []
    for d in (0.0, 0.05, 0.10):
        cfg = _cfg()
        cfg["tariff"] = {**cfg["tariff"], "daytime_discount_per_kwh": d}
        df, _ = simulate(cfg, SIZING, b, RES, tariff_mode="tou")
        rev.append(df.revenue_households.sum())
    assert rev[0] - rev[1] == pytest.approx(rev[1] - rev[2], rel=1e-6)
