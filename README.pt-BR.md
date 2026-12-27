# Qingliu W01 F · Protótipo digital para ensinar difusão com dois copos

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · **Português (Brasil)**

*A interface offline, o manual e a documentação de apoio estão em chinês simplificado.*

> **O W01 não pode ser usado para hemodiálise, diagnóstico ou tratamento. É proibido conectá-lo a pessoas, animais, sangue, fluidos corporais, tubulações médicas ou equipamentos clínicos.** Esta versão não tem circuito sanguíneo, atuadores terapêuticos, isolamento de grau médico nem proteção contra água. Apenas o protótipo digital foi concluído. Não houve compra de componentes, fabricação de protótipos físicos, gravação do firmware em placa, impressão de peças, montagem de teste ou medições físicas. Consulte os limites de segurança do equipamento e as propostas de colaboração com instituições em [pesquisas futuras](docs/roadmap.md).

**Versão atual · Placa F independente.** Descompacte o código-fonte e abra a simulação da placa F no navegador. A placa usa firmware próprio, `W01F.hex`, e grava os dados no formato `F1`. Mantenha o hardware, a fiação, o firmware e os registros de F separados dos de D e E. Todos os resultados vêm de simulações digitais. Nenhum protótipo físico foi montado ou testado.

[Simulação da placa F](testing/fast/index.html) · [Esquema e PCB](electronics/fast/W01F_LCEDA_Std.zip) · [Montagem da caixa](mechanical/fast/assembly.svg) · [Lista de 40 itens](docs/bom-f.csv) · [Orçamento editável](docs/cost-f.html) · [Hipóteses e limites dos testes](testing/fast/README.md)

**Rompimentos e pulsos curtos.** Ao alternar a tensão de polarização, o modelo detectou um fio rompido mesmo com um caminho parasita de 68 kΩ. Um caminho de 10 kΩ ainda pode ocultar a falha. O comparador detectou um pulso de 20 µs que atingiu a tensão de alimentação em todos os 1.000 instantes de início simulados. Interrupções breves e outros eventos transitórios podem passar despercebidos.

**Circuito de entrada.** O resistor em série limita a corrente e o diodo limita a tensão positiva nas condições simuladas. A proteção não cobre todas as sobretensões. Um seguidor de tensão reduz a carga na saída do módulo. Ainda é preciso medir a corrente que a saída consegue fornecer e absorver. U3 usa o `MCP6562-E/SN` da Microchip em encapsulamento SOIC-8 estreito. Uma placa adaptadora separada liga cada pino diretamente ao terminal DIP-8 de mesmo número.

**Custo estimado.** A unidade sem módulos para testes a seco custa cerca de 74,61 CNY, a configuração com dois copos 263,07 CNY e o conjunto com a caixa auxiliar opcional 270,63 CNY. Ainda não há cotações de fornecedores.

O objetivo de longo prazo é reduzir o custo dos serviços de diálise. O projeto divide esse objetivo em duas frentes de trabalho que podem ser verificadas de forma independente. O W01 usa copos abertos à pressão atmosférica, água limpa e água com sal para demonstrar a difusão de íons pequenos e verificar a aquisição de dados em dois canais e o registro local. A [ferramenta de comparação de custos para instituições](docs/lifecycle.html) permite analisar a aquisição, a operação e a manutenção, os consumíveis e o uso efetivo. O custo dos materiais da bancada não é usado para estimar o preço de serviços médicos.

## Projetos anteriores · Placa principal D e adaptador E

Baixe e descompacte o código-fonte. Em seguida, abra o arquivo `index.html` da pasta raiz no navegador. Ao consultar o código on-line, você pode acessar diretamente o [desenho de montagem](electronics/assembly.svg), a [descrição das simulações](testing/README.md) e a [lista de componentes](docs/bom.csv).

**[Abrir a página inicial local do projeto](index.html)** · [Montagem e desmontagem em 3D](mechanical/viewer.html) · [Painel de observação offline](dashboard/index.html) · [Materiais e orçamento](docs/cost.html) · [Manual de uso](guide.html)

