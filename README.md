# Pinch Analysis of My Capstone IPA Plant

For my capstone, my team designed a 40,000 MT/yr isopropanol plant. As designed, it uses utilities for all heating and cooling. I built this workbook to see how much utility we could save with heat integration, and to sketch a simple exchanger network.

## Files

- `pinch_analysis.xlsx`: Inputs (stream table and checks), Calculations (problem tables for delta-Tmin = 5, 10, 15, 20 C, plus composite curve data), Results (targets, savings, network, chart), Worked example
- `validate_pinch.py`: a Python script I use to recompute the results and compare them with the workbook. 236 checks pass.

## Where my numbers come from

Stream data is from my team's capstone report (stream tables, unit operations summary, and PFD). The plant runs 8,000 h/yr.

Some values I had to estimate, and I labeled them in the workbook:

- Heat capacities: water-rich streams 4.14 to 4.15 kJ/kg/K, organic-rich streams 2.91 to 2.95, HPC feed 2.70. Pure water is 4.18 from Incropera Table A.6.
- LPC condenser at 45 C, from the IPA-water azeotrope at 0.2 bar (44.8 C, Wilson model from my MATLAB simulator).
- LPC reboiler at 95.9 C, saturation temperature of water at the column bottom pressure (0.873 bar).
- HPC condenser at 56.5 C, dew point of the C3-rich overhead at 8 bar.
- LPC feed 58 C and HPC feed 55 C, estimates from my column sizing work.

## Stream table

Duties in kW, 8,000 h/yr basis.

| ID | Stream | Type | Supply (C) | Target (C) | CP (kW/K) | Duty (kW) |
|---|---|---|---|---|---|---|
| H1 | Scrubber liquid cooler | Hot | 107.5 | 48.1 | 337.02 | 20,019.2 |
| H2 | Reactor effluent cooler | Hot | 120.0 | 35.9 | 6.42 | 539.5 |
| H3 | Reactor heat removal | Hot | 120.0 | 120.0 | - | 1,281.9 |
| H4 | LPC condenser | Hot | 45.0 | 45.0 | - | 6,643.9 |
| H5 | HPC condenser | Hot | 56.5 | 56.5 | - | 601.3 |
| H6 | Flash heat removal | Hot | 47.9 | 47.9 | - | 47.0 |
| H7 | Flash liquid cooler | Hot | 47.9 | 25.0 | 335.22 | 7,676.6 |
| C1 | LPC reboiler | Cold | 95.9 | 95.9 | - | 18,233.0 |
| C2 | HPC reboiler | Cold | 155.0 | 155.0 | - | 1,154.8 |
| C3 | Distillation feed preheat | Cold | 25.0 | 58.0 | 335.22 | 11,062.3 |
| C4 | Reactor feed preheat | Cold | 44.2 | 120.0 | 6.33 | 479.7 |
| C5 | HPC feed preheat | Cold | 45.0 | 55.0 | 4.69 | 46.9 |

Hot streams total 36,809.4 kW and cold streams 30,976.8 kW. With no integration, hot utility is 29,987.2 kW and cold utility is 36,329.8 kW.

I left out a few small streams: scrub water (temperature not given), purge (tiny), and the IPA product leaving at 81.3 C, since cooling it to storage was not part of our design.

## Method

I used the problem table algorithm (Linnhoff):

1. Shift hot streams down and cold streams up by delta-Tmin/2.
2. Sort the shifted temperatures into intervals and sum the CPs and isothermal duties in each one.
3. Isothermal streams need care. A cold one like the LPC reboiler goes in the interval above its temperature, and a hot one goes below. I got this wrong at first and it gave a hot utility target of 4.4 MW instead of 17.6 MW, so this step matters.
4. Cascade the heat surplus down. The most negative point gives the minimum hot utility, and that temperature is the pinch.
5. Plot the composite curves. They touch at the pinch, and the gaps at the ends are the utility targets.
6. Build the network above and below the pinch separately, with no heat crossing the pinch.

## Results (delta-Tmin = 10 C)

| Quantity | Value |
|---|---|
| Pinch, hot side / cold side | 105.9 C / 95.9 C (set by the LPC reboiler) |
| Minimum hot utility | 17,628.8 kW |
| Minimum cold utility | 23,461.4 kW |
| Current hot utility | 29,987.2 kW |
| Current cold utility | 36,329.8 kW |
| Hot utility saving | 12,358.5 kW (41.2%) |
| Cold utility saving | 12,868.3 kW (35.4%) |
| Heat recovered | 13,348.0 kW |
| Minimum exchanger units | 15 |

| delta-Tmin (C) | Qhmin (kW) | Qcmin (kW) | Hot saving |
|---|---|---|---|
| 5 | 15,911.6 | 21,744.2 | 46.9% |
| 10 | 17,628.8 | 23,461.4 | 41.2% |
| 15 | 18,200.1 | 24,032.7 | 39.3% |
| 20 | 18,232.2 | 24,064.8 | 39.2% |

The pinch stays at 95.9 C on the cold side for every delta-Tmin because the LPC reboiler dominates. Above 10 C the saving barely changes.

My proposed network has five matches. The big one is the scrubber liquid cooler heating the distillation feed, 11,062.3 kW. The rest are reactor heat to the LPC reboiler (1,281.9 kW), scrubber liquid above the pinch to the LPC reboiler (539.2 kW), reactor effluent to reactor feed (416.4 kW), and scrubber liquid remainder to the HPC feed (46.9 kW). The LPC condenser at 45 C is too cold to heat anything, so it stays on cooling water.

## Numbers in our report I had to think about

A few values in our report do not fully agree with each other. I kept them visible in the workbook instead of hiding them:

1. **LPC reboiler duty.** Our report table says 28,832 kW, but my energy balance from the stream data gives 18,233 kW. The difference is mostly the heat to warm the subcooled feed. I use 18.2 MW as my base case, and the workbook keeps the report basis as an alternative (hot saving 42.8% instead of 41.2%).
2. **Scrubber outlet at 107.5 C.** This is the one I trust least. The scrubber is fed at about 35 C, and the absorption heat is only about 1,400 kW, but heating that much liquid to 107.5 C needs about 24,400 kW. The outlet should be closer to 39 C. My base case uses 107.5 C because that is what we printed, and I ran an alternative case at 39 C: hot utility target 25.2 MW, hot saving only 15.9%, about 4.8 MW. So my headline 41% saving is only as good as that one temperature, and I say so when I present it.
3. **Reactor feed at 44.2 C.** The feeds enter at 120, 120, and 47.9 C, so mixing cannot give 44.2 C. I used it as printed. It overstates that duty by about 350 kW, under 2% of the total.
4. **Mass balance.** Our stream table is out by 5,260.6 MT/yr, under 0.3% of the total. It does not change the conclusions.

## Limits

This is a targeting study. It gives me minimum utility and a match list, not exchanger designs. I did not cover pressure drop, control, start-up, fouling, materials, or cost, and I did not estimate exchanger area. Heat capacities are constant, and I treat the reactor heat as available at 120 C, which in practice needs a cooling medium.

## How I use it

I only change the yellow cells on Inputs: temperatures, flows, heat capacities, duties, include flags, operating hours, delta-Tmin, or the LPC reboiler duty. Everything else is a live formula. The checks have to stay PASS. To run my 39 C alternative case, I set H1 to No and change H7 supply temperature to 39 C.
