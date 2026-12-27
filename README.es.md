# Qingliu W01 F · Prototipo digital para enseñar la difusión con dos vasos

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Español** · [Português (Brasil)](README.pt-BR.md)

*La interfaz sin conexión, el manual y los documentos de apoyo están en chino simplificado.*

> **El W01 no se puede utilizar para hemodiálisis, diagnóstico ni tratamiento. Está prohibido conectarlo a personas, animales, sangre, fluidos corporales, circuitos médicos o equipos clínicos.** Esta versión carece de circuito sanguíneo, actuadores terapéuticos, aislamiento de grado médico y protección frente al agua. Solo se ha completado el prototipo digital. No se han adquirido componentes, fabricado prototipos físicos, grabado el firmware en una placa, impreso piezas, realizado montajes de prueba ni tomado mediciones físicas. Consulta los límites de seguridad del equipo y las propuestas de colaboración con instituciones en [investigaciones futuras](docs/roadmap.md).

**Versión actual · Placa F independiente.** Descomprime el código fuente y abre la simulación de F en el navegador. F utiliza su propio firmware `W01F.hex` y el formato de registro `F1`. Mantén separados las placas, el cableado, el firmware y los registros de F y de las versiones D y E. Todos los resultados proceden de simulaciones digitales. Aún no se ha construido ni probado ningún prototipo físico.

[Simulación de F](testing/fast/index.html) · [Esquema y PCB](electronics/fast/W01F_LCEDA_Std.zip) · [Montaje de la caja](mechanical/fast/assembly.svg) · [Lista de 40 partidas](docs/bom-f.csv) · [Presupuesto editable](docs/cost-f.html) · [Supuestos y límites de las pruebas](testing/fast/README.md)

**Cortes y pulsos breves.** Al alternar la tensión de polarización, el modelo detectó un cable cortado pese a una vía parásita de 68 kΩ. Una vía de 10 kΩ aún puede ocultar el fallo. El comparador detectó un pulso de 20 µs que alcanzaba la tensión de alimentación en los 1.000 instantes de inicio simulados. Algunos cortes breves y otras perturbaciones pueden pasar inadvertidos.

**Circuito de entrada.** La resistencia en serie limita la corriente y el diodo recorta las sobretensiones positivas en las condiciones simuladas. La protección no cubre todas las sobretensiones. Un seguidor de tensión reduce la carga del módulo. Falta medir la corriente que su salida puede suministrar y absorber. U3 utiliza un `MCP6562-E/SN` de Microchip en encapsulado SOIC-8 estrecho. Una placa adaptadora independiente conecta cada patilla directamente al terminal DIP-8 del mismo número.

**Coste estimado.** La unidad para pruebas en seco sin módulos cuesta unos 74,61 CNY, la configuración de dos vasos 263,07 CNY y el conjunto con la caja auxiliar opcional 270,63 CNY. No se han solicitado ofertas a proveedores.

El objetivo a largo plazo es reducir el coste de los servicios de diálisis. El proyecto lo aborda mediante dos líneas de trabajo que se pueden revisar por separado. El W01 utiliza dos vasos abiertos a presión atmosférica, agua limpia y agua con sal para mostrar la difusión de iones pequeños y verificar la adquisición de datos en dos canales y el registro local. La [herramienta de comparación de costes para instituciones](docs/lifecycle.html) permite analizar las compras, la operación y el mantenimiento, los consumibles y el uso real. El coste de los materiales del banco de pruebas no se utiliza para estimar el precio de los servicios médicos.

## Diseños anteriores · Placa principal D y adaptador E

Descarga y descomprime el código fuente. Después, abre el archivo `index.html` del directorio raíz en el navegador. Si consultas el código en línea, puedes ver directamente el [plano de montaje](electronics/assembly.svg), la [descripción de las simulaciones](testing/README.md) y la [lista de componentes](docs/bom.csv).

**[Abrir la página local del proyecto](index.html)** · [Montaje y desmontaje en 3D](mechanical/viewer.html) · [Panel de observación sin conexión](dashboard/index.html) · [Materiales y presupuesto](docs/cost.html) · [Manual de uso](guide.html)