[Simulação de E](testing/water/index.html) · [Esquemático e PCB de E](electronics/water/W01E_LCEDA_Std.zip) · [Ligações e verificações da placa E](electronics/water/README.md) · [Montagem da placa](electronics/water/assembly.svg) · [Desenho da caixa](mechanical/water/assembly.svg) · [Modelo e limites](testing/water/README.md) · [CSV simulado](testing/water/simulated_water.csv)

**Escolha uma configuração.** Para o teste a seco, use a placa principal D com `W01.hex` e sem adaptador. Para o experimento com água, use a mesma placa com `W01E.hex` e o adaptador passivo E perto dos módulos. O script compila as duas variantes a partir de `firmware/W01/W01.ino` e define `W01_WATER_E` para E. HS é de 4,7 kΩ e HB, de 10 kΩ. Remova por completo o antigo cabo de polarização de 100 kΩ. Não o combine com E.

**Três falhas simuladas.** Antes e depois do rompimento de SIG, o circuito anterior indicava 176. Com E, a leitura passou de 346 para 610. Em um exemplo com o fio de retorno rompido e um caminho parasita de 4,7 MΩ até V+, a leitura foi 6. Com IN no mesmo potencial de V+, a leitura foi 837. Ao ampliar a faixa dos parâmetros extremos, os dois últimos casos apresentaram leituras de 0–17 e 817–850, respectivamente. E sinaliza amostras ≤120 ou ≥560. O receptor também destaca valores ≥720. Três grupos completos consecutivos fora da faixa, todos do mesmo lado, indicam uma anomalia persistente. O bit 4 de `flags` (valor 16) identifica E em cada linha do CSV. Mantenha separados os registros de D e E. Na mesma varredura, os intervalos foram de 223–523 em operação normal e de 589–625 com SIG interrompido. Falhas breves podem passar despercebidas. Desligue a alimentação antes de alterar a fiação.

**Limites.** Um caminho parasita de 68 kΩ ainda pode ocultar uma ruptura com uma leitura de 236. Os avisos não localizam a falha nem protegem contra sobretensão. Não reproduza curtos-circuitos ou sobretensões no equipamento real. Ainda é preciso verificar se o módulo consegue absorver a corrente de polarização. E passou apenas por verificações de software. Os resultados de ERC e DRC do JLCEDA Pro citados abaixo valem exclusivamente para a placa principal D.

### Comparação histórica com a revisão D

O diagrama de ligação e a tabela a seguir se referem ao cabo antigo de 100 kΩ. As leituras não se aplicam a E.

