# Qingliu W01 F · A two-cup diffusion model for teaching

[简体中文](README.md) · **English** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

*The offline interface, handbook and supporting documents are in Simplified Chinese.*

> **For teaching only. Never use W01 for hemodialysis, diagnosis or treatment.** Never connect it to people, animals, blood, bodily fluids, medical tubing or clinical equipment. It has no blood circuit, treatment actuators, medical-grade electrical isolation or water protection. No components have been purchased, boards fabricated, firmware flashed, parts printed or hardware assembled or tested. See the [research roadmap](docs/roadmap.md) for the limits of the design and possible collaborations.

**Current model · Standalone board F.** Extract the source archive and open the F report in a browser. F uses its own firmware `W01F.hex` and the `F1` record format. Keep F separate from D and E, including their wiring, firmware and recordings. All results are digital simulations. No hardware has been built or tested.

[F simulation](testing/fast/index.html) · [Schematic and PCB](electronics/fast/W01F_LCEDA_Std.zip) · [Enclosure drawing](mechanical/fast/assembly.svg) · [40-line parts list](docs/bom-f.csv) · [Editable budget](docs/cost-f.html) · [Test assumptions and limits](testing/fast/README.md)

**What the model detects.** Alternating the bias exposed a broken wire with a 68 kΩ stray path. A 10 kΩ path could still hide it. In the phase sweep the comparator flagged a 20 µs pulse at the supply voltage at all 1,000 start times. Brief disconnections and other transients can still be missed.

**Input circuit.** Series resistance and a diode limit current and clamp positive excursions under the modeled conditions. They do not cover every overvoltage fault. A buffer reduces the load on the module. Its ability to source and sink current still needs measurement. U3 uses a Microchip `MCP6562-E/SN` in narrow SOIC-8 on a separate carrier with one-to-one pin mapping to the DIP-8 footprint.

**Estimated cost.** CNY 74.61 for the dry unit without modules, CNY 263.07 for the two-cup setup or CNY 270.63 with the optional enclosure. No supplier quotes have been obtained.

The project explores ways to reduce the cost of dialysis care. W01 uses two open cups of water and salt solution at atmospheric pressure to demonstrate how small ions diffuse. The digital prototype models two channels of data acquisition and local recording. A separate [cost comparison tool for institutions](docs/lifecycle.html) looks at purchasing, maintenance, consumables and utilization. The cost of this teaching setup cannot be used to estimate the cost of dialysis care.

## Earlier designs · Rev D and adapter E

To explore the model, download and extract the source, then open `index.html` in a browser. On GitHub, you can preview the [assembly drawing](electronics/assembly.svg), [simulation notes](testing/README.md) and [bill of materials](docs/bom.csv) directly.

**[Local home page](index.html)** · [3D assembly](mechanical/viewer.html) · [Offline dashboard](dashboard/index.html) · [Parts and budget](docs/cost.html) · [Handbook](guide.html)

[E simulation report](testing/water/index.html) · [E schematic and PCB](electronics/water/W01E_LCEDA_Std.zip) · [E wiring and checks](electronics/water/README.md) · [Board assembly](electronics/water/assembly.svg) · [Enclosure drawing](mechanical/water/assembly.svg) · [Model and limits](testing/water/README.md) · [Synthetic CSV](testing/water/simulated_water.csv)

**Choose one configuration.** For dry tests, use the Rev D main board with `W01.hex` and no adapter. For water experiments, the same main board uses `W01E.hex` with the passive E adapter near the modules. Both builds use `firmware/W01/W01.ino`. The build script defines `W01_WATER_E` for E. HS is 4.7 kΩ and HB is 10 kΩ. Remove the old 100 kΩ bias harness entirely. Do not combine the two designs.

