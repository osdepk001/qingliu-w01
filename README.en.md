# Qingliu W01 Rev D · A two-cup diffusion model for teaching

[简体中文](README.md) · **English** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

*The offline interface, handbook and supporting documents are in Simplified Chinese.*

The project explores ways to reduce the cost of dialysis care. W01 uses two open cups of water and salt solution at atmospheric pressure to demonstrate how small ions diffuse. The digital prototype models two channels of data acquisition and local recording. A separate [cost comparison tool for institutions](docs/lifecycle.html) looks at purchasing, maintenance, consumables and utilization. The cost of this teaching setup cannot be used to estimate the cost of dialysis care.

> **For teaching only. Never use W01 for hemodialysis, diagnosis or treatment.** Never connect it to people, animals, blood, bodily fluids, medical tubing or clinical equipment. It has no blood circuit, treatment actuators, medical-grade electrical isolation or water protection. No components have been purchased, boards fabricated, firmware flashed, parts printed or hardware assembled or tested. See the [research roadmap](docs/roadmap.md) for the limits of the design and possible collaborations.

To explore the model, download and extract the source, then open `index.html` in a browser. On GitHub, you can preview the [assembly drawing](electronics/assembly.svg), [simulation notes](testing/README.md) and [bill of materials](docs/bom.csv) directly.

**[Local home page](index.html)** · [3D assembly](mechanical/viewer.html) · [Offline dashboard](dashboard/index.html) · [Parts and budget](docs/cost.html) · [Handbook](guide.html)

## What changed in Rev D