[Relatório interativo de simulação](testing/index.html#windows) · [Diagrama de ligação do cabo com polarização](electronics/harness.svg) · [Revisão das tolerâncias de montagem](testing/mech/README.md) · [Repetição dos testes offline](testing/README.md)

| Problema original | O que mudou | Resultado ao repetir o mesmo caso de teste |
| --- | --- | --- |
| O intervalo entre grupos chegava a cerca de 907 ms sem leituras válidas | O período de cada grupo passou de 1.000 ms para 100 ms. Cada grupo mantém 16 pares de leituras alternadas, com intervalo previsto de 6,25 ms entre pares | Na simulação do HEX, os intervalos máximos de A0 e A1 foram de 6,2990 e 6,2989 ms, respectivamente. Para um nível baixo de 500 ms, o número de casos em que houve leitura baixa passou de 4.019 para 8.000 entre os 8.000 instantes de início avaliados |
| Uma corrente de fuga de 0,30 µA mascarava o circuito aberto | R5 e R7 na placa principal passaram a ser resistores de 22 kΩ ligados ao terra. O cabo do ensaio com água ganhou um circuito de polarização na extremidade do módulo. Tanto o painel quanto o programa em Python verificam, para cada canal, se há três grupos consecutivos de leituras baixas | Com o circuito aberto por 3,05 s e a corrente de fuga presente, o número de casos com leitura baixa passou de zero para todos os 8.000 instantes de início. No modelo do cabo com polarização, a saída normal de zero resulta em 30–33 contagens. Com o fio de retorno à placa interrompido, o valor em regime permanente fica em 0–1 |
| Os terminais prendiam nos furos quando inseridos em ângulo | Os seis furos de J1/J2 passaram a Ø1,50 mm, mantendo as ilhas de solda de Ø3 mm. A passagem dos cabos foi alargada para 17 mm, com borda R2,4 e saída paralela dos três fios | No mesmo caso que apresentava interferência com inclinação de 1,5°, considerando diâmetros mínimos de Ø1,28 e Ø1,45 mm para os furos acabados das duas versões, a folga geométrica passou de −0,00654 para +0,07846 mm |

**Como interpretar as leituras.** A tabela apresenta resultados de modelos com instantes de início predeterminados. A detecção de uma leitura baixa isolada e a suspeita de desconexão após três grupos consecutivos são contabilizadas separadamente. Com o circuito aberto por 500 ms e a corrente de fuga presente, houve pelo menos uma leitura baixa em todos os 8.000 instantes de início. Nenhum deles atendeu ao critério de três grupos completos. Uma queda a zero por 50 ms ainda pode passar totalmente despercebida. Uma interrupção entre a saída e o conector de polarização pode manter a leitura em 171–181 contagens. Valores baixos também podem resultar de um curto para o terra, da falta de alimentação ou da ausência do circuito de polarização. Consulte os [limites de detecção de interrupções e a corrente de saída](testing/analog/harness.md).

**Verificações adicionais.** O firmware descarta o grupo se a amostragem começar com mais de 500 µs de atraso. Uma linha inválida interrompe a contagem de grupos consecutivos. Os receptores descartam linhas incompletas quando o prazo de recepção expira ou quando a montagem leva mais de 450 ms. Um caminho de condução parasita pode mascarar um fio rompido. A folga da tabela vale para uma direção específica de inclinação. Sob as mesmas hipóteses, com inclinação de 1,5°, o limite inferior para qualquer direção é de +0,07240 mm.

A 10 Hz, 86.400 grupos correspondem a cerca de 2,4 horas. Os novos furos têm diâmetro 0,20 mm maior que o recomendado para o terminal em avaliação. Ainda falta verificar o encaixe e a soldagem com peças reais. A capacidade do módulo de fornecer e absorver a corrente necessária também não foi confirmada.

## Primeiros passos com D e E

1. Abra [index.html](index.html) localmente no navegador, sem precisar de servidor, conta ou conexão de rede. Explore a demonstração com dados sintéticos, gire o modelo ou altere o orçamento. Primeiro, confira a origem das amostras no painel de observação. Dados sintéticos não servem como comprovação de medições reais.
2. No JLCEDA Professional, ative o modo totalmente offline e importe o [pacote conjunto do esquemático e da PCB da edição padrão](electronics/W01_LCEDA_Std.zip). As 126 verificações do editor para a PCB da revisão D não identificaram problemas. A verificação do esquemático não apontou erros nem avisos. O [registro do projeto](electronics/README.md) inclui as etapas de reconstrução. Para visualizar a placa, abra diretamente o [esquemático](electronics/schematic.svg), a [PCB](electronics/pcb.svg) e o [desenho de montagem](electronics/assembly.svg).
3. Analise primeiro a [lista de materiais de 52 linhas](docs/bom.csv) e os [critérios de seleção dos componentes](docs/sourcing.md). Depois, siga o [guia de eletrônica](docs/electronics.md) para verificar o encaixe das peças e fazer os testes a seco. Os testes a seco e o experimento com água usam a mesma unidade principal. O orçamento total com a unidade principal, os dois conjuntos de acessórios e a caixa auxiliar é de 281,13 yuans. A configuração para testes a seco custa 68,04 yuans e a de dois copos com caixa auxiliar, 276,03 yuans. Não foram solicitadas cotações, e a estimativa não inclui todos os custos de ferramentas, frete, mão de obra, perdas e quantidades mínimas de compra. Na página do orçamento, é possível inserir os preços unitários reais dos fornecedores. Os novos resistores de 22 kΩ aparecem com especificações genéricas, sem fabricante nem código de catálogo da loja definidos. A estimativa para o experimento com água é de 268,47 yuans com a caixa própria de E e sem a caixa auxiliar opcional. O fabricante e o código de HB também estão em aberto. A nova configuração aumenta o orçamento em 15,87 yuans.
4. Use em conjunto o [código-fonte do firmware](firmware/W01/W01.ino), o [script de compilação](firmware/build_avr.sh), o [formato da comunicação serial](firmware/README.md) e as [instruções do painel de observação](dashboard/README.md). O gabinete, a tampa superior, a bandeja para dois copos e a caixa auxiliar estão distribuídos em cinco [arquivos STL](mechanical/parts/). Consulte o [guia de montagem mecânica](mechanical/README.md). Só inicie o [experimento com água e dois copos](docs/water-lab.md) após concluir os testes a seco com o equipamento físico. As duas peças para impressão da caixa de E em `mechanical/water/` elevam o total a sete.

## Como repetir as verificações

Consulte o [resumo das verificações offline](docs/validation.txt). Para repeti-las localmente, são necessários Python 3.9+, um compilador de C++11 e Node.js 18+. O programa de verificação atualiza dois relatórios de validação em JSON e não abre a porta serial. `tools/build-local.sh` gera `W01.hex`, `W01E.hex` e `W01F.hex` com os registros de uso de memória. Os testes completos de regressão exigem os três arquivos HEX.

```sh
# Primeiro, verifique o código-fonte, o projeto, a mecânica, a lista de materiais e a interface
sh tools/check.sh
# Consulte firmware/README.md e substitua os dois caminhos pelos respectivos diretórios de instalação local
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# A regressão completa também exige o ngspice instalado localmente e um pseudoterminal POSIX
sh testing/check.sh
```

O pacote de código-fonte não inclui o compilador, o núcleo do Arduino nem o HEX já vinculado ao núcleo. Para verificar o firmware da placa de destino, use avr-gcc 7.3.0-atmel3.6.1-arduino7 e Arduino AVR Boards 1.8.8. Consulte a [documentação do firmware](firmware/README.md). A regressão completa verifica o SHA-256 de cada arquivo compilado. A página estática do manual já foi gerada. Após alterar o Markdown, você pode atualizá-la com o Node.js e o pacote marked instalados localmente, executando `node tools/guide.cjs`.

Se alterar a lista de materiais da placa F, gere novamente a página de orçamento com `python3 -B docs/cost-f.py`. Depois de alterar a lista de materiais de D e E, execute os dois comandos de geração a seguir e repita todas as verificações. Se mudar o modelo de um componente ou o projeto, também será preciso atualizar os resultados esperados definidos de forma independente, revisar os encapsulamentos e as áreas de montagem na placa e executar as verificações da edição profissional. Os [valores de hash dos arquivos](electronics/review.json) fornecidos na entrega servem apenas para identificar alterações em relação à versão original. Se houver mudanças nos arquivos de projeto, as verificações desta versão apontarão as diferenças. Não sobrescreva os valores de hash para pular a revisão técnica.

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

Os testes opcionais de regressão no navegador exigem o Playwright e o Chrome instalados localmente. Execute `sh tools/browser.sh` em um ambiente Node.js que consiga localizar o Playwright. Os testes usam um perfil temporário e o modo offline, sem abrir uma porta serial real.

## Código-fonte e dados

Esta cópia do código-fonte inclui os projetos D, E e F da edição padrão do JLCEDA, modelos editáveis, código-fonte do firmware, testes e dados sintéticos. Das revisões anteriores, foram incluídos apenas os dados comparativos necessários para os relatórios. O pacote não inclui o banco de dados do projeto da edição profissional, os registros originais de execução nem os arquivos de dados coletados pelos usuários.

O painel de observação funciona offline. Não insira dados de pacientes. Por padrão, o Git ignora os arquivos `W01-*.csv` exportados manualmente e o diretório `local-data/`. Mesmo assim, confira os arquivos novos antes de fazer um commit. Execute `python3 -B tools/pack.py` para gerar o pacote `W01_F_sources_local.zip` a partir de uma lista fixa de arquivos, com uma tabela de somas de verificação SHA-256.

## Licença

Os arquivos originais deste projeto são distribuídos sob a [licença MIT](LICENSE). O código de terceiros do AVR8js mantém o [aviso dos autores originais e a licença MIT](testing/emulator/vendor/avr8js/LICENSE).
