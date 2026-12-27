"""Create a local engineering bundle without build caches or personal data files."""
import argparse, hashlib, zipfile, json, tempfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--portable', action='store_true', help='accepted for compatibility, always builds a source bundle')
args=parser.parse_args()
folder='W01_F/'
bundle=root/'W01_F_sources_local.zip'
# Only these reviewed paths ship. Never include later CSV logs or project backups.
paths="""
.gitattributes
.gitignore
LICENSE
README.md
README.en.md
README.ja.md
README.ko.md
README.de.md
README.fr.md
README.es.md
README.pt-BR.md
index.html
guide.html
tools/audit.py
tools/browser.sh
tools/build-local.sh
tools/check.sh
tools/guide.cjs
tools/pack.py
tools/parts.py
tools/parts.tpl
tools/sync_cost.py
tools/test_cost.cjs
tools/test_parts.cjs
mechanical/README.md
mechanical/W01.scad
mechanical/assembly.svg
mechanical/build.py
mechanical/check.py
mechanical/drawing.py
mechanical/fit.html
mechanical/fit.py
mechanical/labels.py
mechanical/labels.svg
mechanical/layout.json
mechanical/parts/aux_case.stl
mechanical/parts/aux_lid.stl
mechanical/parts/case.stl
mechanical/parts/cup_tray.stl
mechanical/parts/lid.stl
mechanical/scad.py
mechanical/template.py
mechanical/template.svg
mechanical/test_viewer.cjs
mechanical/validation.json
mechanical/viewer.html
mechanical/viewer.tpl
mechanical/views.py
electronics/README.md
electronics/W01_LCEDA_Std.zip
electronics/analog.json
electronics/analog.py
electronics/assembly.svg
electronics/checks.json
electronics/design.py
electronics/eda/PCB_W01.json
electronics/eda/SCH_W01.json
electronics/generate.py
electronics/harness.svg
electronics/pcb.svg
electronics/pins.csv
electronics/preview.py
electronics/review.json
electronics/schematic.svg
electronics/test_faults.py
electronics/verify.py
dashboard/README.md
dashboard/browser-test.cjs
dashboard/index.html
dashboard/preview.png
dashboard/test.cjs
firmware/README.md
firmware/W01/W01.ino
firmware/W01/W01Core.h
firmware/build/W01.size.txt
firmware/build_avr.sh
firmware/test.sh
firmware/tests/fake/Arduino.h
firmware/tests/test.cpp
docs/analog.md
docs/bom.csv
docs/cost.html
docs/electronics.md
docs/lifecycle.html
docs/parts.html
docs/placement.csv
docs/qa.md
docs/roadmap.md
docs/sourcing.md
docs/validation.txt
docs/water-lab.md
testing/README.md
testing/analog/README.md
testing/analog/events.cir
testing/analog/harness.py
testing/analog/harness.json
testing/analog/harness.md
testing/analog/matched.py
testing/analog/windows.json
testing/analog/windows.py
testing/analog/response.cir
testing/analog/sensitivity.cir
testing/analog/result.json
testing/analog/run.py
testing/analog/shared_mid.cir
testing/analog/shared_supply.cir
testing/analog/step.cir
testing/analog/unplug.cir
testing/browser.cjs
testing/check.sh
testing/emulator/README.md
testing/emulator/events.json
testing/emulator/simulated_events.csv
testing/emulator/hum.json
testing/emulator/spikes.json
testing/emulator/simulated_spikes.csv
testing/emulator/revb-baseline.json
testing/emulator/revc1-events.json
testing/emulator/result.json
testing/emulator/run.cjs
testing/emulator/simulated_hum.csv
testing/emulator/simulated_uart.csv
testing/emulator/vendor/avr8js/LICENSE
testing/emulator/vendor/avr8js/cpu/cpu.d.ts
testing/emulator/vendor/avr8js/cpu/cpu.js
testing/emulator/vendor/avr8js/cpu/instruction.d.ts
testing/emulator/vendor/avr8js/cpu/instruction.js
testing/emulator/vendor/avr8js/cpu/interrupt.d.ts
testing/emulator/vendor/avr8js/cpu/interrupt.js
testing/emulator/vendor/avr8js/index.d.ts
testing/emulator/vendor/avr8js/index.js
testing/emulator/vendor/avr8js/peripherals/adc.d.ts
testing/emulator/vendor/avr8js/peripherals/adc.js
testing/emulator/vendor/avr8js/peripherals/clock.d.ts
testing/emulator/vendor/avr8js/peripherals/clock.js
testing/emulator/vendor/avr8js/peripherals/eeprom.d.ts
testing/emulator/vendor/avr8js/peripherals/eeprom.js
testing/emulator/vendor/avr8js/peripherals/gpio.d.ts
testing/emulator/vendor/avr8js/peripherals/gpio.js
testing/emulator/vendor/avr8js/peripherals/spi.d.ts
testing/emulator/vendor/avr8js/peripherals/spi.js
testing/emulator/vendor/avr8js/peripherals/timer-attiny.d.ts
testing/emulator/vendor/avr8js/peripherals/timer-attiny.js
testing/emulator/vendor/avr8js/peripherals/timer.d.ts
testing/emulator/vendor/avr8js/peripherals/timer.js
testing/emulator/vendor/avr8js/peripherals/twi.d.ts
testing/emulator/vendor/avr8js/peripherals/twi.js
testing/emulator/vendor/avr8js/peripherals/usart.d.ts
testing/emulator/vendor/avr8js/peripherals/usart.js
testing/emulator/vendor/avr8js/peripherals/usi.d.ts
testing/emulator/vendor/avr8js/peripherals/usi.js
testing/emulator/vendor/avr8js/peripherals/watchdog.d.ts
testing/emulator/vendor/avr8js/peripherals/watchdog.js
testing/emulator/vendor/avr8js/types.d.ts
testing/emulator/vendor/avr8js/types.js
testing/emulator/vendor/avr8js/utils/assembler.d.ts
testing/emulator/vendor/avr8js/utils/assembler.js
testing/emulator/vendor/avr8js/utils/test-utils.d.ts
testing/emulator/vendor/avr8js/utils/test-utils.js
testing/firmware/Arduino.h
testing/firmware/README.md
testing/firmware/check_guards.py
testing/firmware/schedule.json
testing/firmware/schedule.md
testing/firmware/schedule.py
testing/firmware/result.json
testing/firmware/run.py
testing/firmware/stress.cpp
testing/index.html
testing/mech/README.md
testing/mech/assembly.py
testing/mech/result.json
testing/mech/run.py
testing/report.py
testing/report.tpl
testing/roundtrip.json
testing/roundtrip.py
testing/serial/README.md
testing/serial/streams.py
testing/serial/mutations.py
testing/serial/result.json
testing/serial/run.py
testing/session.txt
electronics/water/README.md
electronics/water/W01E_LCEDA_Std.zip
electronics/water/assembly.svg
electronics/water/check.py
electronics/water/checks.json
electronics/water/eda/PCB_W01E.json
electronics/water/eda/SCH_W01E.json
electronics/water/generate.py
electronics/water/pcb.svg
electronics/water/pins.csv
electronics/water/schematic.svg
firmware/build/W01E.size.txt
firmware/tests/water.cpp
mechanical/water/README.md
mechanical/water/assembly.svg
mechanical/water/casework.py
mechanical/water/validation.json
mechanical/water/water_case.stl
mechanical/water/water_lid.stl
testing/water/README.md
testing/water/browser.cjs
testing/water/coverage.py
testing/water/emulation.json
testing/water/index.html
testing/water/model.py
testing/water/protocol.py
testing/water/report.py
testing/water/report.tpl
testing/water/review.json
testing/water/simulated_water.csv
testing/water/steps.json
testing/water/vectors.json
testing/water/verify.py
docs/bom-f.csv
docs/cost-f.cjs
docs/cost-f.html
docs/cost-f.py
docs/fast-parts.md
electronics/fast/README.md
electronics/fast/W01F_LCEDA_Std.zip
electronics/fast/assembly.svg
electronics/fast/check.py
electronics/fast/checks.json
electronics/fast/eda/PCB_W01F.json
electronics/fast/eda/SCH_W01F.json
electronics/fast/generate.py
electronics/fast/pcb.svg
electronics/fast/pins.csv
electronics/fast/schematic.svg
firmware/build/W01F.size.txt
firmware/fast/Capture.h
firmware/fast/README.md
firmware/fast/build.sh
firmware/fast/fast.cpp
firmware/fast/regression.cpp
firmware/fast/test.sh
mechanical/fast/README.md
mechanical/fast/assembly.svg
mechanical/fast/casework.py
mechanical/fast/fast_case.stl
mechanical/fast/fast_lid.stl
mechanical/fast/validation.json
testing/fast/README.md
testing/fast/avr/run.cjs
testing/fast/avr/simulated_f.csv
testing/fast/avr/timing.json
testing/fast/browser.cjs
testing/fast/dc.json
testing/fast/decoder-test.cjs
testing/fast/decoder.js
testing/fast/drive.py
testing/fast/index.html
testing/fast/model.py
testing/fast/pulse.cpp
testing/fast/pulse.json
testing/fast/pulse.py
testing/fast/receive.py
testing/fast/report.py
testing/fast/report.tpl
testing/fast/review.json
testing/fast/verify.py
""".splitlines()
items=[root/path for path in paths if path]
executables={'firmware/build_avr.sh','firmware/test.sh','tools/build-local.sh','tools/check.sh'}
if not __debug__:raise SystemExit("Disable -O")
assert executables <= set(paths)
assert len(items)==len(set(items))
assert all(p.is_file() and not p.is_symlink() and root in p.resolve().parents for p in items)
review=json.loads((root/'electronics/review.json').read_text())
expected=dict(review['sha256'])
for name,digest in json.loads((root/'testing/water/review.json').read_text())['sha256'].items():
    assert expected.get(name,digest)==digest
    expected[name]=digest
