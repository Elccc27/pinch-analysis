# Pinch analysis — capstone IPA plant (CENG 124B, Group B07)

A heat-integration (pinch) analysis of the 40,000 MT/yr isopropanol plant from the
CENG 124B final report. The plant as designed uses utilities for all heating and
cooling. This workbook quantifies how much utility could be saved by heat
integration and proposes a simple heat-exchanger network.

## Files

| File | Contents |
| --- | --- |
| `pinch_analysis.xlsx` | Inputs (stream table, design parameters, checks), Calculations (problem tables for delta-Tmin = 5, 10, 15, 20 °C and the composite-curve data), Results (targets, savings, network, checks, verdict, composite-curve chart), Worked example (method narrative and headline finding) |
| `validate_pinch.py` | Independent Python recomputation of every key result, compared against the workbook after a LibreOffice recalculation. Run `python3 validate_pinch.py`. Result: **236 passed, 0 failed** (2026-12-02) |

## Source

- CENG 124B final report, Group B07, SPR 2026, "Design and Simulation of an
  Isopropanol (IPA) Production Plant" (180/200). Stream data: Tables 1-4
  (Summary Stream Tables, report pp.10-11), Table 5 (Unit Operations Summary,
  report p.12), PFD Figure 1 (report p.7), Sizing and Materials (report p.18).
  The plant operates 8,000 h/yr (report p.6).
- Heat capacities: liquid water 4.18 kJ/kg/K (Incropera, *Fundamentals of Heat
  and Mass Transfer*, Table A.6). The water-rich streams use 4.14-4.15
  kJ/kg/K (slightly below pure water to allow for the dissolved IPA and
  propylene); the organic-rich reactor feed and effluent use 2.91-2.95
  kJ/kg/K (mass-weighted from propylene ~2.5, IPA ~2.6 and water 4.18); the
  HPC feed uses 2.70 kJ/kg/K (IPA-rich liquid). These are estimates, not
  report values; see Assumptions.
- LPC condenser temperature 45 °C: the IPA-water azeotrope at 0.2 bar is
  44.8 °C, computed with the Wilson model from the
  [MATLAB distillation simulator](../matlab-distillation-simulator/) project
  (d12 = 4543.8, d21 = 5004.9 J/mol; Antoine constants as in that project).
- LPC reboiler temperature 95.9 °C: saturation temperature of water at the
  bottom pressure, 0.2 bar + 67.3 kPa column pressure drop (from the
  [distillation column sizing](../distillation-column-sizing/) project),
  i.e. 0.873 bar (steam tables).
- HPC condenser temperature 56.5 °C: dew point of the C3-rich overhead at
  8 bar by Raoult's law (propylene 83.1%, propane 15.7%, water 1.2%).
- LPC feed 58 °C and HPC feed 55 °C: estimates from the distillation
  column sizing project.

## Stream table

All duties in kW, 8,000 h/yr basis. CP = mass flow / 8,000 / 3.6 x cp.

| ID | Stream | Type | Supply (°C) | Target (°C) | CP (kW/K) | Duty (kW) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 6-COOL: scrubber liquid cooler | Hot | 107.5 | 48.1 | 337.02 | 20,019.2 | Table 2, stream 6-1 at 107.5 °C; cp 4.14 |
| H2 | 4-COOL: reactor effluent cooler | Hot | 120.0 | 35.9 | 6.42 | 539.5 | Table 1, effluent 120 °C; cp 2.95 |
| H3 | Reactor heat removal | Hot | 120.0 | 120.0 | — | 1,281.9 | Table 5 reactor -802.2 kW + C4 |
| H4 | LPC condenser | Hot | 45.0 | 45.0 | — | 6,643.9 | Table 5 |
| H5 | HPC condenser | Hot | 56.5 | 56.5 | — | 601.3 | Table 5 |
| H6 | Flash heat removal | Hot | 47.9 | 47.9 | — | 47.0 | Table 5 |
| H7 | 7-COOL: flash liquid cooler | Hot | 47.9 | 25.0 | 335.22 | 7,676.6 | Table 3, flash liquid 47.9 °C; cp 4.15 |
| C1 | LPC reboiler (net of feed preheat) | Cold | 95.9 | 95.9 | — | 18,233.0 | Unified energy-balance value (Ella, 2026-12-02); Table 5 gross 28,832.4 kW minus C3 = 17,770 kW |
| C2 | HPC reboiler | Cold | 155.0 | 155.0 | — | 1,154.8 | Table 5 |
| C3 | Distillation feed preheat | Cold | 25.0 | 58.0 | 335.22 | 11,062.3 | Sizing project feed 25 to 58 °C; cp 4.15 |
| C4 | Reactor feed preheat | Cold | 44.2 | 120.0 | 6.33 | 479.7 | Table 1, feed 44.2 to 120 °C; cp 2.91 |
| C5 | HPC feed preheat | Cold | 45.0 | 55.0 | 4.69 | 46.9 | LPC distillate 45 to 55 °C; cp 2.70 |

