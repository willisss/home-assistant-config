# Session Log - Replacement Gate: make it efficiency- and friction-aware

- Scope: fix a latent miscalibration in `sensor.brain4_replacement_risk_acceptable`
  found while auditing buy/sell/hold performance.

## The bug
The gate tested `replacement <= sell_price - margin`: a FLAT margin against the
RAW replacement price, ignoring round-trip losses and friction — even though
`effective_sell_break_even` sitting right beside it already applies
`cost_basis / rte + friction`. The forward (replacement) view was therefore
softer than the sunk-cost view, which is backwards: the forward view is the one
that decides whether refilling the battery is affordable.

With replacement 26.17c, rte 0.88, friction 3c, margin 5c:
  old gate opened at 26.17 + 5     = 31.17c
  true break-even  26.17/0.88 + 3  = 32.74c
=> a ~1.5c window (31.17-32.74c) where a sale is APPROVED at a genuine loss of
up to ~1.7c/kWh, and where `margin` was not profit at all but a cushion over an
already-underwater trade.

Never fired historically (export has never reached 31c), but on 2026-07-17 the
21:30 forecast slot hit 31.0c — 0.17c short — so it had stopped being theoretical.

## The fix
`sell_price >= replacement/rte + friction + margin`, i.e. to put 1 kWh back you
must buy 1/rte kWh at the replacement price and wear one more cycle of friction;
only then is `margin` genuine profit. Fail-safe retained: replacement defaults
to 999 when unavailable, and rte <= 0 (bad config) forces 999 => blocks.
New attributes `replacement_true_cost` and `sell_price_needed` expose the
arithmetic for diagnosis.

Friction now appears in BOTH this gate and effective_sell_break_even. Not
double-counted: they are two INDEPENDENT tests that must each hold (sunk-cost
view vs forward-replacement view), not additive terms.

Side benefit: `brain4_replacement_margin` now means what it says. Previously
margin=0 would have meant "sell whenever replacement <= sell" (a guaranteed
loss); now margin=0 is exactly break-even, so the knob is safe to tune down if
more sells are wanted.

## Validation
Boundary table computed before deploy:
  sell 31.00c -> old block  / new block  | true P&L -1.74c
  sell 31.17c -> old ALLOW  / new block  | true P&L -1.57c   <- old approved a loss
  sell 32.74c -> old ALLOW  / new block  | true P&L +0.00c   <- old sold for zero profit
  sell 38.00c -> old ALLOW  / new ALLOW  | true P&L +5.26c
Live after reload: expected_replacement 0.2667 -> replacement_true_cost 0.3331
-> sell_price_needed 0.3831. Tonight's best forecast slot (0.31) remains
correctly blocked. check_config valid, no errors, decision normal.

## Caveat
This makes sells STRICTER (bar 31.17c -> 38.31c at current replacement). Given
winter Amber spreads, sells remain unlikely — but every one that does fire is
now guaranteed profitable. The sell path is still UNPROVEN in production (it has
never executed).

## Outcome
PASS.