[Simulación de E](testing/water/index.html) · [Esquema y PCB de E](electronics/water/W01E_LCEDA_Std.zip) · [Conexiones y pruebas de la placa E](electronics/water/README.md) · [Montaje de la placa](electronics/water/assembly.svg) · [Plano de la caja](mechanical/water/assembly.svg) · [Modelo y límites](testing/water/README.md) · [CSV simulado](testing/water/simulated_water.csv)

**Elige una configuración.** Para las pruebas en seco, usa la placa principal D con `W01.hex` y sin adaptador. Para el experimento con agua, usa la misma placa con `W01E.hex` y el adaptador pasivo E cerca de los módulos. Ambas variantes se compilan a partir de `firmware/W01/W01.ino`. El script define `W01_WATER_E` para E. HS vale 4,7 kΩ y HB, 10 kΩ. Retira por completo el cable de polarización anterior de 100 kΩ. No lo combines con E.

**Tres fallos simulados.** El circuito anterior indicaba 176 tanto antes como después de la desconexión de SIG. Con E, la lectura pasó de 346 a 610. En un ejemplo con el retorno abierto y una vía parásita de 4,7 MΩ hacia V+, la lectura fue de 6. Con IN al potencial de V+, fue de 837. Al ampliar el barrido de valores extremos, estos dos últimos casos dieron 0–17 y 817–850, respectivamente. E marca las muestras ≤120 o ≥560. El receptor distingue también los valores ≥720. Tres grupos completos y consecutivos fuera del intervalo por el mismo lado indican una anomalía persistente. El bit 4 de `flags` (valor 16) identifica E en cada fila del CSV. Separa los registros D y E. El mismo barrido dio 223–523 en condiciones normales y 589–625 con SIG abierto. Los fallos breves pueden pasar inadvertidos. Desconecta la alimentación antes de cambiar el cableado.

**Límites.** Una vía parásita de 68 kΩ todavía puede ocultar una rotura con una lectura de 236. Los avisos no localizan la avería ni protegen contra sobretensiones. No reproduzcas cortocircuitos ni sobretensiones en equipos reales. Queda por comprobar si el módulo puede absorber la corriente de polarización. E solo se ha verificado mediante software. Los resultados de ERC y DRC de JLCEDA Pro que se citan más abajo se refieren exclusivamente a la placa principal D.

### Comparación histórica con la revisión D

El esquema de cableado y la tabla siguientes corresponden al cable anterior de 100 kΩ. Sus lecturas no son aplicables a E.