Totals: hot streams 36,809.4 kW; cold streams 30,976.8 kW; net (cold - hot)
-5,832.7 kW. Current utility (no integration): hot 29,987.2 kW (reboilers),
cold 36,329.8 kW (condensers + coolers + reactor).

Excluded streams: scrub water (heated inside the scrubber, temperature not
given); purge (51.6 MT/yr, negligible); DIPE (0 MT/yr); LPC bottoms / waste
water (Table 4 lists it at 224.2 °C, not consistent with the LPC bottoms);
HPC bottoms / IPA product (leaves the plant at 81.3 °C, cooling it to storage
is not part of the report's design); LPC distillate / HPC feed (internal
stream, its heating is C5).

## Method

Problem-table algorithm (Linnhoff), as in Linnhoff, Townsend, Boland, Hewitt,
Thomas, Guy and Marsland, *A User Guide on Process Integration for the
Efficient Use of Energy* (IChemE, 1982); also Smith, *Chemical Process:
Design and Integration* (Wiley, 2nd ed., 2016), ch. 3; Seider, Lewin, Seader,
Widagdo, Gani and Ng, *Product and Process Design Principles* (Wiley, 4th
ed., 2017), ch. 10; Sinnott and Towler, *Chemical Engineering Design*
(Butterworth-Heinemann, 6th ed., 2020), ch. 3.

1. Shifted temperatures: every hot stream is shifted down by delta-Tmin/2
   and every cold stream up by delta-Tmin/2, so a heat exchanger with a
   delta-Tmin approach is feasible at every match.
2. The 24 shifted temperatures are sorted into 23 intervals. For each
   interval, the hot and cold CPs and the isothermal duties are summed.
3. Isothermal streams need care: a cold isothermal stream (the LPC reboiler)
   is assigned to the interval ABOVE its temperature, and a hot one to the
   interval BELOW. A cold isothermal stream absorbs heat at its temperature,
   so it must be satisfied by heat from above; a hot one rejects heat at its
   temperature, so it is available below. Getting this wrong understates the
   hot-utility target badly (it gave 4.4 MW instead of 17.6 MW in the base case).
4. Heat cascade: the heat surplus of each interval is cascaded down. The most
   negative cascade value is the minimum hot utility Qhmin; the temperature
   where it happens is the pinch. Qcmin is the cascade value at the bottom
   plus Qhmin plus any hot isothermal duty at the bottom boundary.
5. Composite curves: the cumulative hot and cold duties are plotted against
   temperature. The two curves touch at the pinch; the horizontal gap at the
   top is Qhmin and the gap at the bottom is Qcmin.
6. Network: above the pinch, hot streams heat cold streams (and no cold
   utility is used); below the pinch, hot streams heat cold streams (and no
   hot utility is used); no heat is transferred across the pinch. The number
   of units is counted by Linnhoff's rule (streams crossing the pinch count on
   both sides; a cold isothermal stream exactly at the pinch counts above only).

## Results (base case, delta-Tmin = 10 °C)

| Quantity | Value |
| --- | --- |
| Pinch temperature, hot side / cold side | 105.9 °C / 95.9 °C (set by the LPC reboiler) |
| Minimum hot utility, Qhmin | 17,628.8 kW |
| Minimum cold utility, Qcmin | 23,461.4 kW |
| Current hot utility | 29,987.2 kW |
| Current cold utility | 36,329.8 kW |
| Hot utility saving | 12,358.5 kW (41.2%) |
| Cold utility saving | 12,868.3 kW (35.4%) |
| Heat recovered by the network | 13,348.0 kW |
| Minimum number of exchanger units | 15 |

