# Revision plan: status, findings, and manuscript changes

## Household billing (7 Dec 2026)

The finance model billed every household as the village's average household
(`model.tariff_revenue`). Under Rwanda's telescopic blocks and Kenya's
whole-month bands that understates income, most when only some households
cook: with half the village cooking, the average household uses about 22 kWh
a month and pays almost only the lifeline price, while every cooking household
buys about half its energy at the higher price. `household_bands.py` had
measured the error but the finance model did not use it.

| Change | Code and test |
|---|---|
| Each household is billed on its own monthly use. The load builder carries each household's monthly appliance and cooking use (appliance sets drawn from the ownership shares and scaled to the RAMP total; each cooking household's own meals). Each hour's served energy is shared between appliance and cooking load in proportion to demand, then among households in proportion to their use | `model.household_revenue`, `model.household_served_monthly`, `run_scenarios.make_load_builder`; `tests/test_household_billing.py` |
| The daytime discount is a credit per daytime kWh against each household's bill, never below zero, so income stays linear in the discount (`ensemble.py` relies on this) | `test_daytime_discount_is_a_credit_so_income_is_linear_in_it`, `test_break_even_discount_uses_up_the_gain` |
| `tariff['billing'] = "mean"` keeps the old method for comparison; flat tariffs are unaffected | `test_mean_switch_reproduces_the_old_method` |

Costs, LCOE, system sizes, reliability and the weather and daytime-discount
results do not change. What changes is income and therefore NPV, the subsidy
and the price paid:

| | Rwanda, before → now | Kenya, before → now |
|---|---|---|
| Subsidy per household per year, 0 / 50 / 100% cooking | $184 / $253 / $302 → $183 / $242 / $302 | $212 / $271 / $321 → $211 / $264 / $322 |
| Extra subsidy per cooking household, 50% / 100% cooking | $139 / $119 → $119 / $119 | $117 / $108 → $107 / $111 |
| Average price paid, 0 / 50 / 100% cooking (US$/kWh) | 0.061 / 0.073 / 0.129 → 0.072 / 0.121 / 0.130 | 0.094 / 0.100 / 0.128 → 0.106 / 0.121 / 0.126 |
| Error from billing the average household instead, year 1, 0 / 50 / 100% | −12% / −41% / −0.4% of income | −10% / −22% / +1.6% |

The extra subsidy per cooking household is now nearly the same at 50% and
100% adoption, as it should be when each cooking household adds the same load.

## Review revision (11 Nov 2026): current base case and results

A peer review of the first submission found the paper clear and transparent
but judged that the headline results rested on a few assumptions that would
not survive scrutiny. The model, the analyses and the paper were revised. This
section is the current state; everything below it records earlier stages and
its numbers are superseded.

### What changed, by review point

