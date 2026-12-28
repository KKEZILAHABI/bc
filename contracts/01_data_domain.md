# Contract 1: data and domain

## Source series

Source file: `wfp_food_prices_ken.csv` (WFP, on HDX, CC BY-IGO). Columns: date, admin1, admin2, market, market_id, latitude, longitude, category, commodity, commodity_id, unit, priceflag, pricetype, currency, price, usdprice.

Apply these steps in this order.

| Step | Rule |
| :-- | :-- |
| 1 | Drop any row whose `date` starts with `#` (HDX tag row). Trim spaces on text columns |
| 2 | Keep `pricetype` = `Wholesale` |
| 3 | Keep only two series: commodity `Maize` with unit `KG`, and commodity `Maize (white, dry)` with unit `90 KG`. Everything else is dropped, including `Maize (white)`, which duplicates `Maize` |
| 4 | Drop rows with a missing, zero or negative price. Count them |
| 5 | Convert to KES per kg: `KG` stays as is, `90 KG` is divided by 90. Use `price`, never `usdprice` |
| 6 | Month = the `YYYY-MM` part of `date` |
| 7 | Link renamed markets (table below) |
| 8 | One row per market and month: the mean of all remaining rows |

Do not filter on `priceflag`. Do not remove low prices: the 8 to 11 KES/kg values are real.

| Old name | Linked to (name, `market_id` and coordinates kept) |
| :-- | :-- |
| Kisumu | Kibuye (Kisumu) |
| Mombasa | Kongowea (Mombasa) |
| Nairobi | Wakulima (Nairobi) |
| Nakuru | Wakulima (Nakuru) |

Name matching ignores case and outer spaces. `market_id` is an integer everywhere. Name and coordinates come from the newest price row for the market; if a coordinate is empty, use `wfp_markets_ken.csv`.

## Definitions

| Term | Definition |
| :-- | :-- |
| Month | Text, `YYYY-MM` |
| Price | KES per kg |
| Reports | A market reports in a month if it has a price for that month, even if it cannot be scored |
| Lag | An exact calendar lag. "3 months ago" is month t-3, never "three rows ago" |
| K | min(5, markets reporting). Markets that cannot be scored still count towards K |
| Alert | A scored market with rank at or below K. There can be fewer alerts than K |

## Label

label = 1 if max(P(t+1), P(t+2), P(t+3)) >= 1.15 x P(t), otherwise 0.

* The maximum is taken over whichever of the three months have a price for that market.
* If none of the three has a price, the label is null.
* Two uses, never to be mixed:
  * **Training and golden numbers:** label every row that has at least one future price.
  * **Outcomes in operation:** a row at month t is judged only when processing month M >= t+3. A null label is then stored as "no data to judge".

## Features (fixed names and order)

| Column | Type | Meaning |
| :-- | :-- | :-- |
| chg_1m | float, null | (P(t) - P(t-1)) / P(t-1) |
| chg_3m | float, null | (P(t) - P(t-3)) / P(t-3) |
| chg_6m | float, null | (P(t) - P(t-6)) / P(t-6) |
| month_of_year | integer | 1 to 12 |
| latitude | float | Market latitude |
| longitude | float | Market longitude |
| miss_chg_1m | integer | 1 if chg_1m is null, else 0 |
| miss_chg_3m | integer | 1 if chg_3m is null, else 0 |
| miss_chg_6m | integer | 1 if chg_6m is null, else 0 |

Features for month t use only prices up to month t.

## Completeness gate

Share missing = missing lags / 3, over chg_1m, chg_3m and chg_6m only. Threshold: **0.34**.

| Missing lags | chg_3m present | Route |
| :-- | :-- | :-- |
| 0 or 1 | either | `model` |
| 2 | yes | `rule` |
| 2 | no | `unscored`, reason `no_price_3_months_ago` |
| 3 | no | `unscored`, reason `no_price_history` |

## Two prediction sets for every month

| Set | `model_version_id` | Rows |
| :-- | :-- | :-- |
| Live | The active model version | Gate applied: `model` rows and `rule` rows ranked together |
| Baseline | `rule-v1` | Every market with chg_3m, all with source `rule`. A market without chg_3m is unscored: `no_price_history` if all three lags are missing, otherwise `no_price_3_months_ago` |

When `rule-v1` is itself the active version, only the baseline set is written.

## Scores and ranking

* The field is called `score`. It is a risk score, **not** a probability. No calibration is built.
* The model score is the XGBoost output, 0 to 1. The rule score is chg_3m.
* Rank first on the unclipped score, highest first, then `market_id`, lowest first. Then clip the score to the range 0 to 1 for storage. So a falling price is stored as 0 and still keeps its correct rank.
* One top-K function (Stream 3's `top_k_alerts`) sets the rank everywhere.

## Golden numbers (pinned file, months up to 2026-09)

| Check | Value |
| :-- | :-- |
| Linked markets | 20 |
| Market-months | 1,257 |
| Labelled market-months | 1,209 |
| Positive | 313 (25.89%) |
| Positive in February and March | 47.96% |
| Positive in July | 3.96% |
| Months with at least one price | 248 |
| Markets reporting per month | median 5, mean 5.07, range 1 to 16 |
| Months where the cap of five binds (more than 5 reporting) | 32 |
| Markets with at least 36 months | 7 |
| Markets with at least 63 months | 5 |

January 2006 to September 2026 is 249 calendar months, so one month has no prices at all. Code must cope with that gap.