### Delta-Tmin sensitivity

| delta-Tmin (°C) | Qhmin (kW) | Qcmin (kW) | Pinch hot (°C) | Pinch cold (°C) | Hot saving |
| --- | --- | --- | --- | --- | --- |
| 5 | 15,911.6 | 21,744.2 | 100.9 | 95.9 | 46.9% |
| 10 | 17,628.8 | 23,461.4 | 105.9 | 95.9 | 41.2% |
| 15 | 18,200.1 | 24,032.7 | 110.9 | 95.9 | 39.3% |
| 20 | 18,232.2 | 24,064.8 | 115.9 | 95.9 | 39.2% |

The pinch stays on the cold side at 95.9 °C (the LPC reboiler) for every
delta-Tmin. The saving is insensitive to delta-Tmin above 10 °C because the
LPC reboiler dominates the above-pinch deficit.

### Proposed heat-exchanger network (base case)

| Match | Duty (kW) |
| --- | --- |
| 1. 6-COOL → distillation feed preheat | 11,062.3 |
| 2. 6-COOL (above pinch) → LPC reboiler | 539.2 |
| 3. Reactor heat → LPC reboiler | 1,281.9 |
| 4. Reactor effluent (4-COOL) → reactor feed | 416.4 |
| 5. 6-COOL (remainder) → HPC feed | 46.9 |
| Residual hot utility | 17,628.8 |
| Residual cold utility | 23,461.4 |

The five matches add up to the heat recovered (13,346.8 kW, within rounding of
13,348.0 kW), and the residual utilities equal the targets, so the network
achieves the minimum. Match 1 does most of the work: the scrubber-liquid
cooler heats the whole distillation feed. The LPC condenser (6,643.9 kW at
45 °C) is too cold to heat anything and stays on cooling water.

## Report inconsistencies and how they were handled

1. **LPC reboiler duty.** Table 5 says 28,832.4 kW, but an independent energy
   balance from the stream data gives 18,233 kW (see the distillation column
   sizing project). The gap is mostly the feed sensible heat: the Table 5
   value is approximately the balance duty plus the heat to warm the subcooled
   feed (18,233 + 10,994 = 29,227 kW, 1.4% above Table 5). DECISION (Ella,
   2026-12-02): she uses the energy-balance value 18.2 MW for the LPC
   reboiler everywhere (28.8 MW would need ~58% more boilup than the stated
   reflux and feed condition imply, and Table 5 likely comes from a different
   run state than the final stream table). The base case in this workbook now
   uses C1 = 18,233 kW (a yellow input cell); the Inputs sheet Check 2
   verifies it against the 18,233 kW balance (exact match), and Check 1 shows
   the Table 5 net (gross minus C3, 17,770 kW, 2.6% below the C1 input) as a
   reference only. The Table 5 basis is kept as an alternative: with
   C1 = 17,770 kW, Qhmin = 17,165.8 kW, Qcmin unchanged at 23,461.4 kW,
   pinch unchanged at 105.9 / 95.9 °C, hot saving 42.8% (instead of 41.2%),
   cold saving unchanged at 35.4%.
2. **Table 4 mass balance does not close.** Out is 5,260.6 MT/yr short of in,
   and IPA out exceeds IPA in by 114.9 MT/yr (see the sizing project README).
   The stream table uses the printed mass flows as printed; the imbalance is
   under 0.3% of the total and does not change the conclusions.
3. **Scrubber outlet at 107.5 °C.** Table 2 lists the scrubber liquid (6-1)
   at 107.5 °C, but an adiabatic scrubber fed at ~35 °C cannot reach it: the
   absorption heat is only ~1,400 kW (IPA + C3 condensation), while heating
   81.4 kg/s of liquid (CP 337 kW/K) from 35 to 107.5 °C needs ~24,400 kW.
   The outlet should be ~39 °C. The base case uses 107.5 °C because it is
   what the report prints, and the alternative case below shows the range.
   Inputs Check 3 flags this.
