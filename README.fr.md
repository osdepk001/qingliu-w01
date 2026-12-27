# Qingliu W01 F · Maquette numérique pour une expérience pédagogique de diffusion dans deux béchers

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · **Français** · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

*L’interface hors ligne, le manuel et les documents complémentaires sont en chinois simplifié.*

> **W01 ne doit servir ni à l’hémodialyse, ni au diagnostic, ni au traitement. Il est interdit de le raccorder à une personne, à un animal, à un circuit médical ou à un équipement clinique, ou de le mettre en contact avec du sang ou des liquides biologiques.** Cette version ne comporte aucun circuit sanguin, aucun actionneur thérapeutique, aucune isolation électrique de qualité médicale et aucune protection contre l’eau. Seule la maquette numérique est terminée. Aucun composant n’a été acheté, aucun prototype n’a été fabriqué et aucun micrologiciel n’a été chargé sur une carte. Aucune pièce n’a été imprimée en 3D ou montée à blanc et aucun essai n’a été réalisé sur du matériel réel. Les [pistes de recherche](docs/roadmap.md) précisent les limites d’utilisation et les possibilités de collaboration avec des établissements.

**Version actuelle · Carte F autonome.** Décompressez les sources et ouvrez la simulation F dans votre navigateur. F utilise son propre micrologiciel `W01F.hex` et le format de données `F1`. Gardez séparés les cartes, câblages, micrologiciels et enregistrements de F et des versions D et E. Tous les résultats proviennent de simulations numériques. Aucun prototype physique n’a été fabriqué ni testé.

[Simulation F](testing/fast/index.html) · [Schéma et circuit imprimé](electronics/fast/W01F_LCEDA_Std.zip) · [Montage du boîtier](mechanical/fast/assembly.svg) · [Nomenclature de 40 lignes](docs/bom-f.csv) · [Budget modifiable](docs/cost-f.html) · [Hypothèses et limites des essais](testing/fast/README.md)

**Coupures et impulsions brèves.** En alternant la tension de polarisation, le modèle détecte une coupure malgré un chemin parasite de 68 kΩ. Un chemin de 10 kΩ peut encore la masquer. Le comparateur a détecté une impulsion de 20 µs atteignant la tension d’alimentation pour chacun des 1 000 instants de départ simulés. Certaines coupures brèves et autres perturbations peuvent passer inaperçues.

**Circuit d’entrée.** La résistance en série limite le courant et la diode écrête les surtensions positives dans les conditions simulées. La protection ne couvre pas toutes les surtensions. Un étage tampon réduit la charge du module. Il reste à mesurer les courants que sa sortie peut fournir et absorber. U3 utilise un `MCP6562-E/SN` de Microchip en boîtier SOIC-8 étroit. Une carte adaptatrice distincte relie directement chaque broche à la borne DIP-8 de même numéro.

**Coût estimatif.** Le boîtier équipé pour les essais à sec sans modules revient à 74,61 CNY, la configuration à deux béchers à 263,07 CNY et celle avec boîtier auxiliaire à 270,63 CNY. Aucun devis fournisseur n’a été obtenu.

L’objectif à long terme du projet est de réduire le coût des services de dialyse. Il comporte deux volets qui peuvent être vérifiés indépendamment. W01 illustre la diffusion de petits ions dans des béchers ouverts à la pression atmosphérique, avec de l’eau et une solution de sel de cuisine. Il permet d’étudier l’acquisition sur deux voies et l’enregistrement local. Un [outil de comparaison des coûts pour les établissements](docs/lifecycle.html) permet d’analyser séparément les achats, l’exploitation, la maintenance, les consommables et l’utilisation réelle. Le coût des matériaux du banc d’essai ne permet pas de déduire le prix d’une prestation médicale.

## Versions précédentes · Carte principale D et adaptateur E

Téléchargez le code source, décompressez l’archive et ouvrez le fichier `index.html` à la racine du projet dans un navigateur. Si vous parcourez le dépôt en ligne, vous pouvez consulter directement le [plan d’implantation](electronics/assembly.svg), les [explications sur les simulations](testing/README.md) et la [nomenclature des composants](docs/bom.csv).

**[Ouvrir la page d’accueil locale](index.html)** · [Montage et démontage en 3D](mechanical/viewer.html) · [Tableau de bord hors ligne](dashboard/index.html) · [Matériel et budget](docs/cost.html) · [Manuel](guide.html)