**Three simulated faults.** When SIG was disconnected, the old circuit read 176 both before and after the break. With E the reading changed from 346 to 610. A broken return wire with a 4.7 MΩ path to V+ gave 6. With IN at V+, the reading was 837. These are individual examples. The expanded corner sweep gave 0–17 and 817–850 respectively for the last two cases. E flags samples ≤120 or ≥560. The receiver also highlights values ≥720. Three complete groups on the same side confirm a persistent excursion. Bit 4 of `flags` (value 16) identifies E in each CSV row. Keep D and E recordings separate. The expanded sweep gave 223–523 in normal operation and 589–625 with SIG open. Short faults can still be missed. Disconnect power before rewiring.

**Limits.** A 68 kΩ stray path can still hide a break at 236 counts. These indications cannot pinpoint faults or protect against overvoltage. Never simulate shorts or overvoltage on hardware. The module’s ability to sink the bias current needs verification. E has undergone software checks only. The JLCEDA Pro ERC and DRC results below apply solely to the D main board.

### Historical comparison for Rev D

The following diagram and table describe the former 100 kΩ harness. Its readings do not apply to E.

[Interactive simulation report](testing/index.html#windows) · [Bias harness diagram](electronics/harness.svg) · [Fit and tolerance checks](testing/mech/README.md) · [Rerun the tests offline](testing/README.md)

| Original problem | Change | Result when replaying the same cases |
| --- | --- | --- |
| Up to about 907 ms between valid readings across sample groups | The group period fell from 1,000 ms to 100 ms. Each group still has 16 alternating pairs of readings, with a target interval of 6.25 ms between pairs. | In the HEX simulation, the longest gaps were 6.2990 ms on A0 and 6.2989 ms on A1. For a 500 ms low signal, the number of start times with at least one low reading rose from 4,019 to 8,000 out of 8,000. |
| A leakage current of 0.30 µA masked an open circuit | R5 and R7 are now 22 kΩ pull-downs. The water experiment harness adds bias at the module end. Both the dashboard and Python receiver check each channel independently for three consecutive low groups. | For an open circuit lasting 3.05 s with leakage, all 8,000 start times produced a low reading, up from zero. The biased model gives 30–33 counts at normal zero output and 0–1 at steady state with the return signal wire open. |
| Terminal pins caught in the holes when tilted | All six J1/J2 holes now measure Ø1.50 mm. The pads remain Ø3 mm. The cable support is 17 mm wide, with an R2.4 edge and three parallel wires. | At the same 1.5° tilt and assumed minimum finished hole diameters of Ø1.28 and Ø1.45 mm respectively, the geometric clearance changed from −0.00654 to +0.07846 mm. |

**Interpreting the readings.** These simulations use a fixed set of start times. A single low reading and a possible disconnection lasting three complete low groups are counted separately. For a 500 ms open circuit with leakage, all 8,000 start times produced at least one low reading, but none met the three-group rule. A drop to zero lasting 50 ms can still go undetected. A break between the module output and the bias connection can still yield 171–181 counts. A short to ground, power loss or missing bias can also cause low readings. See [fault locations and drive current](testing/analog/harness.md).

**Additional checks.** The firmware drops a group if its sampling grid starts more than 500 µs late. A rejected line breaks the streak. The receivers discard partial lines that span a silence timeout or take more than 450 ms to assemble. Stray conduction can mask a broken wire. The clearance in the table applies to one tilt direction. Under the same assumptions, the lower bound for any direction at 1.5° is +0.07240 mm.

At 10 Hz, 86,400 groups cover about 2.4 hours. The new holes are 0.20 mm larger than the terminal manufacturer's recommendation. Fit, solderability and the module's ability to source and sink current still need physical testing.

## Getting started with D and E

1. Open [index.html](index.html) locally. No server, account or network is required. Explore the synthetic demo, rotate the model or change the budget. Check the data source on the dashboard before interpreting a plot. Synthetic samples cannot establish physical performance.
2. In fully offline mode, import the [Standard Edition schematic and PCB bundle](electronics/W01_LCEDA_Std.zip) into JLCEDA Pro. The Rev D PCB passed 126 editor checks and the schematic had no reported errors or warnings. The [design notes](electronics/README.md) cover rebuilding the project. Preview the [schematic](electronics/schematic.svg), [PCB](electronics/pcb.svg) and [assembly drawing](electronics/assembly.svg).
3. Review the [52-line parts list](docs/bom.csv) and [component selection notes](docs/sourcing.md), then follow the [electronics guide](docs/electronics.md) for fit checks and dry tests. Both setups share the same base unit. The dry setup is estimated at CNY 68.04 and the two-cup setup with the auxiliary enclosure at CNY 276.03. Buying both sets of accessories with one base unit costs an estimated CNY 281.13. The estimates lack supplier quotes and do not fully account for tools, shipping, labor, waste or minimum orders. Enter actual prices on the budget page. The new 22 kΩ resistors are specified generically, with no manufacturer or catalog number selected. The water setup without the optional auxiliary enclosure is estimated at CNY 268.47, including the separate E enclosure. The HB manufacturer and part number are also undecided. The new setup adds CNY 15.87 to the budget.
4. Use the [firmware source](firmware/W01/W01.ino), [build script](firmware/build_avr.sh), [serial format](firmware/README.md) and [dashboard guide](dashboard/README.md) together. Five [STL files](mechanical/parts/) cover the main case, lid, cup tray and auxiliary enclosure. See the [assembly guide](mechanical/README.md). Complete the physical dry tests before running the [two-cup water experiment](docs/water-lab.md). The E adapter adds two printable parts in `mechanical/water/` for a total of seven.

## Reproducing the checks

Start with the [offline validation summary](docs/validation.txt). Local checks require Python 3.9+, a C++11 compiler and Node.js 18+. They refresh two JSON validation reports without opening a serial port. `tools/build-local.sh` builds `W01.hex`, `W01E.hex` and `W01F.hex` with memory usage reports. The full suite requires all three files.

```sh
# Check the source, electronics, mechanical design, BOM and interface
sh tools/check.sh
# Replace both paths with your installation directories as described in firmware/README.md
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# The full regression suite also needs ngspice and POSIX pseudoterminals
sh testing/check.sh
```

The source package omits the compiler, Arduino core and linked HEX. To reproduce the reference build, use avr-gcc 7.3.0-atmel3.6.1-arduino7 and Arduino AVR Boards 1.8.8 as described in the [firmware guide](firmware/README.md). The full suite checks the SHA-256 digest of the resulting firmware. To refresh the static handbook after editing Markdown, run `node tools/guide.cjs` with Node.js and the `marked` package installed.

After editing the F parts list, regenerate the budget with `python3 -B docs/cost-f.py`. For the D and E parts list, run both commands below and repeat all checks. Part or design changes also require updating the independent expectations, reviewing footprints and rerunning the checks in JLCEDA Pro. The [reference hashes](electronics/review.json) detect changes to reviewed files. Investigate any mismatch before updating a hash.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

For the optional browser tests, install Chrome and make Playwright available to Node.js, then run `sh tools/browser.sh`. The tests use a temporary profile with networking disabled and never open a physical serial port.

## Source and data

This snapshot includes JLCEDA Standard projects for D, E and F, editable models, firmware source, tests and synthetic data. Earlier versions are represented only by comparison data used in the reports. The Pro project database, raw run logs and user recordings are excluded.

The dashboard works offline. **Never enter patient information.** Git ignores manual exports named `W01-*.csv` and files under `local-data/` by default. Always inspect added files before committing. Run `python3 -B tools/pack.py` to create the source archive `W01_F_sources_local.zip` from the fixed file list with a SHA-256 manifest.

## License

The original project files are available under the [MIT License](LICENSE). AVR8js retains its [original copyright notice and MIT license](testing/emulator/vendor/avr8js/LICENSE).
