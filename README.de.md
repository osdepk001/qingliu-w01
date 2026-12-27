# Qingliu W01 F · Digitaler Prototyp für einen Diffusionsversuch mit zwei Bechern

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Deutsch** · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

*Die Offline-Oberfläche, das Handbuch und die Begleitdokumentation sind auf vereinfachtem Chinesisch verfügbar.*

> **W01 darf weder zur Hämodialyse noch zur Diagnostik oder Behandlung eingesetzt werden. Der Anschluss an Menschen, Tiere, Blut, Körperflüssigkeiten, medizinische Schlauchsysteme oder klinische Geräte ist verboten.** Diese Version hat keinen Blutkreislauf, keine Aktoren für eine Behandlung, keine medizinische Schutzisolierung und keinen Schutz gegen Wasser. Es liegt ausschließlich ein digitaler Prototyp vor. Es wurden keine Teile beschafft, keine Muster gefertigt, keine Firmware auf ein Gerät übertragen und keine Teile gedruckt oder probeweise montiert. Messungen an realer Hardware stehen aus. Die [weiterführenden Forschungsansätze](docs/roadmap.md) erläutern die Einsatzgrenzen und enthalten Vorschläge zur Zusammenarbeit mit Einrichtungen.

**Aktueller Entwurf · Eigenständige Platine F.** Entpacken Sie den Quellcode und öffnen Sie die F-Simulation im Browser. F verwendet die eigene Firmware `W01F.hex` und das Datenformat `F1`. Halten Sie Platinen, Verdrahtung, Firmware und Aufzeichnungen von F und D/E getrennt. Alle Ergebnisse stammen aus digitalen Simulationen. Es wurde keine Hardware gebaut oder erprobt.

[F-Simulation](testing/fast/index.html) · [Schaltplan und PCB](electronics/fast/W01F_LCEDA_Std.zip) · [Gehäusemontage](mechanical/fast/assembly.svg) · [Stückliste mit 40 Positionen](docs/bom-f.csv) · [Kosten anpassen](docs/cost-f.html) · [Prüfbedingungen und Grenzen](testing/fast/README.md)

**Leitungsbruch und kurze Impulse.** Durch Umschalten der Vorspannung erkannte das Modell einen Leitungsbruch trotz eines parasitären Pfads von 68 kΩ. Ein Pfad von 10 kΩ kann den Fehler weiterhin verdecken. Bei allen 1.000 untersuchten Startzeitpunkten erkannte der Komparator einen 20 µs langen Impuls auf Versorgungsspannung. Kurze Unterbrechungen und andere Störungen können unbemerkt bleiben.

**Eingangsschaltung.** Vorwiderstand und Diode begrenzen den Strom und die positive Eingangsspannung unter den simulierten Bedingungen. Andere Überspannungen können ungeschützt bleiben. Ein Puffer entlastet den Modulausgang. Wie viel Strom dieser liefern und aufnehmen kann, muss noch gemessen werden. U3 verwendet den Microchip `MCP6562-E/SN` im schmalen SOIC-8-Gehäuse auf einer eigenen Adapterplatine, die jeden Pin direkt mit dem gleich nummerierten DIP-8-Anschluss verbindet.

**Kostenschätzung.** 74,61 CNY für das Gerät ohne Module zum Trockentest, 263,07 CNY für den Versuch mit zwei Bechern oder 270,63 CNY mit optionalem Zusatzgehäuse. Lieferantenangebote liegen noch nicht vor.

Langfristiges Ziel des Projekts ist es, die Kosten der Dialyseversorgung zu senken. Dazu verfolgen wir zwei voneinander unabhängig überprüfbare Ansätze. W01 veranschaulicht die Diffusion kleiner Ionen mit Wasser und Kochsalzlösung in offenen Bechern bei Umgebungsdruck. Damit lassen sich die zweikanalige Messwerterfassung und die lokale Aufzeichnung überprüfen. Ein separates [Werkzeug zum Kostenvergleich für Einrichtungen](docs/lifecycle.html) dient der Analyse von Beschaffung, Betrieb, Wartung, Verbrauchsmaterial und tatsächlicher Auslastung. Die Materialkosten des Versuchsaufbaus erlauben keinen Rückschluss auf den Preis medizinischer Leistungen.