[Simulation E](testing/water/index.html) · [Schéma et circuit imprimé E](electronics/water/W01E_LCEDA_Std.zip) · [Câblage et contrôles de la carte E](electronics/water/README.md) · [Implantation des composants](electronics/water/assembly.svg) · [Plan du boîtier](mechanical/water/assembly.svg) · [Modèle et limites](testing/water/README.md) · [CSV simulé](testing/water/simulated_water.csv)

**Choisissez une configuration.** Pour les essais à sec, utilisez la carte principale D avec `W01.hex` et sans adaptateur. Pour l’expérience avec de l’eau, utilisez cette même carte avec `W01E.hex` et placez la carte passive E près des modules. Le script compile les deux variantes à partir de `firmware/W01/W01.ino` et définit `W01_WATER_E` pour E. HS vaut 4,7 kΩ et HB vaut 10 kΩ. Retirez entièrement l’ancien câble de polarisation de 100 kΩ. Ne le combinez pas avec E.

**Trois défauts simulés.** Lors d’une coupure de SIG, l’ancien circuit affichait 176 avant et après la coupure. Avec E, la valeur est passée de 346 à 610. Dans un exemple avec le fil de retour coupé et une résistance parasite de 4,7 MΩ vers V+, la valeur était de 6. Avec IN au potentiel de V+, elle atteignait 837. En élargissant les valeurs extrêmes des paramètres, ces deux derniers cas ont donné respectivement 0–17 et 817–850. E signale les échantillons ≤120 ou ≥560. Le récepteur distingue aussi les valeurs ≥720. Trois groupes entiers consécutifs hors plage du même côté indiquent une anomalie persistante. Le bit 4 de `flags` (valeur 16) identifie E à chaque ligne du CSV. Séparez les enregistrements D et E. Le même balayage a donné 223–523 en fonctionnement normal et 589–625 lorsque SIG était coupé. Les défauts brefs peuvent passer inaperçus. Coupez l’alimentation avant de modifier le câblage.

**Limites.** Un chemin parasite de 68 kΩ peut encore masquer une coupure avec une lecture de 236. Ces indications ne permettent pas de localiser la panne et ne protègent pas contre les surtensions. Ne reproduisez aucun court-circuit ni aucune surtension sur du matériel réel. La capacité du module à absorber le courant de polarisation reste à vérifier. Les contrôles de la carte E sont uniquement logiciels. Les résultats ERC et DRC de JLCEDA Pro cités ci-dessous concernent exclusivement la carte principale D.

### Comparaison historique avec la révision D

Le schéma de câblage et le tableau qui suivent concernent l’ancien câble de 100 kΩ. Les valeurs ne s’appliquent pas à E.

