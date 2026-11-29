# M3 — Relatório final

Projeto: Correção atmosférica (AC) de imagens de sensoriamento remoto para áreas de oceano aberto

Integrantes: Erick Lemos Barreto, Janine de Paula, Melissa Moreira de Oliveira

Link para apresentação M1: https://youtu.be/p47_E4aDF2k

Link para apresentação M2: https://youtu.be/hud27jPzctY

Link para apresentação M3: será presencial na terça-feira.


Relatórios anteriores: [proposta M1](proposta.md) e [relatório M2](relatorio_M2.md)

---

## 1. Problema, contexto, objetivos e escopo final

### 1.1 Problema

Um sensor orbital mede a radiância no topo da atmosfera (TOA). Essa medida mistura o que saiu da superfície com o que a própria atmosfera espalhou e absorveu no caminho. Sobre oceano aberto o problema é mais severo do que em terra: a água é escura no visível, então cerca de 90% do que o sensor registra vem da atmosfera e não da água. Sem remover essa contribuição, qualquer quantificação da cor da água fica comprometida.

### 1.2 Objetivo

Desenvolver e avaliar um pipeline de PDI que recebe uma cena Sentinel-2 L1C (reflectância de TOA) sobre oceano aberto e produz como saída a reflectância da água (ρw) banda por banda, apenas nos pixels de água válida, comparando o resultado com o produto oficial L2A da mesma cena.

### 1.3 Escopo final concluído

| Item | Situação |
| --- | --- |
| Leitura e emparelhamento das cenas L1C/L2A | concluído na M2 |
| Segmentação de água (nuvem, terra, margem, água) | concluído na M2 |
| Geometria de iluminação e visada por cena | concluído na M3 |
| Correção de ozônio e de Rayleigh | concluído na M3 |
| Correção de aerossol pelo pixel preto (par NIR) | concluído na M3 |
| Saída final em GeoTIFF georreferenciado (ρw por banda) | concluído na M3 |
| Avaliação quantitativa contra o L2A | concluído na M3 |
| Baseline, ablação e testes de validação | concluído na M3 |
| Figuras de resultado e casos de falha | concluído na M3 |

### 1.4 Mudanças em relação à proposta

1. **Recorte do escopo.** A M1 falava em corpos oceânicos em geral. Reduzimos para oceano aberto, porque em áreas costeiras a premissa do pixel preto deixa de valer (sedimento e fundo raso tornam a água não preta no infravermelho). Essa decisão já estava registrada na M1 e foi mantida.
2. **Saída declarada.** A M1 dizia "estimativa da reflectância da água". Na M3 isso virou um produto verificável: um GeoTIFF por cena, uma banda do arquivo para cada banda do Sentinel, com NaN fora da água e o α usado guardado nos metadados do arquivo.
3. **Ângulos.** A M1 previa extrair os ângulos junto com as bandas. Houve um imprevisto nos dados das cenas e passamos a consultar o catálogo STAC do Copernicus, que é público e não exige login. Os ângulos ficam salvos em `images/input/angulos.csv` para o projeto rodar offline depois da primeira execução.
4. **Exclusão de cenas.** Não estava previsto, mas 4 das 12 cenas ficaram fora da correção por critérios objetivos definidos no código (Sol baixo e máscara de água insuficiente). Isso está documentado na seção 8.

## 2. Fundamentação e fontes

O método segue a linha clássica de correção atmosférica para águas Case-1. O sinal medido no TOA é decomposto em parcelas, e cada uma é retirada na ordem em que entra:

```
ρ_TOA = T_ozônio · ( ρ_Rayleigh + ρ_aerossol + t · ρw )
```

- **Ozônio.** Absorção, não espalhamento. Entra como transmitância exponencial, com coluna fixa de 300 DU e coeficiente por banda. A correção é uma divisão.
- **Rayleigh.** Espalhamento pelo ar limpo. A espessura óptica vem da parametrização de Hansen e Travis (1974); a reflectância vem do espalhamento simples com função de fase de Rayleigh e dois termos de reflexão especular na superfície, calculados por Fresnel com índice de refração 1,34 (Gordon, Brown e Evans, 1988). Depende só dos ângulos, então é um valor por banda para a cena toda.
- **Aerossol (pixel preto).** Premissa de Gordon e Wang (1994): no infravermelho a água do oceano aberto não reflete, então o que sobra depois do Rayleigh nessas bandas é aerossol. Usamos duas bandas para medir o expoente de Ångström α pela razão entre elas e extrapolamos ρa(λ) ∝ λ^−α para o visível.
- **Transmitância difusa.** A luz que sai da água ainda atravessa a atmosfera. Dividimos por `exp(−τ/2μs)·exp(−τ/2μv)` no fim.


## 3. Dados, referências e protocolo de avaliação

### 3.1 Conjunto avaliado

Dataset montado por nós no Copernicus Data Space Ecosystem: 4 AOIs de oceano aberto × 3 datas × 2 níveis (L1C e L2A), totalizando 24 pastas de cena e 12 pares L1C/L2A. Resolução reamostrada para 20 m, CRS UTM do tile, GeoTIFF de duas camadas por banda (reflectância e dataMask). Bandas: B01 a B08, B8A, B11, B12 e, só no L1C, B10.