[Informe interactivo de simulación](testing/index.html#windows) · [Esquema del cable con polarización](electronics/harness.svg) · [Revisión de las tolerancias de montaje](testing/mech/README.md) · [Repetir las pruebas sin conexión](testing/README.md)

| Problema inicial | Cambio introducido | Resultado al repetir el mismo caso de prueba |
| --- | --- | --- |
| Entre grupos podían transcurrir hasta unos 907 ms sin lecturas válidas | El periodo de grupo pasó de 1 000 ms a 100 ms. Se mantienen 16 pares de lecturas alternadas por grupo, con un intervalo objetivo de 6,25 ms entre pares | En la simulación del HEX, los intervalos máximos de A0 y A1 fueron de 6,2990 y 6,2989 ms, respectivamente. Para un nivel bajo de 500 ms se ensayaron 8 000 instantes de inicio. El número de casos con lecturas bajas pasó de 4 019 a 8 000 |
| Una corriente de fuga de 0,30 µA ocultaba un circuito abierto | R5 y R7 en la placa principal pasaron a ser resistencias de 22 kΩ a masa. Se añadió polarización al cable del ensayo con agua, en el extremo del módulo. Tanto el panel como el programa en Python comprueban por separado si cada canal presenta tres grupos consecutivos de valores bajos | En un circuito abierto con fuga durante 3,05 s se pasó de cero detecciones a registrar valores bajos en los 8 000 instantes de inicio. En el modelo del cable con polarización, una salida normal de cero da 30–33 cuentas y una interrupción del conductor de retorno a la placa da 0–1 en régimen estable |
| Los terminales se atascaban al insertarlos en ángulo | Los seis orificios de J1/J2 pasaron a Ø1,50 mm y se mantuvieron las islas de soldadura de Ø3 mm. Se amplió el paso de cables a 17 mm, con borde R2,4 y salida paralela de los tres conductores | Al repetir el caso que fallaba con una inclinación de 1,5° y suponer diámetros mínimos de los orificios acabados de Ø1,28 y Ø1,45 mm para las dos versiones, el margen geométrico pasó de −0,00654 a +0,07846 mm |

**Cómo interpretar las lecturas.** La tabla muestra resultados de modelos con instantes de inicio predeterminados. Se contabilizan por separado la detección de un valor bajo aislado y la sospecha de desconexión tras tres grupos consecutivos. Cuando el circuito permaneció abierto con fuga durante 500 ms, en los 8 000 instantes de inicio se registró al menos un valor bajo. Ninguno cumplió el criterio de tres grupos completos. Una caída a cero de 50 ms todavía puede pasar totalmente inadvertida. Una interrupción entre la salida y el conector de polarización puede seguir dando 171–181 cuentas. Un valor bajo también puede deberse a un cortocircuito a masa, una pérdida de alimentación o la ausencia del circuito de polarización. Consulta el [alcance de la detección de interrupciones y la corriente de salida](testing/analog/harness.md).

**Verificaciones adicionales.** El firmware descarta el grupo si el muestreo comienza con más de 500 µs de retraso. Una línea no válida interrumpe el recuento de grupos consecutivos. Los receptores descartan las líneas incompletas al vencer el plazo de recepción o si tardan más de 450 ms en completarse. Una vía de conducción parásita puede ocultar la rotura de un cable. La holgura de la tabla corresponde a una dirección de inclinación concreta. Con los mismos supuestos y una inclinación de 1,5°, el límite inferior para cualquier dirección es de +0,07240 mm.

A 10 Hz, 86 400 grupos equivalen a unas 2,4 horas. El diámetro de los orificios nuevos supera en 0,20 mm el recomendado para el terminal propuesto. Todavía hay que comprobar el ajuste y la soldadura con piezas reales. Tampoco se ha confirmado que el módulo pueda suministrar y absorber la corriente necesaria.

## Primeros pasos con D y E

1. Abre [index.html](index.html) localmente en el navegador. No necesitas servidor, cuenta ni conexión de red. Puedes explorar la demostración con datos sintéticos, girar el modelo o modificar el presupuesto. Comprueba primero el origen de las muestras en el panel de observación. Los datos sintéticos no sirven como prueba de mediciones reales.
2. En JLCEDA Professional, activa el modo totalmente sin conexión e importa el [paquete conjunto de esquema y PCB de la edición estándar](electronics/W01_LCEDA_Std.zip). Las 126 comprobaciones del editor para la PCB de la revisión D no detectaron problemas. La comprobación del esquema no indicó errores ni advertencias. El [registro del diseño](electronics/README.md) incluye los pasos de reconstrucción. Para ver la placa, puedes abrir directamente el [esquema](electronics/schematic.svg), la [PCB](electronics/pcb.svg) y el [plano de montaje](electronics/assembly.svg).
3. Revisa primero la [lista de materiales de 52 filas](docs/bom.csv) y los [criterios de selección de componentes](docs/sourcing.md). Después, sigue la [guía de electrónica](docs/electronics.md) para comprobar el ajuste físico y realizar las pruebas en seco. Las pruebas en seco y el experimento con agua comparten la misma unidad principal. El presupuesto total con la unidad principal, ambos juegos de accesorios y la caja auxiliar es de 281,13 yuanes. La configuración para pruebas en seco cuesta 68,04 yuanes y la de dos vasos con caja auxiliar, 276,03 yuanes. No se han solicitado cotizaciones ni se han incluido todos los costes de herramientas, transporte, mano de obra, mermas y cantidades mínimas de pedido. Puedes introducir los precios unitarios reales de los proveedores en la página del presupuesto. Las nuevas resistencias de 22 kΩ figuran con especificaciones genéricas, sin fabricante ni referencia de tienda definitivos. El montaje con agua cuesta unos 268,47 yuanes si se incluye la caja propia de E y se omite la caja auxiliar opcional. El fabricante y la referencia de HB también están pendientes de selección. La nueva configuración aumenta el presupuesto en 15,87 yuanes.
4. Usa conjuntamente el [código fuente del firmware](firmware/W01/W01.ino), el [script de compilación](firmware/build_avr.sh), el [formato del puerto serie](firmware/README.md) y las [instrucciones del panel de observación](dashboard/README.md). La carcasa, la tapa superior, la bandeja para dos vasos y la caja auxiliar se distribuyen en cinco [archivos STL](mechanical/parts/). Consulta la [guía de montaje mecánico](mechanical/README.md). No inicies el [experimento con agua y dos vasos](docs/water-lab.md) hasta completar las pruebas en seco con el equipo físico. Los dos modelos imprimibles de la caja de E en `mechanical/water/` elevan el total a siete.

## Cómo repetir las comprobaciones

Consulta el [resumen de las comprobaciones sin conexión](docs/validation.txt). Para repetirlas localmente necesitas Python 3.9+, un compilador de C++11 y Node.js 18+. El programa de comprobación actualiza dos informes de validación en JSON y no abre el puerto serie. `tools/build-local.sh` genera `W01.hex`, `W01E.hex` y `W01F.hex` con sus informes de uso de memoria. La regresión completa requiere los tres archivos HEX.

```sh
# Comprueba primero el código fuente, el diseño, la mecánica, la lista de materiales y la interfaz
sh tools/check.sh
# Consulta firmware/README.md y sustituye ambas rutas por los directorios de instalación locales
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# La regresión completa requiere también ngspice instalado localmente y un pseudoterminal POSIX
sh testing/check.sh
```

El paquete de código fuente no incluye el compilador, el núcleo de Arduino ni el HEX ya enlazado. Para verificar el firmware de destino, usa avr-gcc 7.3.0-atmel3.6.1-arduino7 y Arduino AVR Boards 1.8.8. Consulta la [documentación del firmware](firmware/README.md). La regresión completa verifica la suma SHA-256 de cada archivo compilado. La página estática del manual ya está generada. Si modificas el Markdown, puedes actualizarla con Node.js y el paquete marked instalados localmente mediante `node tools/guide.cjs`.

Si cambias la lista de F, regenera la página del presupuesto con `python3 -B docs/cost-f.py`. Si modificas la lista de materiales de D y E, ejecuta estos dos comandos de generación y repite todas las comprobaciones. Si cambias un modelo de componente o el diseño, también debes actualizar los resultados esperados definidos de forma independiente, volver a revisar los encapsulados y sus huellas en la placa y ejecutar las comprobaciones de la edición profesional. Las [huellas digitales de los archivos](electronics/review.json) incluidas en la entrega solo sirven para detectar cambios respecto a la versión original. Si modificas archivos de diseño, las comprobaciones de esta versión indicarán las diferencias. No sobrescribas las huellas digitales para eludir la revisión técnica.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

Las pruebas de regresión opcionales del navegador requieren Playwright y Chrome instalados localmente. Ejecuta `sh tools/browser.sh` en un entorno de Node.js que pueda localizar Playwright. Las pruebas utilizan un perfil temporal y el modo sin conexión, sin abrir un puerto serie real.

## Código fuente y datos

Esta copia del código fuente incluye los proyectos D, E y F de la edición estándar de JLCEDA, modelos editables, código fuente del firmware, pruebas y datos sintéticos. De las revisiones anteriores solo se incluyen los datos comparativos necesarios para los informes. No se adjuntan la base de datos del proyecto de la edición profesional, los registros originales de ejecución ni los archivos de datos adquiridos por los usuarios.

El panel de observación funciona sin conexión. No introduzcas datos de pacientes. Git ignora de forma predeterminada los archivos `W01-*.csv` exportados manualmente y el directorio `local-data/`. Aun así, revisa los archivos nuevos antes de confirmar cambios. Ejecuta `python3 -B tools/pack.py` para generar el paquete `W01_F_sources_local.zip` a partir de una lista fija de archivos, con una tabla de sumas de comprobación SHA-256.

## Licencia

Los archivos originales del proyecto se distribuyen bajo la [licencia MIT](LICENSE). El código de terceros de AVR8js conserva el [aviso de los autores originales y la licencia MIT](testing/emulator/vendor/avr8js/LICENSE).