4. **Reactor feed at 44.2 °C.** Table 1 lists the reactor feed (stream 3) at
   44.2 °C, but the three feeds enter at 120, 120 and 47.9 °C, so adiabatic
   mixing cannot give 44.2 °C (the mass-weighted mixing temperature is
   99.4 °C). The 44.2 °C value is used as printed; it overstates the C4 duty
   by ~350 kW, under 2% of the total cold duty. Inputs Check 4 flags this.
5. **Flash liquid at 25.0 °C.** Table 3 lists the flash liquid (stream 7) at
   25.0 °C, but the flash operates at 47.9 °C; 25.0 °C is the temperature
   after the 7-COOL cooler (the LPC feed). The 7-COOL duty (7,676.6 kW) is
   therefore computed from the flash temperature 47.9 °C down to 25.0 °C.
6. **LPC distillate composition.** The LPC distillate contains ~15%
   propylene/propane, which would not condense at 0.2 bar and 45 °C; the
   report treats it as a liquid product, and the condenser duty (6,643.9 kW)
   is used as reported.
7. **HPC top temperature.** The sizing project estimated the HPC top section
   at 150 °C, but the overhead is C3-rich (MW 38) and its dew point at 8 bar
   is ~56.5 °C, which is used for the HPC condenser.

### Alternative case: scrubber liquid at 39 °C

Because the 6-COOL duty rests on the 107.5 °C outlet that an energy balance
does not support, the targets were re-run with the scrubber liquid at 39 °C
(6-COOL excluded, 7-COOL from 39 °C): Qhmin = 24,797.3 kW, Qcmin = 8,090.2 kW,
pinch 45.0 / 35.0 °C. The hot saving drops from 41.2% to 17.3% (5.2 MW
instead of 12.4 MW), and the cold saving (against the smaller current cold
utility of 13,327.0 kW) is 39.3%. So the headline saving is only as reliable
as the 6-COOL duty. To reproduce it, set H1 to No in the Include column and
change H7's supply temperature to 39 °C. Note: this alternative was run on
the Table 5 reboiler basis (C1 = 17,770 kW); with the unified C1 = 18,233 kW
the same re-run gives Qhmin = 25.2 MW, Qcmin = 8.0 MW, pinch unchanged at
45.0 / 35.0 °C (hot saving 15.9%, about 4.8 MW).

## Assumptions and limits

- Every number traces to the report, a named published source, or a clearly
  labeled assumption. Temperatures and heat capacities not in the report are
  estimated as documented above; the condenser duties are report values
  (Table 5) and the LPC reboiler uses the unified energy-balance value
  18,233 kW (Table 5 gross 28,832.4 kW is noted as the report value), so the
  targets are most sensitive to the 6-COOL duty and the LPC reboiler duty,
  both of which are flagged and re-runnable.
- The analysis is a targeting study: it gives the minimum utility and a
  match list, not individual exchanger designs. It does not cover pressure
  drop, control, operability, start-up/shut-down, fouling, materials, or cost.
  No exchanger area or capital cost is estimated.
- The heat capacities are constant with temperature, and the isothermal
  duties (condensers, reboilers, reactor, flash) are taken as stated. The
  reactor heat is treated as available at 120 °C; in practice, removing it
  needs a cooling medium, not a process match.
- The 8,000 h/yr basis converts the report's annual mass flows to kg/s.
  Changing the operating hours on the Inputs sheet re-drives the CPs and
  duties.

## How to use

Change only the yellow cells on the Inputs sheet: the stream temperatures,
mass flows, heat capacities, isothermal duties, the Include flags, the
operating hours, delta-Tmin, or the LPC reboiler duty. Every result on
Calculations, Results and Worked example is a live formula and re-drives.
The Checks on Inputs and Results must stay PASS (Check 1 on Inputs is a
reference and shows INFO); a FAIL means the problem table or the network no
longer balances.

## Interview one-liner

我用夹点分析算了全厂的换热集成，夹点在 96 °C 左右，热公用工程可以从 30 MW 降到
17.6 MW，省 41%，主要靠一台换热器：107 °C 的洗涤塔出料把 25 °C 的精馏进料预热到
58 °C，省了 11 MW。不过这个数要打个折：洗涤塔出料温度报告里写的是 107 °C，
能量衡算说应该是 39 °C 左右，按 39 °C 算只能省 17%，大概 5 MW。