| AOI | Data | Zênite solar | Entra na avaliação |
| --- | --- | ---: | --- |
| AOI_1_Florianopolis | 2026_01_20 | 28,6° | sim |
| AOI_1_Florianopolis | 2026_06_16 | 57,5° | sim |
| AOI_1_Florianopolis | 2026_10_17 | 28,9° | sim |
| AOI_2_Canada | 2026_01_04 | 76,4° | **não** — Sol baixo |
| AOI_2_Canada | 2026_05_14 | 35,3° | sim |
| AOI_2_Canada | 2026_10_21 | 64,2° | sim |
| AOI_3_Norway | 2026_01_23 | 83,0° | **não** — Sol baixo |
| AOI_3_Norway | 2026_05_17 | 44,2° | sim |
| AOI_3_Norway | 2026_10_20 | 73,7° | **não** — Sol baixo |
| AOI_4_China | 2026_01_11 | 54,6° | sim |
| AOI_4_China | 2026_06_27 | 17,8° | **não** — máscara de água insuficiente |
| AOI_4_China | 2026_10_18 | 41,3° | sim |

**8 cenas corrigidas e avaliadas, 4 excluídas.** As exclusões são automáticas e vêm de dois critérios escritos no código, não de escolha caso a caso: `sol_alto_suficiente` (zênite solar ≤ 70°, em `correcao.py`) e `agua_suficiente` (pelo menos 5% de água válida, em `mascara.py`). Os dois casos de falha estão analisados na seção 8 e têm figura própria.

A avaliação cobre **14.967.578 pixels de água** no total, entre 848.238 e 3.068.829 por cena.

### 3.2 Referência de avaliação

Usamos como referência o produto **Sentinel-2 L2A** da mesma cena, mesma data e mesma grade, gerado pelo processador oficial Sen2Cor da ESA. Como confirmamos no Teste 2 da M2, cada par L1C/L2A tem o mesmo shape e o mesmo dataMask, o que torna a comparação pixel a pixel válida sem reamostragem. A comparação é feita apenas nos pixels que são água na nossa máscara **e** têm dado no L2A.

### 3.3 O papel do L2A: referência de coerência, não verdade de campo

Este ponto precisa ficar explícito, porque toda a leitura dos resultados depende dele.

**Nós não esperamos reproduzir numericamente o L2A, e não é isso que a comparação está medindo.** O L2A não é uma medida de campo da reflectância da água: é a saída de outro algoritmo, o Sen2Cor, que foi desenvolvido e calibrado principalmente para alvos terrestres, usa uma cadeia bem mais completa que a nossa (espalhamento múltiplo, tabelas de transferência radiativa, estimativa de vapor d'água e de aerossol por cena, correção de adjacência) e, como mostramos na seção 7, mantém um patamar de reflectância da ordem de 0,010 em bandas onde a água do oceano aberto é fisicamente preta. Tratar o L2A como verdade absoluta levaria à conclusão errada de que a nossa correção "errou por −0,01" justamente onde ela acertou.

**O que a comparação com o L2A mostra, com todas as letras, é outra coisa: que a nossa correção é coerente com a física do problema e que o código faz o que deveria fazer.** Ela mostra isso de quatro formas, e nenhuma delas depende de os números coincidirem:

1. **Forma espectral.** O nosso ρw tem o formato que a água limpa de oceano aberto tem que ter: máximo no azul-verde, caindo até praticamente zero no vermelho e no infravermelho. O L2A não cai a zero em nenhuma banda.
2. **Teste cruzado nas bandas não usadas.** A correção estima o aerossol usando só o par NIR (B07 e B8A). As bandas B11 e B12 (1610 e 2190 nm) não entram nessa conta, e é ali que a água é mais inequivocamente preta. Se o método estiver coerente, elas têm que terminar em zero sozinhas — e terminam.
3. **Direção e magnitude da remoção.** A diferença contra o L2A é dominada por um deslocamento quase constante entre as duas soluções, não por desordem: o viés muda pouco de banda para banda, e nas bandas em que sabemos a resposta certa (as do SWIR) o deslocamento é exatamente o patamar do próprio L2A.
4. **Verificação do código em separado.** O teste sintético (seção 6.4) mostra que a implementação recupera exatamente o ρw e o α que colocamos, com erro abaixo de 1e-9. Esse teste não envolve o L2A em nada: ele responde "o código faz o que a fórmula diz?", e a resposta é sim.

Em resumo: o L2A entra como **referência de coerência e de ordem de grandeza**, e como terceira opinião independente sobre onde está o sinal da água na cena. A pergunta que respondemos com ele não é "chegamos no mesmo número?", mas "o nosso resultado é fisicamente possível, está na mesma ordem de grandeza de um produto oficial e varia no espaço junto com ele?".

### 3.4 Protocolo e seu caráter exploratório

Não há treinamento: o método é determinístico e baseado em regras físicas. Os parâmetros do pipeline (limiares da máscara, raio de abertura, raio de margem, limite de zênite solar, coluna de ozônio, par de bandas) foram fixados a partir da literatura e de inspeção visual, e o único valor estimado a partir da própria imagem é o α de cada cena.

**Declaramos a avaliação como exploratória.** As 8 cenas que avaliamos são as mesmas 8 em que olhamos os resultados durante o ajuste; não reservamos um subconjunto cego. Com 4 AOIs e 3 datas, separar duas AOIs para teste deixaria a avaliação com 4 cenas e sem cobertura de latitude alta, o que foi considerado pior. Portanto:

- os números da seção 7 descrevem o desempenho **neste conjunto**, e não uma taxa de acerto generalizável;
- não afirmamos que o pipeline generaliza para outras regiões, estações ou condições de aerossol;
- a única exceção é o teste sintético, que é independente dos dados e verifica a implementação.

A única semente aleatória do projeto está na figura de dispersão (`np.random.default_rng(0)`, 20.000 pixels sorteados por cena), fixada para a figura sair igual a cada execução.