for name,digest in json.loads((root/'testing/fast/review.json').read_text())['sha256'].items():
    assert expected.get(name,digest)==digest
    expected[name]=digest
expected.pop('firmware/build/W01.hex')
expected.pop('firmware/build/W01E.hex')
expected.pop('firmware/build/W01F.hex')
assert set(expected)<={p.relative_to(root).as_posix() for p in items}
# Fixed metadata avoids disclosing local mtimes, and makes repeated builds comparable.
# Validate before replacing a prior delivery. A failed build leaves that file intact.
with tempfile.TemporaryDirectory(prefix='w01-bundle-', dir=root) as temp:
    stage=Path(temp)/'delivery.zip'
    def add(z,name,data):
        info=zipfile.ZipInfo(folder+name)
        info.create_system=3
        info.external_attr=(0o100755 if name in executables else 0o100644) << 16
        z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    hashes={}
    with zipfile.ZipFile(stage,'w') as z:
        for p in sorted(items):
            name=p.relative_to(root).as_posix()
            data=p.read_bytes()
            digest=hashlib.sha256(data).hexdigest()
            if name in expected:assert digest==expected[name],name
            hashes[name]=digest
            add(z,name,data)
        manifest=''.join(f'{digest}  {name}\n' for name,digest in hashes.items()).encode()
        add(z,'SHA256SUMS.txt',manifest)
    with zipfile.ZipFile(stage) as z:
        assert z.testzip() is None
        assert z.read(folder+'SHA256SUMS.txt')==manifest
        assert len(z.namelist())==len(hashes)+1
        assert {i.filename for i in z.infolist() if (i.external_attr >> 16)&0o111}=={folder+n for n in executables}
        for name,digest in hashes.items():
            assert hashlib.sha256(z.read(folder+name)).hexdigest()==digest
            assert digest==hashlib.sha256((root/name).read_bytes()).hexdigest()
    stage.replace(bundle)
print('Verified',len(items),'files.',bundle.name,bundle.stat().st_size,'bytes')