| Review point | Change | Code and test |
|---|---|---|
| 1. The "regulated tariff" premise is weak: private Kenyan mini-grids charge site-specific tariffs | The national tariff is a policy scenario (what Kenya Power's public mini-grids charge). Added: Kenya's all-in national tariff (US$0.20/kWh), KES 40/kWh (Oloika), US$0.56/kWh (AMDA model of private Kenyan mini-grids) and the break-even tariff | `viability.tariff_scenarios`, `SITE_TARIFFS`; step `tariff_scenarios`; `test_a_higher_site_tariff_shrinks_the_subsidy_and_raises_the_bill` |
| 2. Tariff not chosen jointly with size; no price response | No claim of a joint choice. Adoption is a scenario input. Each tariff is reported with the household bill it implies. The old NPV-under-a-discount figure is replaced by the largest discount the battery saving can pay for | `ensemble.py` (`break_even_discount_phi*`); `test_break_even_discount_uses_up_the_gain` |
| 3. LCOE is the wrong measure of the burden | New measure: extra operating subsidy per cooking household, reported with the subsidy at 0, 50 and 100% cooking; carbon cost computed on that increment | `operating_subsidy.by_adoption`, `carbon`; `test_incremental_subsidy_per_cooking_household`, `test_carbon_uses_the_increment_and_two_wood_estimates` |
| 4. Base case built to be expensive | Two-stage build is the base case; operating cost split into a customer part and a plant part; single stage, anchor load and backup generator tested; median-weather-year sizing reported | `expansion.size_design`, `model.plant_value`, `sensitivity.structural`; `test_base_case_is_a_two_stage_build`, `test_operating_cost_grows_with_the_plant_and_not_with_time`, `test_backup_generator_serves_what_solar_and_battery_cannot`, `test_anchor_customer_is_billed_at_its_own_rate` |
| 5. 5% a year growth applied to cooking | Cooking energy per household does not grow; appliance demand grows 2% a year (0 and 5% tested) | `run_scenarios.make_load_builder`; `test_cooking_energy_does_not_grow` |
| 6. Circular validation | Table 2 labels each row as calibration target, input or independent check; model compared with the Ringiti plant and with Kenyan billing records | `manuscript_tables.table2`, `ringiti.py`; `test_table2_separates_calibration_from_checks` |
| 7. Uncertainty misstated | One-at-a-time sensitivity with re-sizing for eight inputs and a combined case; seed intervals described as sampling noise only | `sensitivity.one_at_a_time`; step `sensitivity`; `test_sensitivity_cases_move_the_right_inputs` |
| Numbers not reconciled | Subsidy is level in real terms (it rose 5% a year while the text called it constant); target return equals the discount rate; no real cost escalation; the 20-minute minimum meal explains 1.00 kWh a day; figure and text use the same 24 seeds; firewood on two bases | `model.required_operating_subsidy`; `test_subsidy_is_level_and_closes_the_loss`, `test_break_even_tariff_is_cost_over_collection`, `test_simulated_meal_energy_exceeds_the_drawn_mean` |

`sensitivity.bridge` re-runs the base case of the first submission and applies
the changes one at a time (`results/bridge.csv`, `tables/tableR1.csv`). Step 0
reproduces the first submission (`test_previous_base_case_is_recoverable`).

### Current results (reference seed unless stated)

| Result | Rwanda | Kenya |
|---|---|---|
| LCOE, 0 → 100% cooking | $2.21 → $0.81 (−63%) | $1.39 → $0.74 (−47%) |
| Least-cost system, 100% cooking (stage 1 → stage 2) | 135 → 150 kW, 340 → 380 kWh | 145 → 160 kW, 400 → 460 kWh |
| Solar output spilled, 0% / 100% cooking | 28% / 21% | 29% / 23% |
| Operator's NPV at the national tariff, 0 → 100% cooking | −$0.41M → −$0.68M (+65%) | −$0.47M → −$0.72M (+53%) |
| Operating subsidy per connection per year, 0 / 50 / 100% cooking | $183 / $242 / $302 | $211 / $264 / $322 |
| Extra subsidy per cooking household per year (24-seed mean) | $119 ($120) | $111 ($113) |
| Cost of supplying cooking energy / price paid for it | $0.47 / $0.14 per kWh | $0.43 / $0.14 per kWh |
| Extra subsidy per tonne of CO2 avoided | $190 to $1,520 (useful energy); $43 to $342 (CDM default) | $177 to $1,415; $40 to $318 |
| Break-even tariff, 12% (multiple of price paid) | $0.90 (6.9×) | $0.82 (6.5×) |
| Subsidy / extra per cooking household at KES 40/kWh | $231 / $67 | $236 / $55 |
| Subsidy / extra per cooking household at US$0.56/kWh | $133 / −$13 | $120 / −$24 |
| Subsidy with a 50% / 95% capital grant | $179 / $68 | $189 / $69 |
| Price rise for a cooking household, year 1 / year 20 | 2.1× / 2.2× | 1.4× / 1.4× |
| Batteries saved, half of supper cooking moved (24 seeds) | 15% (13 to 16) | 23% (22 to 23) |
| Break-even daytime discount, by share moved | 3.6 to 8.7 ¢/kWh | 3.7 to 11.4 ¢/kWh |
| Cooking peak, 10 to 20% moved / 50% moved | −9 to −7% / +32% | same |
| Extra subsidy per cooking household: single inputs / cost inputs together | $70 to $212 / $37 to $274 | $65 to $224 / $34 to $256 |
| Extra subsidy per cooking household across alternative designs | $92 to $131 | $88 to $123 |
| Median-weather-year sizing: LCOE / years breaching 5% | −2% / 7 of 20 | −2% / 4 of 20 |
| Model solar per customer vs installed Ringiti, no cooking | | 179 W vs 143 W |

### Still open (author)

* Affiliation, corresponding address, funding statement, competing-interest
  statement and the declaration on the use of AI tools in the manuscript.
* Zenodo DOI for the data-availability statement.
* No measured price response of electric cooking on mini-grids was found, so
  adoption stays a scenario input. Diesel prices on the islands are not
  documented, so the generator is a sensitivity case.

## Results at the first submission (13 Oct 2026, second update)

Changes since the first full run below:

* **Kenya ownership source is the core question** (`m_m_3_group`,
  `KENYA_OWNERSHIP_SOURCE = "core"`); M3 is the robustness run.
* **Cost-reflective multiples use the average price households pay**
  (`model.average_billed_rate`, weighted by present value).
* **Kenyan tariff corrected to the rates in force**: EPRA Schedule of Tariffs
  2023 (Kenya Gazette Notice No. 3899, 24 Mar 2023), rates from 1 July 2025:
  12.14 / 16.50 / 18.57 KES/kWh. The model had the 1 July 2024 rates with the
  middle band mistyped (16.45 for 16.54).
* **Sizing search re-centres** until the best design is the best in its own
  window. The coarse stage had picked 260 kW for the Kenya check and stopped
  on the fine-window edge, 1.3% above the full-grid optimum. Both checks are
  now exact.
* **Design weather year** (`design_year` in `params.yaml`): each site is sized
  and costed on its hardest year (Rwanda 2011, Kenya 2022), so the 5% limit
  holds under all 20 weather years. The median-year design is kept as the
  comparison: 2.8% / 3.0% cheaper, but it breaks the limit in 9 / 5 of 20
  years (worst 6.5% / 6.4%).
* **New checks**: installed Ringiti plant (20 kW, 140 customers;
  `ringiti.py`), island census areas (`site_ownership_check.py`), Kenyan
  survey age (`kenya_ownership_check.py`, `core_2022`), and the daytime share
  of cooking by φ against the Oloika trial's 57% (`cooking_shift.py`).

| Claim | Rwanda | Kenya |
|---|---|---|
| LCOE 0 → 100% eCooking | $2.68 → $1.08 (−60%) | $1.72 → $0.99 (−42%) |
| Avoided storage, φ = 0.5 (24 seeds) | 20% (19–21) | 25% (25–26) |
| ToU LCOE reduction (24 seeds) | 4.3% (4.2–4.5) | 7.1% (7.0–7.2) |
| Operator break-even daytime discount, φ = 0.5 | 11.5 ¢/kWh | gains at all 12.5 ¢ tested |
| Curtailment, 100% eCooking | 51% | 52% |
| Average billed price, 12% | $0.157/kWh | $0.128/kWh |
| Cost-reflective multiple, 12% / 20% | 9.0× / 13.8× | 10.2× / 14.9× |
| Staged expansion multiple | 7.0× | 7.7× |
| Operating subsidy, no grant / 95% grant | $501 / $65 | $539 / $72 |
| Weather years breaching 5% (design / median-year sizing) | 0 / 9 | 0 / 5 |
| Sizing search vs full grid | identical | identical |
| LCOE fall, ownership scaled to island census area | 57% | 39% |
| LCOE fall, Kenyan M3 flags / five more years of growth | | 82% / 36% |
| Daytime share of cooking energy, φ = 0 / 0.3 / 0.5 | 36 / 47 / 54% | same |
| Model solar per customer vs installed Ringiti (no / full cooking) | | 2.5× / 9.0× |

## First full run (NASA POWER 2005–2024, 2 Oct 2026)

`python src/pipeline.py all`, headline Kenya ownership source = M3 (as
published). All tables: `results/tables/tables.md`. Against the current
draft, `manuscript_check.py` reports **64 mismatches**
(`results/manuscript_mismatches_current_draft.txt`) — that list is the edit
list for the manuscript.

| Claim | Draft | Now | Note |
|---|---|---|---|
| Resource: median GHI, spread | 1,744 / 2,076; 7.4% / 8.0% | **same** | reproduced exactly |
| LCOE 0 → 100% eCooking, Rwanda | $2.99 → $1.25 (−58%) | **$2.64 → $1.05 (−60%)** | 24-seed CI 59.9–60.0% |
| LCOE 0 → 100% eCooking, Kenya | $2.90 → $1.16 (−60%) | **$6.08 → $1.04 (−83%)** | 🔶 driven by M3 ownership: 2 kWh/month without cooking |
| Storage at 100%, Rwanda / Kenya | 640 / 600 kWh | **780 / 660 kWh** | worst-year constraint now enforced |
| Avoided storage, φ = 0.5 (24 seeds) | 28% / 27% | **21% (20–22) / 33% (32–34)** | single seed 42 gives 18% / 27% — quote the ensemble |
| ToU LCOE reduction (24 seeds) | 8–9% | **5.0% (4.8–5.2) / 6.8% (6.6–6.9)** | |
| Cooking peak with shifting, φ = 0.5 | — | **+32% (29–35)** | new: §2.1 transformer point |
| Cost-reflective multiple at 12% | 10.9× / 11.6× | **9.4× / 10.6×** | per-customer OPEX |
| … at 20% | 15.2× / 16.2× | **13.7× / 15.3×** | |
| Band penalty, Rwanda | 2.8× (15 → 60 kWh) | **2.1× yr 1 → 3.3× yr 20** | household p10–p90 yr 1: 1.9–2.3× |
| Band penalty, Kenya | 1.3× | **1.3× throughout** | |
| Operating subsidy, no grant | — | **$485 / $430 per connection·yr** | $145k / $129k per village·yr; with 95% grant $64 / $73 |
| $ per tCO₂ vs collected wood | — | **$780–6,200 / t** (fNRB 0.8–0.1) | vs ~$3–15 credits (indicative) |
| Staged expansion multiple | — | **7.2× / 8.3×** (vs 9.4× / 10.6×) | every year ≤ 5% unmet |
| Search vs full grid | — | **identical optimum** both cases | worst year 4.9%, lifetime 0.8% |
| Interannual (median-year design) | single year | LCOE p5–p95 within ±0.2%; **9 / 5 of 20 weather years breach 5%** (max 6.5%) | P10 sizing: same LCOE |
| Curtailment, 100% eCooking | not reported | **48% / 51%** of PV output | the case for a daytime discount |
| ToU break-even discount | "90 kWh per ¢" | **operator still gains at 12.5 ¢** (≈ free daytime power) | avoided storage is a step in d |
| ESMAP waterfall shares | — | discount rate 25%, growth reserve 31% / 23%, demand/connection 44% / 52% | load factor 30% (> ESMAP 22%) |

Reading the run:

* The core story holds and is now defensible: large utilisation gain,
  modest ToU gain, an order-of-magnitude viability gap that a capital grant
  cannot close, a regime-specific household penalty that grows over time.
* **Kenya's numbers hinge on the open ownership decision.** With M3 flags a
  Kenyan grid household uses ~2 kWh/month before cooking, so the zero-cooking
  LCOE is $6.08 and the reduction 83%. Run with `KENYA_OWNERSHIP_SOURCE =
  "core"` before finalising any cross-country comparison.
* Single-seed results can mislead (Rwanda φ = 0.3 and 0.5 tie at seed 42 on
  the 20 kWh grid); quote ensemble means with CIs in text.


Every item from the four-phase revision plan, what the code now does, what it
found, and the text the manuscript needs. Numbers marked **[run]** must come
from `python src/pipeline.py all` on real NASA POWER data — the development
environment could not reach power.larc.nasa.gov, so only synthetic smoke runs
were possible there. Never quote `results/synthetic/`.

Legend: ✅ done in code · ✍️ manuscript text to change · 🔶 your decision /
external input needed

---

## Phase 1 — Integrity

**Exit test** — `pytest` passes; the sweep reruns clean; identical scenarios
return identical LCOE to four decimals: ✅
`tests/test_reproducibility.py` (`test_sweep_reruns_clean` writes the sweep twice and
compares bytes; `test_identical_scenarios_identical_lcoe_to_four_decimals`).

| Item | Status |
|---|---|
| Thread a seed through RAMP; bit-identical test; re-run everything | ✅ seeded via stdlib `random` with state save/restore; memoised; `pipeline.py all` reruns everything |
| Map Rwandan MTF appliance codes; build a Rwandan vector | ✅ option (a), SECTION_EF1, rural + C002 grid-connected, HH_WT; reproduced exactly from microdata |
| One OPEX basis; grant on CAPEX only | ✅ per-customer; OPEX and **LCOE** both on gross CAPEX |
| Table 5 and abstract blended rates from simulated consumption, by year | ✅ `bands.py`; Table 5 restructured |
| Cut diesel, or run it | ✅ cut from dispatch, CAPEX, OPEX, config |
| Regression test: every manuscript number matches results | ✅ `manuscript_check.py` + `claims.yaml` + `tests/test_manuscript_numbers.py` |

### Findings beyond the plan (all fixed in code)

1. **The cooking model in v4 was not the one §3.8 describes.** v4 drew meal
   start hours *uniformly* within dayparts — the "flat load plateau" §3.8 says
   was replaced. Measured: DF 15.0, 67 W/household. Now normal about mealtime
   centres, calibrated by bisection to the MECS Kenya DF: **DF 9.76, peak
   20:00, 102 W/household, 1.00 kWh/day, worst-hour DF 7.41** (paper: 9.60 /
   20:00 / 104 W / 7.10). Table 2 regenerates from `cooking_validation_summary.csv`.
2. **The reliability constraint was not enforced as §3.5 states.** v4 screened
   year 20 against a *fresh* battery, then accepted on *lifetime-average*
   unmet. With an aged battery, final-year unmet ran at 7–12%. Now the worst
   project year must be ≤ 5% in the full simulation. Storage grows (synthetic
   example: Rwanda 640 → 740 kWh). **This is also the answer to "1–2% achieved
   against 5% suggests the search stops early"**: lifetime unmet is ~0.4% when
   the worst year binds at ~4.5%, because demand grows 5%/yr.
3. **Kenyan appliance ownership — two MTF sources disagree 3–10×.** 🔶 The M3
   asset flags (what v4 and §3.2 use) are nearly a strict subset of the core
   file's multi-select `m_m_3_group` (items M.15–M.40): of 712 households
   listing a mobile charger in the multi-select, 271 are "Yes" in M3. Rural
   grid-connected, weighted: colour TV 34.8% vs 9.6%, radio 39.3% vs 6.8%,
   bulb 25.6% vs 8.3%. Check Section M of the questionnaire to decide which is
   *ownership*. **Decided:** the headline uses the core question
   (`final_cfg.KENYA_OWNERSHIP_SOURCE = "core"`); M3 is the robustness run.
   v4's claim that Rwanda's appliance stock is 2.9× Kenya's was an artefact
   of M3.
   Detail: `data/processed/appliance_ownership_kenya_sources.csv`.
4. **§6.6 firewood sentence is probably right after all.** v4 concluded fuel
   codes 2 and 3 were different fuels. The microdata say otherwise: code 3 has
   **no quantity or price recorded for any of its 3,007 users** (the skip
   pattern of a collected fuel); code 2 carries prices (mean RWF 1,925). So
   2 = purchased, 3 = collected firewood. 🔶 Confirm labels in the
   questionnaire. ✍️ The 70.7% / 37.9% are **national**; for **rural**
   households (the relevant population) they are **82.5% / 44.8%**.
5. **The test-suite claim**: the manuscript says 28 tests; there are now 120+.

### ✍️ Manuscript text

- **§3.2** — replace the appliance paragraphs: ownership *measured* for both
  countries from their own MTF (Rwanda SECTION_EF1, n = 1,115 rural
  grid-connected; Kenya M3 or core multi-select, n = 521), weighted; wattages
  and use windows assumed and **identical** across countries; durations
  assumed and identical in the headline, Rwanda's measured hours a
  robustness case. Delete "daily use durations are not recorded in the MTF"
  (Rwanda records them). Report the cross-country comparison from
  `appliance_ownership_both.csv` [run].
- **§3.4** — delete "and diesel backup last"; add: "A single hybrid inverter
  is rated at 1.25 times the design-year peak load and caps total AC output."
  Delete the RURA/EPRA fuel-price sources.
- **§3.5** — "…meeting an unmet-demand constraint of 5% **in every project
  year**, evaluated on the full 20-year simulation with battery fade and
  replacement… Candidates are ranked on full-life LCOE; an exhaustive grid
  search on two scenarios returns the same optimum (§3.8)."
- **§3.8** — regenerate Table 2. Replace "Seed robustness" with the ensemble
  (Phase 2).
- **§5.1** — the "prediction not borne out" paragraph described a run in which
  Rwanda used Kenya's appliances. Rewrite against the real result [run].
- **Table 5** — paste `results/tables/table5.csv` (rows by project year).
  Synthetic illustration of the shape: Rwanda 2.1× in year 1 rising to 3.3×
  by year 20; Kenya 1.3× throughout. The abstract's "2.8-fold, $0.061 →
  $0.169" was the hand-picked 15 → 60 kWh case.
- **Reproducibility** — "covered by a 28-test suite" → the current count.
- **Figure 6 caption** says "tariff required for a 15% return", but the sweep
  targets *discount rate + 3 points*. Align one or the other
  (`viability.discount_sweep(hurdle_premium=…)`).

---

## Phase 2 — Defensibility

| Item | Status / output |
|---|---|
| Staged expansion or design-year 5/10 sensitivity; how the viability multiple moves | ✅ both — `expansion.csv` |
| Inverter sized to load | ✅ headline default |
| ESMAP reconciliation paragraph | ✅ `esmap_waterfall.csv`, `lcoe_components.csv`; ✍️ text below |
| Full grid vs two-stage search on two scenarios | ✅ `sizing_check.csv` — **identical optimum** in both (synthetic: 66–95 vs 5,467 evaluations) |
| Interannual resource variability | ✅ `interannual_summary.csv`, `interannual_by_year.csv` |
| 20+ seeds, CIs on the 8–9% and avoided-storage claims | ✅ 24 seeds, paired — `ensemble_summary.csv` |
| More ToU levels, or drop "90 kWh per US cent" | ✅ swept 0–12.5 ¢ — **drop it** (below) |
| Reframe §3.3 | ✍️ text below |

**Staged expansion (synthetic illustration).** Sizing to year 20 in one go
gives LCOE $0.92 and a 8.2× multiple; two stages (years 1–10, expanded at the
year-10 battery replacement) give $0.74 and 6.4×, with every year still
≤ 5% unmet. Single-stage designs for year 5 or 10 are cheaper still but
breach reliability badly later (40–48% worst-year unmet). The conclusion —
an order-of-magnitude gap — survives every sizing convention [run].

**The ToU slope cannot stand.** Under the modelled response, households shift
the full φ for *any* positive discount, so avoided storage is a step
function: 0.5 ¢ displaces exactly what 12.5 ¢ does (`tou_sweep.csv`,
`test_avoided_storage_is_a_step_function_of_discount`). "90 kWh per cent" is
a slope through two points of a step. ✍️ Replace §5.2's sentence and §6.5's
first "number" with: *avoided storage per unit φ* and the **break-even
discount** — the largest discount at which the operator's NPV still gains
(`tou_break_even.csv`) — which is a defensible regulatory parameter. The
elastic-response rows (`response = elastic`) are illustrative only.

**✍️ §3.3 reframed (draft).**
> φ is not estimated; we sweep it across 0, 0.3 and 0.5. Households shift
> only under a time-of-use tariff with a positive daytime discount; under a
> flat tariff φ is set to zero. This specification determines the *sign* of
> the substitution result by construction: the model cannot show that a
> discount causes shifting. What it shows is the *magnitude* of storage that
> shifting would displace if households responded as assumed, and what the
> discount would cost the operator in revenue. Because the response is
> modelled as a step, avoided storage does not depend on the size of the
> discount; we therefore report results per unit of φ and the largest
> discount at which the operator still gains, rather than a response per
> cent of discount. Establishing φ, and its dependence on the discount,
> requires a pilot.

**✍️ ESMAP reconciliation (draft, to sit in §5.1 after Table 3).**
> Our levelised costs sit well above ESMAP's reference of about $0.55/kWh at
> a 22% load factor [3]. Load factor is not the reason: the modelled systems
> run at roughly [run]% in year one. Three conventions account for most of
> the difference (Table Sx): the discount rate (12% real here against [run]),
> sizing for the worst year of a 20-year life with 5% annual demand growth —
> a growth reserve the plant carries for a decade — and demand per
> connection, which at [run] kWh/yr spreads per-connection costs
> (connection, its soft cost and per-customer O&M, together $[run]/kWh)
> thinly. Moving these one at a time towards benchmark conventions lowers
> LCOE by [run], [run] and [run]$/kWh respectively.
> 🔶 Confirm the ESMAP discount rate (`esmap.ESMAP_DISCOUNT_RATE`, set to 10%
> provisionally) and the load-factor anchors against the report.

**Interannual.** Report the 5–95% LCOE range over the 20 weather years, how
many weather years would breach the 5% constraint with the median-year
design, and what sizing to the P10 year costs [run]. ✍️ Update §4's
limitation and drop "single median year" as an unaddressed simplification.

**Ensemble.** ✍️ Every stochastic headline becomes "mean (95% CI)" over 24
paired seeds (`ensemble_summary.csv`); also report the 2.5–97.5 percentile
range — what a single realisation could have shown.

---

## Phase 3 — Contribution

| Item | Status / output |
|---|---|
| Size the operating subsidy: $/connection/yr, $/village, $/tCO₂ vs credits and RBF | ✅ third inverse solver; `operating_subsidy.csv`; 🔶 RBF level and credit prices need dated sources |
| Benchmark against Ringiti | ✅ code; 🔶 installed capacity/tariff must be filled from a citable source (`src/ringiti.py: RINGITI_ACTUAL`) |
| Report curtailment | ✅ every scenario row; `curtailment.csv`, `peak_and_curtailment.csv` |
| Peak effect of shifting | ✅ `peak_and_curtailment.csv` (cooking and system peak, flat vs ToU) |
| Household check on band assignment | ✅ `household_bands.csv`, `adoption_penalty_households.csv` |
| Optional: EPC in a household cost comparison | ✅ `household_cost.csv`; 🔶 purchased-wood spend, collection time, shadow wage |

**Operating subsidy (synthetic illustration of the outputs).** ~$415 per
connection per year (Rwanda), ~$125k per 300-household village per year,
falling to ~$59 per connection with a 95% capital grant — so capital grants
*reduce* but never remove the recurring commitment. Against collected
firewood, that is $600–5,300/tCO₂ depending on fNRB, two orders of magnitude
above indicative clean-cooking credit prices: carbon finance cannot close the
gap. ✍️ This turns §6.3's "the arithmetic points to operating subsidy" into a
costed recommendation [run]. 🔶 All emission factors are IPCC defaults or
useful-energy parity assumptions flagged in `operating_subsidy.CARBON`; the
credit-price range is indicative and must be replaced with a dated source.

**Peak effect (in the model already).** At φ = 0.5 the cooking peak rises
(v4: 30.0 → 39.0 kW; calibrated model: synthetic +28%) while storage falls.
✍️ Add to §5.2/§6.4 and tie to §2.1's transformer-overload concern: shifting
trades storage for coincident peak — relevant to distribution sizing.

**Household band check.** Under Rwanda's convex telescopic schedule, billing
the mean household *understates* revenue (Jensen) — strongly at low
penetration (synthetic: −12% to −41%), negligibly once every household cooks
electrically and sits above the lifeline. ✍️ Report the distribution of
household adoption penalties (p10–p90) alongside the mean-household factor.

---

## Phase 4 — Manuscript and submission package

| Item | Status |
|---|---|
| Author, affiliation, funding, COI, CRediT | 🔶 placeholders in `CITATION.cff`, `.zenodo.json`; manuscript front matter is yours |
| Public repository with DOI; data-availability statement; data-access path | ✅ `docs/DATA_ACCESS.md` (incl. draft statement); 🔶 enable the Zenodo–GitHub integration and tag a release to mint the DOI |
| Four reference placeholders | 🔶 see below |
| Figures: resolution, captions, colour-blind safety | ✅ `src/figures.py` (300 dpi PNG + PDF, validated CVD-safe palette, markers + direct labels, no twin axes); `figures/captions.md` |
| Cut to venue limit | ✅ `src/word_count.py`: body **5,760** words (+ 466 refs, 235 in tables); 🔶 confirm the AEF limit |
| Nomenclature table | ✅ `manuscript/nomenclature.md` |
| Abstract around corrected numbers | ✅ `manuscript/abstract_template.md`, rendered from results by `manuscript_tables.py --abstract` |

**Reference placeholders to resolve** (could not be verified from the
development environment — no access to Crossref):

- [5] Ramos-Galdo et al. (2025), *Energy for Sustainable Development*,
  S0973082625000419 — volume, article number/pages, DOI.
- [7] Bondo (Malawi) EPC study (2026), *Energy for Sustainable Development*,
  S0973082626000967 — authors, volume, pages, DOI.
- [15] SEforALL (2024) mini-grid CAPEX/OPEX benchmarking — exact title.
- [16] Sizing isolated mini-grids in Kenya (2024), S2667095X24000023 —
  authors, journal, DOI.

Also remove the diesel fuel-price sources from "Additional sources", and add
IPCC (2006) if the CO₂ figures are reported.

---

## Open decisions (🔶), in priority order

1. ~~Kenyan ownership source~~: resolved, core multi-select (M3 as robustness).
2. ~~Run `pipeline.py all` on real data~~: done; `manuscript_check.py`
   reports 0 mismatches against the current draft.
3. ~~Ringiti installed-system figures and source~~: 20 kW (TaiyangNews 2018),
   140 customers (Renewvia); battery and tariff not published.
4. Dated sources: Rwanda RBF per-connection grant; clean-cooking credit prices;
   ESMAP discount rate.
5. Figure 6 target-IRR convention.
6. Venue word limit; author metadata; licence (MIT chosen provisionally).