## Frühere Entwürfe · Hauptplatine D und Adapter E

Laden Sie den Quellcode herunter, entpacken Sie das Archiv und öffnen Sie die Datei `index.html` im Stammverzeichnis mit einem Browser. Wenn Sie den Quellcode online durchsehen, können Sie direkt den [Bestückungsplan](electronics/assembly.svg), die [Erläuterungen zur Simulation](testing/README.md) und die [Stückliste](docs/bom.csv) aufrufen.

**[Lokale Projektstartseite öffnen](index.html)** · [3D-Montageansicht](mechanical/viewer.html) · [Offline-Messanzeige](dashboard/index.html) · [Material und Budget](docs/cost.html) · [Handbuch](guide.html)

[Simulation von E](testing/water/index.html) · [Schaltplan und Leiterplatte E](electronics/water/W01E_LCEDA_Std.zip) · [Verdrahtung und Prüfung der E-Platine](electronics/water/README.md) · [Bestückungsplan](electronics/water/assembly.svg) · [Gehäusezeichnung](mechanical/water/assembly.svg) · [Modell und Grenzen](testing/water/README.md) · [Simulierte CSV-Datei](testing/water/simulated_water.csv)

**Konfiguration wählen.** Beim Trockenversuch verwenden Sie die Hauptplatine D mit `W01.hex` ohne Adapter. Für den Wasserversuch verwenden Sie dieselbe Hauptplatine mit `W01E.hex` und dem passiven Adapter E nahe den Modulen. Das Build-Skript kompiliert beide Varianten aus `firmware/W01/W01.ino` und definiert für E das Makro `W01_WATER_E`. HS hat 4,7 kΩ und HB 10 kΩ. Entfernen Sie die alte Messleitung mit 100 kΩ Vorspannungswiderstand vollständig. Kombinieren Sie sie nicht mit E.

**Drei simulierte Fehler.** Bei einer Unterbrechung von SIG zeigte die alte Schaltung vor und nach der Unterbrechung jeweils 176 an. Bei E stieg der Wert von 346 auf 610. Eine offene Rückleitung mit einem parasitären Pfad von 4,7 MΩ zu V+ ergab im Beispiel 6. Lag IN auf dem Potenzial von V+, ergab sich 837. Die erweiterte Grenzwertanalyse lieferte für diese beiden Fälle 0–17 bzw. 817–850. E kennzeichnet Messwerte ≤120 oder ≥560. Der Empfänger hebt Werte ≥720 zusätzlich hervor. Liegen drei vollständige Gruppen hintereinander auf derselben Seite außerhalb des Bereichs, erscheint ein Hinweis auf eine anhaltende Abweichung. Bit 4 in `flags` (Wert 16) kennzeichnet E in jeder CSV-Zeile. Halten Sie D- und E-Aufzeichnungen getrennt. Dieselbe Analyse ergab 223–523 im Normalbetrieb und 589–625 bei unterbrochener SIG-Leitung. Kurze Fehler können unentdeckt bleiben. Schalten Sie vor Änderungen der Verdrahtung die Stromversorgung ab.

**Grenzen.** Ein parasitärer Pfad von 68 kΩ kann einen Leitungsbruch bei einem Messwert von 236 weiterhin verdecken. Die Hinweise erlauben keine eindeutige Fehlerortung und bieten keinen Überspannungsschutz. Erzeugen Sie an realer Hardware keine Kurzschlüsse oder Überspannungen. Ob das Modul den Vorspannungsstrom aufnehmen kann, ist noch zu prüfen. Für E liegen nur Softwareprüfungen vor. Die unten genannten ERC- und DRC-Ergebnisse aus JLCEDA Pro gelten ausschließlich für die Hauptplatine D.

### Historischer Vergleich mit Rev D

Das folgende Schaltbild der Messleitung und die Tabelle beziehen sich auf die frühere 100-kΩ-Leitung. Die Messwerte gelten nicht für E.