[Interactive simulation report](testing/index.html#windows) · [Bias harness diagram](electronics/harness.svg) · [Fit and tolerance checks](testing/mech/README.md) · [Rerun the tests offline](testing/README.md)

| Original problem | Change | Result when replaying the same cases |
| --- | --- | --- |
| Up to about 907 ms between valid readings across sample groups | The group period fell from 1,000 ms to 100 ms. Each group still has 16 alternating pairs of readings, with a target interval of 6.25 ms between pairs. | In the HEX simulation, the longest gaps were 6.2990 ms on A0 and 6.2989 ms on A1. For a 500 ms low signal, the number of start times with at least one low reading rose from 4,019 to 8,000 out of 8,000. |
| A leakage current of 0.30 µA masked an open circuit | R5 and R7 are now 22 kΩ pull-downs. The water experiment harness adds bias at the module end. Both the dashboard and Python receiver check each channel independently for three consecutive low groups. | For an open circuit lasting 3.05 s with leakage, all 8,000 start times produced a low reading, up from zero. The biased model gives 30–33 counts at normal zero output and 0–1 at steady state with the return signal wire open. |
| Terminal pins caught in the holes when tilted | All six J1/J2 holes now measure Ø1.50 mm. The pads remain Ø3 mm. The cable support is 17 mm wide, with an R2.4 edge and three parallel wires. | At the same 1.5° tilt and assumed minimum finished hole diameters of Ø1.28 and Ø1.45 mm respectively, the geometric clearance changed from −0.00654 to +0.07846 mm. |

**Interpreting the readings.** These simulations use a fixed set of start times. A single low reading and a possible disconnection lasting three complete low groups are counted separately. For a 500 ms open circuit with leakage, all 8,000 start times produced at least one low reading, but none met the three-group rule. A drop to zero lasting 50 ms can still go undetected. A break between the module output and the bias connection can still yield 171–181 counts. A short to ground, power loss or missing bias can also cause low readings. See [fault locations and drive current](testing/analog/harness.md).

**Additional checks.** The firmware drops a group if its sampling grid starts more than 500 µs late. A rejected line breaks the streak. The receivers discard partial lines that span a silence timeout or take more than 450 ms to assemble. Stray conduction can mask a broken wire. The clearance in the table applies to one tilt direction. Under the same assumptions, the lower bound for any direction at 1.5° is +0.07240 mm.

**Use matching revisions.** Use the Rev D board, bias harness, HEX and receiver together. The ten-column CSV format is unchanged from Rev C and has no revision field. Keep datasets separate because the circuit and sampling rates differ. At 10 Hz, 86,400 groups cover about 2.4 hours. The new holes are 0.20 mm larger than the terminal manufacturer's recommendation. Fit, solderability and the module's ability to source and sink current still need physical testing.

## Getting started

1. Open [index.html](index.html) locally. No server, account or network is required. Explore the synthetic demo, rotate the model or change the budget. Check the data source on the dashboard before interpreting a plot. Synthetic samples cannot establish physical performance.
2. In fully offline mode, import the [Standard Edition schematic and PCB bundle](electronics/W01_LCEDA_Std.zip) into JLCEDA Pro. The Rev D PCB passed 126 editor checks and the schematic had no reported errors or warnings. The [design notes](electronics/README.md) cover rebuilding the project. Preview the [schematic](electronics/schematic.svg), [PCB](electronics/pcb.svg) and [assembly drawing](electronics/assembly.svg).
3. Review the [46-line parts list](docs/bom.csv) and [component selection notes](docs/sourcing.md), then follow the [electronics guide](docs/electronics.md) for fit checks and dry tests. Both setups share the same base unit. The dry setup is estimated at CNY 68.04 and the two-cup setup with the auxiliary enclosure at CNY 260.16. Buying both sets of accessories with one base unit costs an estimated CNY 265.26. The estimates lack supplier quotes and do not fully account for tools, shipping, labor, waste or minimum orders. Enter actual prices on the budget page. The new 22 kΩ resistors are specified generically, with no manufacturer or catalog number selected.
4. Use the [firmware source](firmware/W01/W01.ino), [build script](firmware/build_avr.sh), [serial format](firmware/README.md) and [dashboard guide](dashboard/README.md) together. Five [STL files](mechanical/parts/) cover the main case, lid, cup tray and auxiliary enclosure. See the [assembly guide](mechanical/README.md). Complete the physical dry tests before running the [two-cup water experiment](docs/water-lab.md).

## Reproducing the checks

Start with the [offline validation summary](docs/validation.txt). Local checks require Python 3.9+, a C++11 compiler and Node.js 18+. They refresh two JSON validation reports without opening a serial port. Rebuilding the firmware updates the HEX and the memory usage report.

```sh
# Check the source, electronics, mechanical design, BOM and interface
sh tools/check.sh
# Replace both paths with your installation directories as described in firmware/README.md
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# The full regression suite also needs ngspice and POSIX pseudoterminals
sh testing/check.sh
```

The source package omits the compiler, Arduino core and linked HEX. To reproduce the reference build, use avr-gcc 7.3.0-atmel3.6.1-arduino7 and Arduino AVR Boards 1.8.8 as described in the [firmware guide](firmware/README.md). The full suite checks the SHA-256 digest of the resulting firmware. To refresh the static handbook after editing Markdown, run `node tools/guide.cjs` with Node.js and the `marked` package installed.

After changing the BOM, run both commands below and repeat all checks. Part or design changes also require updating the independent expectations, reviewing footprints and rerunning the checks in JLCEDA Pro. The [reference hashes](electronics/review.json) detect changes to reviewed files. Investigate any mismatch before updating a hash.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

For the optional browser tests, install Chrome and make Playwright available to Node.js, then run `sh tools/browser.sh`. The tests use a temporary profile with networking disabled and never open a physical serial port.

## Source and data

This Rev D snapshot includes the JLCEDA Standard project, editable models, firmware source, tests and synthetic data. Earlier versions are represented only by comparison data used in the reports. The Pro project database, raw run logs and user recordings are excluded.

The dashboard works offline. **Never enter patient information.** Git ignores manual exports named `W01-*.csv` and files under `local-data/` by default. Always inspect added files before committing. Run `python3 -B tools/pack.py` to create a source archive from the fixed file list with a SHA-256 manifest.

## License

The original project files are available under the [MIT License](LICENSE). AVR8js retains its [original copyright notice and MIT license](testing/emulator/vendor/avr8js/LICENSE).
