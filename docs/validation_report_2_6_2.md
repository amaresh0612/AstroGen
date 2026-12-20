# Validation — 2.6.2 final consistency corrections

## Chosen approach: Option A

Keep the **reference date/time** (typically 23 Nov + configured local time such as
09:00 IST) as the authority for:

- Cover Vimshottari (MD → Sukshma)
- Transits table
- Ruling Planets table / static RP overlap

Treat as **metadata clocks only** (do not redefine Sukshma/RP):

- Pack / PDF `generated_at` (UTC build time — may fall on 24 Nov IST)
- Natal `dasha.locked_at` (when periods were frozen)

If Sukshma Ketu is shown for a 23 Nov 09:00 IST reference while Ketu ends ~19:50
IST that day, that is **correct for the reference**, even if the pack was built
after local midnight when Venus is already running.

## H2 / promotion

H2 not activated by current dasha → **financial realization only**
(salary / bonus / benefits), assessed separately from confirmed title.

## Preserved

Identical RP wording · Section B timed RP · static vs timed · promotion/health
wording · semantic warnings · `rp_convergence_v2` thresholds · locked natal.

## Regression

No calculation threshold or locked-period changes → RP window totals for the
same natal/location/coverage must match the prior v2.6 baseline.