[Rapport de simulation interactif](testing/index.html#windows) · [Schéma du câble de mesure avec polarisation](electronics/harness.svg) · [Vérification des tolérances de montage](testing/mech/README.md) · [Relancer les essais hors ligne](testing/README.md)

| Problème initial | Modification | Résultat en reprenant le même cas d’essai |
| --- | --- | --- |
| Jusqu’à environ 907 ms sans mesure valide entre deux groupes | La période des groupes passe de 1 000 ms à 100 ms. Chaque groupe conserve 16 paires de lectures alternées, avec un intervalle cible de 6,25 ms entre deux paires | Lors de la simulation du fichier HEX, les intervalles maximaux sont de 6,2990 ms sur A0 et de 6,2989 ms sur A1. Pour un niveau bas de 500 ms et 8 000 instants de départ, le nombre de cas où une valeur basse a été détectée passe de 4 019 à 8 000 |
| Un courant de fuite de 0,30 µA masquait une coupure | Sur la carte principale, R5 et R7 deviennent des résistances de rappel à la masse de 22 kΩ. Les câbles de mesure de l’eau reçoivent une polarisation côté module. Le tableau de bord et le programme Python vérifient séparément sur chaque voie si trois groupes consécutifs ne contiennent que des valeurs basses | Pour une coupure de 3,05 s avec courant de fuite, au moins une valeur basse est détectée pour chacun des 8 000 instants de départ, contre aucun auparavant. Dans le modèle du câble polarisé, le convertisseur indique de 30 à 33 points pour une sortie normale à zéro et de 0 à 1 point en régime établi lorsque le fil de signal vers la carte est coupé |
| Les broches des borniers se coinçaient lorsqu’elles étaient introduites de biais | Les six trous de J1 et J2 passent à Ø1,50 mm. Les pastilles conservent leur diamètre de 3 mm. Le support de passage des câbles est élargi à 17 mm, avec un arrondi R2,4 sur les bords. Les trois fils sortent en parallèle | Dans le même cas critique, avec une inclinaison de 1,5°, le jeu géométrique passe de −0,00654 à +0,07846 mm. Les diamètres minimaux supposés des trous finis sont respectivement de 1,28 et de 1,45 mm |

**Interprétation des mesures.** Les résultats du tableau proviennent de modèles et d’instants de départ prédéfinis. On comptabilise séparément une valeur basse isolée et une suspicion de coupure après trois groupes consécutifs. Pour une coupure de 500 ms avec courant de fuite, une valeur basse a été relevée pour chacun des 8 000 instants de départ. Aucun cas n’a rempli la condition sur trois groupes entiers. Une chute à zéro de 50 ms peut encore passer totalement inaperçue. Une coupure entre la sortie et le point de raccordement de la polarisation peut laisser une lecture de 171 à 181 points. Un court-circuit à la masse, une perte d’alimentation ou l’absence de polarisation peuvent également produire des valeurs basses. Voir les [points de coupure et le courant de sortie du module](testing/analog/harness.md).

**Vérifications complémentaires.** Le micrologiciel écarte le groupe si le début de l’échantillonnage a plus de 500 µs de retard. Une ligne invalide interrompt le décompte des groupes consécutifs. Les récepteurs rejettent les lignes incomplètes à l’expiration du délai de réception ou si leur assemblage prend plus de 450 ms. Un chemin de conduction parasite peut masquer une rupture de fil. Le jeu indiqué dans le tableau correspond à une orientation précise. Avec les mêmes hypothèses et une inclinaison de 1,5°, la borne inférieure toutes directions confondues est de +0,07240 mm.

À 10 Hz, 86 400 groupes correspondent à environ 2,4 heures. Le diamètre des nouveaux trous dépasse de 0,20 mm la valeur recommandée pour le bornier envisagé. L’ajustement et la soudure restent à vérifier sur pièces réelles. La capacité du module à fournir et à absorber le courant requis reste à confirmer.

## Premiers pas avec D et E

1. Ouvrez [index.html](index.html) localement dans le navigateur. Aucun serveur, compte ni accès au réseau n’est nécessaire. Vous pouvez explorer la démonstration avec des données synthétiques, faire pivoter le modèle ou modifier le budget. Vérifiez d’abord la provenance des échantillons sur le tableau de bord. Les données synthétiques ne peuvent pas servir de preuve de mesures réelles.
2. Dans 嘉立创 EDA (LCEDA Professional), en mode entièrement hors ligne, importez l’[archive au format Standard regroupant le schéma et le circuit imprimé](electronics/W01_LCEDA_Std.zip). Les 126 contrôles de l’éditeur sur le circuit imprimé de révision D n’ont révélé aucun problème. La vérification du schéma n’a signalé ni erreur ni avertissement. Le [dossier de conception](electronics/README.md) décrit les étapes de reconstruction. Pour examiner la carte, ouvrez directement le [schéma](electronics/schematic.svg), le [circuit imprimé](electronics/pcb.svg) et le [plan d’implantation](electronics/assembly.svg).
3. Examinez d’abord la [nomenclature de 52 lignes](docs/bom.csv) et les [critères de sélection des pièces](docs/sourcing.md). Suivez ensuite le [guide électronique](docs/electronics.md) pour vérifier l’ajustement des pièces réelles et effectuer les essais sans liquide. Les essais à sec et l’expérience avec de l’eau utilisent le même appareil de base. Le budget total avec les deux jeux d’accessoires et le boîtier auxiliaire est estimé à 281,13 CNY. La configuration pour les essais à sec revient à 68,04 CNY et celle à deux béchers avec boîtier auxiliaire à 276,03 CNY. Aucun devis n’a été demandé. L’outillage, le transport, la main-d’œuvre, les pertes et les quantités minimales de commande ne sont pas intégralement pris en compte. Vous pouvez saisir les prix unitaires réels des fournisseurs sur la page du budget. Les nouvelles résistances de 22 kΩ sont spécifiées par leurs caractéristiques génériques. Le fabricant et la référence du distributeur restent à choisir. Le montage avec de l’eau est estimé à 268,47 CNY avec le boîtier dédié de E et sans le boîtier auxiliaire facultatif. Le fabricant et la référence de HB restent également à choisir. Le budget augmente de 15,87 CNY.
4. Le [code source du micrologiciel](firmware/W01/W01.ino), le [script de compilation](firmware/build_avr.sh), le [format de la liaison série](firmware/README.md) et le [guide du tableau de bord](dashboard/README.md) vont de pair. Le boîtier principal, son couvercle, le support des deux béchers et le boîtier auxiliaire représentent au total cinq [fichiers STL](mechanical/parts/). Consultez le [guide de montage mécanique](mechanical/README.md). Attendez d’avoir terminé les essais à sec sur le matériel réel avant de commencer l’[expérience avec de l’eau dans deux béchers](docs/water-lab.md). Les deux pièces à imprimer pour le boîtier de E dans `mechanical/water/` portent le total à sept.

## Refaire les vérifications

Consultez le [résumé des vérifications hors ligne](docs/validation.txt). Pour relancer ces contrôles sur votre ordinateur sans connexion au réseau, il vous faut Python 3.9 ou une version ultérieure, un compilateur C++11 et Node.js 18 ou une version ultérieure. Le programme de vérification actualise deux rapports de validation JSON sans ouvrir de port série. `tools/build-local.sh` génère `W01.hex`, `W01E.hex` et `W01F.hex` avec les relevés d’occupation de la mémoire. Les tests de régression complets nécessitent les trois fichiers HEX.

```sh
# Vérifier d’abord le code source, la conception, la mécanique, la nomenclature et l’interface
sh tools/check.sh
# Voir firmware/README.md. Remplacer les deux chemins par les répertoires d’installation locaux
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# Les tests de régression complets nécessitent aussi ngspice et des pseudo-terminaux POSIX sur la machine
sh testing/check.sh
```

L’archive des sources ne contient ni compilateur, ni cœur Arduino, ni fichier HEX issu de l’édition de liens. Pour vérifier le micrologiciel cible, utilisez avr-gcc 7.3.0-atmel3.6.1-arduino7 et Arduino AVR Boards 1.8.8. Consultez le [guide du micrologiciel](firmware/README.md). Les tests de régression complets vérifient les empreintes SHA-256 des fichiers produits par la compilation. La page statique du manuel est déjà générée. Après avoir modifié les fichiers Markdown, vous pouvez la mettre à jour en exécutant `node tools/guide.cjs` avec Node.js et le paquet marked installés localement.

Après modification de la nomenclature F, régénérez la page de budget avec `python3 -B docs/cost-f.py`. Pour les modifications de la nomenclature D et E, exécutez les deux commandes de génération ci-dessous, puis relancez l’ensemble des vérifications. Si vous changez une référence ou la conception, mettez aussi à jour les résultats attendus établis indépendamment, réexaminez les empreintes des composants et relancez les contrôles de l’édition Professional. Les [empreintes numériques des fichiers](electronics/review.json) fournies servent uniquement à détecter les écarts par rapport à la version d’origine. Si vous modifiez les fichiers de conception, les contrôles de la version actuelle signaleront ces différences comme prévu. N’écrasez pas les empreintes numériques pour contourner l’examen technique.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

Les tests de régression facultatifs dans le navigateur nécessitent une installation locale de Playwright et de Chrome. Exécutez `sh tools/browser.sh` dans un environnement Node.js où le paquet Playwright est accessible. Les tests utilisent un profil temporaire en mode hors ligne et n’ouvrent aucun port série réel.

## Code source et données

Cet instantané des sources comprend les projets D, E et F au format LCEDA Standard, les modèles modifiables, les sources du micrologiciel, les tests et les données synthétiques. Pour les versions précédentes, seules les données de comparaison nécessaires au rapport sont fournies. La base de données du projet de l’édition Professional, les journaux d’exécution d’origine et les fichiers de mesures des utilisateurs ne sont pas inclus.

Le tableau de bord fonctionne hors ligne. N’y saisissez aucune donnée de patient. Git ignore par défaut les fichiers `W01-*.csv` exportés manuellement et le répertoire `local-data/`. Vérifiez tout de même les nouveaux fichiers avant de valider vos modifications. La commande `python3 -B tools/pack.py` génère l’archive `W01_F_sources_local.zip` à partir d’une liste fixe de fichiers et y joint un relevé des empreintes SHA-256.

## Licence

Les fichiers originaux de ce projet sont distribués sous [licence MIT](LICENSE). Le code tiers AVR8js conserve la [mention des droits d’auteur d’origine et sa licence MIT](testing/emulator/vendor/avr8js/LICENSE).