[Interaktiver Simulationsbericht](testing/index.html#windows) · [Schaltbild der Messleitung mit Vorspannung](electronics/harness.svg) · [Prüfung der Montagetoleranzen](testing/mech/README.md) · [Tests offline wiederholen](testing/README.md)

| Bisheriges Problem | Änderung | Ergebnis beim gleichen Testfall wie zuvor |
| --- | --- | --- |
| Zwischen zwei Messgruppen vergingen bis zu rund 907 ms ohne gültigen Messwert | Die Gruppenperiode wurde von 1.000 ms auf 100 ms verkürzt. Jede Gruppe enthält weiterhin 16 abwechselnd erfasste Messwertpaare mit einem Sollabstand von 6,25 ms zwischen den Paaren | In der Simulation der HEX-Datei betrugen die größten Abstände für A0 und A1 jeweils 6,2990 ms und 6,2989 ms. Bei einem 500 ms langen Tiefpegel stieg die Zahl der erkannten Fälle unter 8.000 Startzeitpunkten von 4.019 auf 8.000 |
| Ein Leckstrom von 0,30 µA verdeckte eine Leitungsunterbrechung | R5 und R7 auf der Hauptplatine sind jetzt Pulldown-Widerstände mit 22 kΩ. Die Messleitungen für die Wasserproben erhalten am Modul eine Vorspannung. Die Messanzeige und das Python-Programm prüfen für jeden Kanal getrennt, ob drei aufeinanderfolgende Gruppen durchgehend niedrige Werte aufweisen | Bei einer 3,05 s langen Unterbrechung mit Leckstrom trat für alle 8.000 Startzeitpunkte ein niedriger Messwert auf. Zuvor war es kein einziger. Im Modell der Messleitung mit Vorspannung liegen die Zählwerte bei einem regulären Nullsignal zwischen 30 und 33, bei unterbrochener Signalleitung zur Platine im eingeschwungenen Zustand zwischen 0 und 1 |
| Schräg eingeführte Anschlussstifte klemmten in den Bohrungen | Die sechs Bohrungen für J1 und J2 wurden auf Ø1,50 mm vergrößert. Die Lötaugen bleiben bei Ø3 mm. Die Kabelauflage ist jetzt 17 mm breit, mit Kantenradius R2,4. Die drei Adern werden parallel herausgeführt | Im selben kritischen Fall mit 1,5° Neigung änderte sich das geometrische Spiel von −0,00654 auf +0,07846 mm. Als untere Grenzwerte der fertigen Bohrungen wurden für die beiden Versionen Ø1,28 und Ø1,45 mm angenommen |

**Auswertung der Messwerte.** Die Tabelle zeigt Modellergebnisse für festgelegte Startzeitpunkte. Ein einzelner niedriger Messwert und der Verdacht auf einen Leitungsbruch nach drei aufeinanderfolgenden Gruppen werden getrennt gezählt. Bei einer 500 ms langen Unterbrechung mit Leckstrom trat für alle 8.000 Startzeitpunkte mindestens ein niedriger Wert auf. In keinem Fall war die Bedingung für drei vollständige Gruppen erfüllt. Ein Abfall auf null für 50 ms kann weiterhin ganz unbemerkt bleiben. Bei einer Unterbrechung zwischen dem Ausgang und dem Anschluss der Vorspannung sind weiterhin Zählwerte von 171 bis 181 möglich. Auch ein Kurzschluss gegen Masse, ein Stromausfall oder eine fehlende Vorspannung können niedrige Werte verursachen. Einzelheiten stehen unter [Unterbrechungsstellen und Treiberstrom](testing/analog/harness.md).

**Weitere Prüfungen.** Beginnt die Abtastung mehr als 500 µs zu spät, verwirft die Firmware die Gruppe. Eine fehlerhafte Zeile unterbricht die Zählung aufeinanderfolgender Gruppen. Die Empfänger verwerfen unvollständige Zeilen bei einer Empfangszeitüberschreitung oder wenn der Aufbau länger als 450 ms dauert. Ein parasitärer Strompfad kann einen Leitungsbruch verdecken. Das Spiel in der Tabelle gilt für eine bestimmte Kipprichtung. Bei 1,5° Neigung liegt die Untergrenze unter denselben Annahmen für alle Richtungen bei +0,07240 mm.

Bei 10 Hz entsprechen 86.400 Gruppen etwa 2,4 Stunden. Die neuen Bohrungen sind 0,20 mm größer als für die vorgesehene Anschlussklemme empfohlen. Pass- und Lötversuche an realen Teilen stehen aus. Ob das Modul den erforderlichen Strom sowohl liefern als auch aufnehmen kann, ist noch ungeklärt.

## Erste Schritte mit D und E

1. Öffnen Sie [index.html](index.html) lokal im Browser. Sie benötigen weder Server noch Benutzerkonto oder Netzwerk. Sehen Sie sich die Demo mit synthetischen Daten an, drehen Sie das Modell oder passen Sie das Budget an. Prüfen Sie zuerst die Datenquelle in der Messanzeige. Synthetische Daten sind kein Nachweis für reale Messungen.
2. Starten Sie 嘉立创 EDA (LCEDA Professional) im reinen Offline-Modus und importieren Sie das [gemeinsame Archiv für Schaltplan und Leiterplatte im Standardformat](electronics/W01_LCEDA_Std.zip). Die 126 Prüfungen der Leiterplatte in Version D ergaben im Editor keine Auffälligkeiten. Die Schaltplanprüfung meldete weder Fehler noch Warnungen. Die [Entwurfsdokumentation](electronics/README.md) beschreibt den Neuaufbau. Zur Ansicht können Sie [Schaltplan](electronics/schematic.svg), [Leiterplatte](electronics/pcb.svg) und [Bestückungsplan](electronics/assembly.svg) direkt öffnen.
3. Prüfen Sie zuerst die [Stückliste mit 52 Positionen](docs/bom.csv) und die [Auswahlkriterien](docs/sourcing.md). Prüfen Sie dann anhand der [Elektronikanleitung](docs/electronics.md) die Passung der realen Bauteile und führen Sie die Tests ohne Flüssigkeit durch. Trockenversuch und Wasserversuch nutzen dasselbe Grundgerät. Der Gesamtansatz für beide Zubehörsätze einschließlich Zusatzgehäuse beträgt 281,13 CNY. Die Ausstattung für den Trockenversuch allein ist mit 68,04 CNY veranschlagt, der Versuch mit zwei Bechern einschließlich Zusatzgehäuse mit 276,03 CNY. Es wurden keine Angebote eingeholt. Werkzeug, Versand, Arbeitskosten, Ausschuss und Mindestbestellmengen sind nicht vollständig berücksichtigt. Auf der Budgetseite können Sie die tatsächlichen Stückpreise der Lieferanten eintragen. Die neuen 22-kΩ-Widerstände sind nach allgemeiner Spezifikation aufgeführt. Hersteller und Artikelnummer im Händlerkatalog stehen noch nicht fest. Für die Wasservariante mit eigenem E-Gehäuse und ohne das optionale Zusatzgehäuse sind 268,47 CNY veranschlagt. Auch für HB sind Hersteller und Artikelnummer noch offen. Der neue Aufbau erhöht das Budget um 15,87 CNY.
4. [Firmware-Quellcode](firmware/W01/W01.ino), [Build-Skript](firmware/build_avr.sh), [serielles Datenformat](firmware/README.md) und [Anleitung zur Messanzeige](dashboard/README.md) sind aufeinander abgestimmt. Für Gehäuse, Deckel, Doppelbecherhalter und Zusatzgehäuse gibt es insgesamt fünf [STL-Dateien](mechanical/parts/). Siehe [mechanische Montage](mechanical/README.md). Beginnen Sie den [Wasserversuch mit zwei Bechern](docs/water-lab.md) erst nach Abschluss des Trockenversuchs mit realer Hardware. Zwei weitere Druckteile für das E-Gehäuse in `mechanical/water/` erhöhen die Gesamtzahl auf sieben.

## Prüfungen wiederholen

Siehe [Zusammenfassung der Offline-Prüfungen](docs/validation.txt). Für die lokale Wiederholung ohne Netzwerk benötigen Sie Python ab 3.9, einen C++11-Compiler und Node.js ab 18. Das Prüfprogramm aktualisiert zwei JSON-Prüfberichte und öffnet keine serielle Schnittstelle. `tools/build-local.sh` erzeugt `W01.hex`, `W01E.hex` und `W01F.hex` mit Angaben zur Speicherbelegung. Der vollständige Regressionstest benötigt alle drei HEX-Dateien.

```sh
# Zuerst Quellcode, Entwurf, Mechanik, Stückliste und Benutzeroberfläche prüfen
sh tools/check.sh
# Siehe firmware/README.md. Beide Pfade durch die lokalen Installationsverzeichnisse ersetzen
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# Für den vollständigen Regressionstest werden auch ngspice und POSIX-Pseudoterminals auf dem lokalen Rechner benötigt
sh testing/check.sh
```

Das Quellcodepaket enthält weder einen Compiler noch den Arduino-Core oder eine fertig gelinkte HEX-Datei. Verwenden Sie zur Prüfung der Zielfirmware avr-gcc 7.3.0-atmel3.6.1-arduino7 und Arduino AVR Boards 1.8.8. Siehe [Firmware-Anleitung](firmware/README.md). Der vollständige Regressionstest überprüft die SHA-256-Prüfsummen der Build-Ergebnisse. Das statische HTML-Handbuch ist bereits erstellt. Nach Änderungen am Markdown können Sie es lokal mit Node.js und dem Paket marked durch Ausführen von `node tools/guide.cjs` aktualisieren.

Erstellen Sie nach Änderungen an der F-Stückliste die Kostenseite mit `python3 -B docs/cost-f.py` neu. Führen Sie nach Änderungen an der Stückliste für D und E die beiden folgenden Befehle zur Neuerstellung und anschließend alle Prüfungen aus. Bei Änderungen an Bauteiltypen oder am Entwurf müssen Sie außerdem die unabhängig festgelegten Sollwerte aktualisieren, die Footprints erneut prüfen und die Prüfungen in der Professional-Version wiederholen. Die mitgelieferten [Dateiprüfsummen](electronics/review.json) dienen ausschließlich dazu, Abweichungen vom Original zu erkennen. Wenn Sie Entwurfsdateien ändern, meldet die aktuelle Prüfung diese Abweichungen absichtlich. Überschreiben Sie die Prüfsummen nicht einfach, um die technische Überprüfung zu umgehen.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

Die optionalen Browser-Regressionstests setzen lokal installiertes Playwright und Chrome voraus. Führen Sie `sh tools/browser.sh` in einer Node.js-Umgebung aus, in der das Playwright-Paket verfügbar ist. Die Tests verwenden ein temporäres Profil im Offline-Modus und öffnen keine reale serielle Schnittstelle.

## Quellcode und Daten

Dieser Quellcodestand enthält die LCEDA-Standard-Projekte für D, E und F, bearbeitbare Modelle, Firmware-Quellcode, Tests und synthetische Daten. Von früheren Versionen sind nur die für den Bericht erforderlichen Vergleichsdaten enthalten. Die Projektdatenbank der Professional-Version, ursprüngliche Ausführungsprotokolle und von Nutzern erfasste Dateien sind nicht enthalten.

Die Messanzeige kann offline verwendet werden. Geben Sie keine Patientendaten ein. Git ignoriert manuell exportierte Dateien nach dem Muster `W01-*.csv` sowie `local-data/` standardmäßig. Prüfen Sie vor dem Einchecken von Änderungen trotzdem alle neu hinzugefügten Dateien. Mit `python3 -B tools/pack.py` erstellen Sie anhand einer festen Dateiliste das Quellcodepaket `W01_F_sources_local.zip` mit einer Liste der SHA-256-Prüfsummen.

## Lizenz

Die projektspezifischen Originaldateien stehen unter der [MIT-Lizenz](LICENSE). Für den AVR8js-Code von Dritten bleiben der [ursprüngliche Urheberrechtsvermerk und die MIT-Lizenz](testing/emulator/vendor/avr8js/LICENSE) erhalten.
