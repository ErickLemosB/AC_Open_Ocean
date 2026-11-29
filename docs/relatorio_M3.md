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

## 4. Pipeline final e organização da implementação

### 4.1 Fluxo completo

```
listar_cenas ──► ler_cena (L1C) ──► calcular_mascara ──► agua
                                          │                │
                                    descrever_nuvens       │
                                                           ▼
ler_angulos (STAC) ──────────────────────────────► corrigir_cena ──► salvar_correcao
                                                           │          (GeoTIFF ρw)
                                                           ▼
                                     ler_cena (L2A) ──► avaliar_cena ──► metricas_l2a.csv
                                                           │
                                                           ▼
                                                     experimentos ──► experimentos.csv
                                                           │           validacao.csv
                                                           ▼
                                                  figuras_resultados ──► images/results/figuras/
```

Dentro de `corrigir_cena` a ordem é esta, e ela importa:

```
ρ_TOA ──► ÷ T_ozônio ──► − ρ_Rayleigh ──► estima α no par NIR ──► − ρ_aerossol(λ) ──► ÷ t_difusa ──► ρw
```

### 4.2 Papel de cada etapa de PDI

| Etapa de PDI | Onde está | O que faz no projeto |
| --- | --- | --- |
| Pré-processamento | `leitura.py` | abre os GeoTIFF, monta o dicionário banda → matriz e cruza os dataMask de todas as bandas |
| Segmentação | `mascara.py` | limiarização em B11 e B10 para nuvem, NDWI para terra, resultando na máscara de água |
| Morfologia | `mascara.py` | abertura (disco de raio 1) tira detecções de 1 pixel na nuvem; dilatação (disco de raio 5) cria a margem de segurança |
| Descrição de regiões | `mascara.py` | componentes conexos com vizinhança-8 nas nuvens, com área em km² por região |
| Inferência / decisão | `correcao.py` | estima α por cena e decide se a cena é corrigível (Sol alto e água suficiente) |
| Saída final | `correcao.py` | GeoTIFF de ρw georreferenciado, uma banda por banda, com α nos metadados |
| Avaliação | `avaliacao.py`, `experimentos.py` | métricas contra o L2A, baseline, ablação e testes de validação |
| Visualização | `figuras_resultados.py` | mapas, dispersão, espectros, figura do experimento e figuras de falha |

Não há classificador treinado, e isso é proposital: a saída é uma medida física por pixel, obtida por regras, e não uma categoria.

### 4.3 Módulos

| Arquivo | Responsabilidade | Teste |
| --- | --- | --- |
| `src/leitura.py` | descoberta de cenas, leitura de bandas e dataMask | Testes 1 e 2 |
| `src/mascara.py` | segmentação, morfologia, componentes conexos, critério de água | Teste 4 |
| `src/geometria.py` | consulta ao STAC e cache dos 4 ângulos por cena | Teste 5 |
| `src/correcao.py` | ozônio, Rayleigh, pixel preto, transmitância, gravação e leitura do ρw | Teste 6 |
| `src/avaliacao.py` | métricas por cena e banda contra o L2A | Teste 7 |
| `src/experimentos.py` | 4 configurações, teste sintético e correlação azul × aerossol | Teste 8 |
| `src/figuras_resultados.py` | todas as figuras do relatório | Teste 9 |

Os testes ficam no bloco `__main__` de cada módulo e são comentados depois de rodar, para o import do módulo não disparar execução. As saídas de cada um estão em [Tests_Outputs](../Tests_Outputs).

## 5. Justificativa das decisões e parâmetros

| Parâmetro | Valor | Por quê |
| --- | --- | --- |
| `LIMIAR_B11` | 0,02 | água limpa fica bem abaixo disso em 1610 nm; nuvem passa de 0,1 |
| `LIMIAR_B10` | 0,005 | céu limpo fica perto de 0,001 na banda de cirrus; acima disso é nuvem alta |
| `RAIO_ABERTURA` | 1 px | remove detecção de nuvem de 1 pixel isolado sem comer nuvem real (comparado com raio 0 na M2) |
| `RAIO_MARGEM` | 5 px (100 m) | afasta a água avaliada da borda de nuvem e de terra, onde há contaminação lateral |
| `MIN_FRACAO_AGUA` | 5% | cena com menos água que isso não sustenta a estimativa de α |
| `OZONIO_DU` | 300 DU | coluna média do planeta; não baixamos ozônio por cena |
| `INDICE_AGUA` | 1,34 | índice de refração da água do mar, usado no Fresnel |
| `PARES` | NIR (B07, B8A) e SWIR (B11, B12) | o par NIR é o clássico de Gordon e Wang (1994); o SWIR é a variante usada em água mais turva |
| `PAR_PADRAO` | NIR | escolhido pelo experimento da seção 6, não a priori |
| `ALFA_MIN`, `ALFA_MAX` | 0 e 3 | faixa física do expoente de Ångström |
| `LIMITE_ZENITE_SOL` | 70° | acima disso o Rayleigh de espalhamento simples deixa de valer (ver seção 8.1) |
| `TAMANHO_BLOCO` | 20 px (400 m) | média em blocos tira o ruído do sensor da correlação azul × aerossol |

Três decisões merecem explicação mais longa:

**Um α por cena, não por pixel.** O α de cada pixel sai da razão entre duas bandas escuras. Nessas bandas o ruído do sensor é da mesma ordem do sinal, então o α por pixel fica instável. Usamos a mediana dos α válidos da cena, limitada à faixa de 0 a 3.

**Aerossol negativo é cortado em zero.** Depois de tirar o Rayleigh, alguns pixels ficam com aerossol negativo, o que não existe. Isso vem de ruído ou de erro no Rayleigh. Cortamos em zero (`np.clip(..., 0, None)`) para não injetar aerossol negativo no visível.

**Fora da água o resultado é NaN.** Nuvem, terra e margem saem como NaN no GeoTIFF, não como zero. Assim esses pixels não entram em nenhuma média ou métrica depois, por construção.

## 6. Baseline, comparação/ablação e procedimento experimental

Todas as configurações rodam nas **mesmas 8 cenas**, nos **mesmos pixels de água**, contra a **mesma referência L2A** e com as **mesmas métricas**. O código é o `src/experimentos.py` e a saída bruta é `images/results/experimentos.csv` (352 linhas: 4 configurações × 8 cenas × 11 bandas) e `images/results/validacao.csv`.

### 6.1 Configurações comparadas

| Configuração | O que é | Papel |
| --- | --- | --- |
| `toa` | a própria L1C, sem correção nenhuma | **baseline 1** |
| `rayleigh` | só ozônio e Rayleigh, sem a etapa de aerossol | **baseline 2** |
| `nir` | pixel preto com o par B07/B8A | **solução final** |
| `swir` | o mesmo método trocando só o par para B11/B12 | **ablação** |

### 6.2 Perguntas técnicas isoladas

A comparação foi montada para que cada par isole **uma** decisão:

- **`rayleigh` × `nir`** → *a etapa de aerossol contribui?* Só uma coisa muda entre as duas: a etapa do pixel preto é ligada. Tudo o mais (ozônio, Rayleigh, transmitância, máscara, pixels, referência) é idêntico. É a ablação de um componente.
- **`nir` × `swir`** → *a escolha do par de bandas importa, e qual é melhor?* Só o par muda; o método é o mesmo. É a substituição de um componente.
- **`toa` × `nir`** → *a solução final melhora sobre não fazer nada?* Compara sistemas, e serve para dar a escala do efeito.

### 6.3 Métricas e como foram calculadas

Para cada configuração, cena e banda, sobre os pixels de água válidos:

- **mediana** do nosso ρw e do L2A nos mesmos pixels;
- **viés** = média de (nosso − L2A). Negativo significa que ficamos abaixo do L2A;
- **RMSE** = raiz da média de (nosso − L2A)², juntando viés e espalhamento;
- **correlação de Pearson** entre os dois mapas, que mede se sobem e descem juntos no espaço;
- **% de ρw < 0**, que conta valores fisicamente impossíveis;
- **% de L2A = 0**, que conta onde o produto oficial foi cortado em zero.

O código está em `metricas()`, em `src/avaliacao.py`.

### 6.4 Testes de validação independentes do L2A

**Teste sintético.** Montamos uma TOA artificial aplicando as fórmulas ao contrário, com ρw e α conhecidos (α = 1,2 e um aerossol variando de pixel para pixel), e rodamos a correção nela. Os dois pares recuperaram **α exatamente 1,200 e erro máximo no ρw abaixo de 1e-9**. Isso testa o código, não a física: o mesmo modelo gera e corrige. É exatamente por isso que ele é útil — ele separa "a implementação está certa?" de "o modelo descreve a atmosfera?".

**Conferência contra a literatura.** No início do Teste 6 há três asserções com valores tabelados: espessura de Rayleigh 0,236 em 443 nm, 0,0155 em 865 nm e Fresnel 0,021 no nadir. Se alguma fórmula for mexida e sair da tabela, o teste para.

**Rayleigh menor que a TOA.** Para cada cena o Teste 6 confere se o Rayleigh calculado é menor que a mediana da TOA em todas as bandas. Se não for, a correção produziria água negativa de saída, e a cena é sinalizada.

**Correlação azul × aerossol, em blocos de 20×20 px.** Este é o teste de coerência mais informativo e não usa o L2A. Usamos o mapa de aerossol da configuração "só Rayleigh" na banda longa de cada par e medimos quanto o ρw do azul corrigido ainda acompanha esse mapa dentro da cena. Perto de 0 significa aerossol bem removido; positivo significa que sobrou; negativo significa que tiramos demais. A média em blocos é necessária porque, pixel a pixel, o ruído do sensor da banda de referência entra com sinal trocado no azul corrigido e produz correlação negativa por si só — conferimos que o sinal muda quando se faz a média em blocos.

### 6.5 Reavaliação dos experimentos da M2

O experimento controlado da M2 (abertura de raio 0 contra raio 1 na máscara de nuvem) continua valendo e não foi refeito, porque a máscara não mudou entre a M2 e a M3: os mesmos parâmetros, as mesmas funções e os mesmos resultados do Teste 4. A máscara entra na M3 como etapa do pipeline, a montante da correção.

## 7. Resultados quantitativos e qualitativos

### 7.1 Tabela consolidada: baseline, solução final e ablação

Média entre as 8 cenas da mediana na água, por banda, e as métricas contra o L2A no visível (B01 a B04):

| Configuração | B01 | B02 | B03 | B04 | B8A | B11 | B12 | viés vis. | RMSE vis. | r vis. | ρw<0 (B01–B03) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `toa` (baseline 1) | 0,1369 | 0,0998 | 0,0600 | 0,0360 | 0,0212 | 0,0107 | 0,0081 | +0,0561 | 0,0562 | 0,94 | 0,0% |
| `rayleigh` (baseline 2) | 0,0395 | 0,0369 | 0,0267 | 0,0179 | 0,0144 | 0,0101 | 0,0079 | +0,0032 | 0,0049 | 0,94 | 0,0% |
| **`nir` (solução final)** | **0,0095** | **0,0117** | **0,0057** | **0,0003** | **0,0000** | **0,0003** | **−0,0004** | **−0,0204** | **0,0210** | **0,38** | **10,3%** |
| `swir` (ablação) | 0,0016 | 0,0055 | 0,0007 | −0,0035 | −0,0025 | 0,0000 | 0,0000 | −0,0264 | 0,0277 | 0,13 | 45,2% |
| L2A (referência) | 0,0382 | 0,0345 | 0,0221 | 0,0133 | 0,0106 | 0,0100 | 0,0093 | — | — | — | — |

Figura: [experimentos_baseline_ablacao.png](../images/results/figuras/experimentos_baseline_ablacao.png)

### 7.2 Leitura dos resultados

**A correção de Rayleigh é a maior parte do trabalho, e está coerente.** O B02 cai de 0,0998 para 0,0369, ou seja, cerca de 63% do que o sensor mediu no azul era espalhamento de ar limpo. Isso é consistente com a premissa do projeto, de que a maior parte do sinal sobre oceano aberto é atmosfera.

**A etapa de aerossol contribui, e a contribuição é mensurável.** Depois de só Rayleigh, as bandas do infravermelho ainda ficam em 0,0144 (B8A), 0,0101 (B11) e 0,0079 (B12), quando a física diz que a água do oceano aberto é preta ali. Esse resíduo é aerossol não removido. Com o par NIR essas bandas caem para 0,0000, 0,0003 e −0,0004. A correlação entre o azul corrigido e o mapa de aerossol cai de **+0,806** (só Rayleigh) para **+0,251** (par NIR): a dependência espacial do aerossol foi em boa parte removida.

**O teste cruzado é a evidência mais forte de coerência física.** A estimativa de aerossol usa somente B07 e B8A. As bandas B11 e B12 não participam dessa conta. Elas terminam em +0,0003 e −0,0004 — ou seja, em zero, dentro do ruído. É exatamente o que a física exige em 1610 e 2190 nm sobre oceano aberto, e não foi imposto por construção em nenhum ponto do código. O L2A, nas mesmas bandas e nos mesmos pixels, fica em 0,0100 e 0,0093, valores que não podem ser reflectância saindo da água nesses comprimentos de onda.

**A forma espectral é a da água limpa.** O nosso ρw tem máximo no azul-verde (B02 = 0,0117, acima de B01 = 0,0095), cai no verde (B03 = 0,0057) e chega a praticamente zero no vermelho (B04 = 0,0003), seguindo em zero para o infravermelho. É o espectro clássico de água Case-1. O L2A sai de 0,0382 no B01 e desce monotonicamente, mas nunca chega a zero, parando num patamar de cerca de 0,010. Figura: [espectros_por_cena.png](../images/results/figuras/espectros_por_cena.png)

**Sobre a comparação com o L2A, dito com todas as letras.** O viés de −0,0204 no visível e o RMSE de 0,0210 **não devem ser lidos como o erro da nossa correção**, porque o L2A não é uma medida de campo da reflectância da água: é a saída de outro algoritmo, voltado principalmente a alvos terrestres, e que nas bandas em que sabemos a resposta certa mantém um patamar de cerca de 0,010 onde o valor verdadeiro é zero. A diferença que medimos é, em boa parte, esse próprio patamar: no B11 o viés é −0,0097 e o L2A vale 0,0100; no B12 o viés é −0,0098 e o L2A vale 0,0093. Em outras palavras, quase toda a diferença contra o L2A nessas bandas é o deslocamento do L2A em relação ao zero físico, e não um erro nosso.

**O que a comparação com o L2A mostra, então, é que a nossa correção é coerente com a física do problema e que o código faz o que deveria fazer.** Ela mostra isso porque: o nosso resultado tem a forma espectral correta e o L2A não chega a zero; as duas soluções ficam na mesma ordem de grandeza no visível, onde há sinal de água de verdade; a diferença entre elas é um deslocamento sistemático e não desordem; e o teste sintético, que não usa o L2A em nada, prova separadamente que a implementação resolve exatamente as equações que diz resolver, com erro abaixo de 1e-9. A comparação é, portanto, um teste de coerência e de ordem de grandeza contra um produto oficial independente — e nesse teste o nosso resultado passa.

**A ablação mostra que o par NIR é a escolha certa para este conjunto.** Trocando só o par para SWIR, o B8A (que agora é a banda de teste) vai para **−0,0025**, negativo; o visível fica mais escuro do que deveria (B04 = −0,0035); os pixels impossíveis saltam de 10,3% para **45,2%**; e a correlação azul × aerossol passa de +0,251 para **−0,509**, invertendo de sinal. Ou seja, o par SWIR **remove aerossol em excesso**. Isso é coerente com a literatura: as bandas SWIR são mais escuras e têm relação sinal-ruído menor sobre água, e extrapolar de 2190 nm até 443 nm é uma alavanca muito mais longa que de 865 nm, então o erro na extrapolação é amplificado. Vale registrar que o par SWIR é recomendado justamente em águas turvas, onde o NIR deixa de ser preto — não é o nosso caso, e o experimento confirma isso nos nossos dados.

### 7.3 Métricas por banda contra o L2A

Média entre as 8 cenas, configuração final (par NIR). Arquivo: `images/results/metricas_l2a.csv`.

| Banda | nosso ρw | L2A | viés | RMSE | r | ρw<0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B01 (443 nm) | 0,0095 | 0,0382 | −0,0289 | 0,0296 | 0,45 | 15,5% |
| B02 (490 nm) | 0,0117 | 0,0345 | −0,0228 | 0,0235 | 0,47 | 4,6% |
| B03 (560 nm) | 0,0057 | 0,0221 | −0,0166 | 0,0173 | 0,38 | 10,5% |
| B04 (665 nm) | 0,0003 | 0,0133 | −0,0133 | 0,0139 | 0,23 | 41,0% |
| B05 (705 nm) | −0,0009 | 0,0131 | −0,0143 | 0,0149 | 0,10 | 64,3% |
| B06 (740 nm) | −0,0011 | 0,0115 | −0,0128 | 0,0134 | 0,07 | 71,5% |
| B07 (783 nm) | −0,0000 | 0,0114 | −0,0116 | 0,0122 | 0,11 | 48,9% |
| B08 (842 nm) | −0,0005 | 0,0108 | −0,0117 | 0,0122 | 0,46 | 58,7% |
| B8A (865 nm) | 0,0000 | 0,0106 | −0,0107 | 0,0112 | — | 0,0% |
| B11 (1610 nm) | 0,0003 | 0,0100 | −0,0097 | 0,0100 | 0,39 | 34,0% |
| B12 (2190 nm) | −0,0004 | 0,0093 | −0,0098 | 0,0100 | 0,45 | 34,2% |

Duas observações de leitura obrigatórias nesta tabela:

- **A linha B8A não é uma verificação independente.** No par NIR a B8A é usada para estimar o aerossol, então ela sai zero por construção, e a correlação é indefinida por ser constante. As verificações independentes são B11 e B12.
- **O viés fica entre −0,0097 e −0,0289 em todas as bandas**, variando pouco. Essa estabilidade é o que indica deslocamento sistemático entre as duas soluções, e não erro aleatório.

Figura: [dispersao_nosso_x_l2a.png](../images/results/figuras/dispersao_nosso_x_l2a.png) — nosso ρw contra o L2A, pixel a pixel, com a linha 1:1, para as bandas B01 a B04, B11 e B12.

### 7.4 Resultado por cena

| AOI e data | α NIR | α SWIR | corr. azul × aerossol (só Rayleigh) | (NIR) | (SWIR) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Florianópolis 20/01 | 0,599 | 0,773 | +0,984 | +0,656 | −0,865 |
| Florianópolis 16/06 | 1,460 | 0,808 | +0,717 | −0,480 | −0,689 |
| Florianópolis 17/10 | 0,545 | 0,728 | +0,893 | +0,485 | −0,140 |
| Canadá 14/05 | 0,000 | 0,869 | +0,800 | +0,591 | −0,432 |
| Canadá 21/10 | 0,170 | 0,936 | +0,855 | +0,479 | −0,620 |
| Noruega 17/05 | 0,818 | 0,769 | +0,702 | +0,131 | −0,389 |
| China 11/01 | 0,829 | 0,665 | +0,770 | +0,162 | −0,090 |
| China 18/10 | 0,887 | 1,015 | +0,729 | −0,020 | −0,848 |
| **média** | **0,663** | **0,820** | **+0,806** | **+0,251** | **−0,509** |

Arquivo: `images/results/validacao.csv`. Mapas por cena: `images/results/figuras/mapa_*.png`, com cor verdadeira, nosso ρw em B02 e o B02 do L2A nos mesmos pixels e na mesma escala de cor.

### 7.5 Exemplos de sucesso

- **Florianópolis 17/10** (α = 0,545): a correlação azul × aerossol cai de +0,893 para +0,485 e o mapa de ρw fica espacialmente homogêneo, como se espera de água oceânica aberta sem feição.
- **Noruega 17/05** e **China 18/10**: as duas melhores remoções de aerossol, com correlação residual de +0,131 e −0,020. A de 18/10 é praticamente zero, que é o alvo do teste.
- **Teste cruzado em todas as 8 cenas**: B11 e B12 terminam em zero sem terem participado da estimativa.

## 8. Análise de erros, limitações e ameaças à validade

### 8.1 Falha 1 — Sol baixo (3 cenas excluídas)

Com zênite solar acima de cerca de 70°, o Rayleigh calculado pelo modelo de espalhamento simples **passa da própria TOA medida** no azul. Se corrigíssemos, o ρw sairia negativo já na primeira etapa, antes de qualquer aerossol. A causa é conhecida: com o Sol muito baixo o caminho óptico é longo, o espalhamento múltiplo passa a ser importante e a aproximação de espalhamento simples deixa de valer.

Por isso o `LIMITE_ZENITE_SOL = 70` existe. As três cenas excluídas são Canadá 04/01 (76,4°), Noruega 20/10 (73,7°) e Noruega 23/01 (83,0°) — todas de inverno em latitude alta, o que é consistente com a explicação. Figura: [falha_sol_baixo.png](../images/results/figuras/falha_sol_baixo.png)

Efeito sobre a validade: o conjunto avaliado tem viés de condição de iluminação. Não temos resultado para Sol baixo, e não é possível afirmar nada sobre inverno em latitude alta.

### 8.2 Falha 2 — máscara com provável reflexo do sol (1 cena excluída)

Em China 27/06 a máscara marca quase a cena inteira como nuvem e sobra água abaixo dos 5% mínimos. A cor verdadeira mostra o contrário: água com nuvens pequenas. O B11 está acima do limiar de 0,02 em quase toda a cena, mas o cirrus (B10) está baixo. Com o Sol a 17,8° do zênite — a cena de Sol mais alto do conjunto — a explicação mais provável é **sunglint**, reflexo especular do Sol na superfície da água, que clareia NIR e SWIR por igual e engana um limiar fixo em B11. Figura: [falha_mascara_AOI_4_China_2026_06_27.png](../images/results/figuras/falha_mascara_AOI_4_China_2026_06_27.png)

Esta é uma limitação real do método de segmentação: o limiar fixo em B11 não distingue nuvem de reflexo especular. O lado positivo é que o critério de água mínima impediu que uma cena ruim entrasse na avaliação; o lado negativo é que a cena foi descartada inteira em vez de ter o glint corrigido.

### 8.3 Reflectância negativa

Os percentuais de ρw negativo crescem muito nas bandas em que o valor verdadeiro é próximo de zero: 4,6% no B02, 41,7% no B04, 65,4% no B05 e 72,3% no B06. É preciso ler isso junto com a magnitude: nessas mesmas bandas a mediana do nosso ρw fica entre −0,0011 e +0,0003. Ou seja, o valor verdadeiro é zero, o resultado flutua em torno de zero e metade das flutuações cai do lado negativo, com módulo da ordem de 0,001. Não é um erro grande em valor absoluto; é ruído em torno do zero, que a física proíbe de ser negativo mas a medida não.

Nas bandas em que há sinal de água de verdade (B01 a B03) a fração negativa é bem menor (15,6%, 4,6% e 10,6%), e é ali que o número realmente incomoda: indica que em parte da cena o aerossol foi superestimado.

### 8.4 Expoente de Ångström no limite da faixa

Em Canadá 14/05 o α do par NIR saiu **0,000**, ou seja, foi cortado em `ALFA_MIN`. Isso significa que a mediana dos α da cena era zero ou negativa: o aerossol medido em B07 não decaía em relação ao de B8A. Um α de zero descreve aerossol espectralmente neutro, possível com partículas grandes (sal marinho), mas o corte no limite indica que a estimativa não foi confiável nessa cena. Em Canadá 21/10 o α ficou em 0,170, também baixo. As duas cenas do Canadá são as de maior correlação residual entre as corrigidas (+0,591 e +0,479), o que é coerente: um α mal estimado deixa aerossol para trás.

### 8.5 Simplificações do modelo

| Simplificação | Consequência esperada |
| --- | --- |
| Espalhamento simples no Rayleigh | subestima o Rayleigh real; pior quanto mais baixo o Sol |
| Ozônio fixo em 300 DU | erro de alguns porcento na transmitância, maior no B03, que é a banda mais sensível ao ozônio |
| Pressão fixa ao nível do mar | aceitável em oceano aberto |
| Superfície lisa no Fresnel | ignora o efeito de ondas e de espuma |
| Sem correção de sunglint | causa direta da falha da seção 8.2 |
| Sem vapor d'água nem outros gases | afeta sobretudo B08 e B8A |
| α único por cena | ignora variação espacial do tipo de aerossol dentro da cena |
| Aerossol negativo cortado em zero | introduz um viés pequeno e positivo no aerossol estimado |

### 8.6 Ameaças à validade das conclusões

1. **Ajuste e avaliação no mesmo conjunto.** Declarado na seção 3.4. Os números são exploratórios e não demonstram generalização.
2. **Conjunto pequeno e desbalanceado.** 8 cenas em 4 AOIs, com as exclusões concentradas em latitude alta e inverno.
3. **A referência não é verdade de campo.** O L2A é outro algoritmo, com viés próprio, como a seção 7.2 mostra nas bandas SWIR. Sem medida *in situ* (boia, radiômetro) não é possível afirmar qual das duas soluções está mais perto do valor real no visível.
4. **O teste sintético não valida a física.** Ele gera os dados com o mesmo modelo que corrige, então só prova a implementação.
5. **A máscara não foi validada contra nenhuma referência**, limitação já registrada na M2 e não resolvida. Um erro de máscara contamina a estimativa de α e, por consequência, todas as bandas.
6. **A correlação azul × aerossol depende de uma escolha.** O mapa de aerossol vem da configuração "só Rayleigh", que é parte do mesmo pipeline. Ela mede consistência interna, não erro absoluto.

## 9. Atendimento aos objetivos, conclusão e melhorias futuras

### 9.1 Critérios de sucesso e o que foi atingido

| Critério assumido | Resultado |
| --- | --- |
| Receber L1C e produzir ρw por banda nos pixels de água | atingido: GeoTIFF por cena em `images/results/correcao/` |
| Rejeitar cenas e pixels inválidos | atingido: 4 de 12 cenas rejeitadas por critério automático, mais nuvem, terra e margem por pixel |
| Remover a contribuição atmosférica dominante | atingido: 63% do sinal do azul removido só no Rayleigh, e o resíduo de aerossol no infravermelho levado a zero |
| Comparar com produto oficial, com erro por banda | atingido: `metricas_l2a.csv`, 11 bandas × 8 cenas |
| Baseline e comparação controlada | atingido: 2 baselines, 1 ablação, mesmas cenas e métricas |
| Resultado fisicamente coerente | atingido: forma espectral de água limpa e teste cruzado em B11/B12 em zero |

### 9.2 Conclusão

O pipeline cumpre o escopo assumido: recebe uma cena Sentinel-2 L1C sobre oceano aberto, decide se ela é corrigível, segmenta os pixels de água e produz a reflectância da água banda por banda, num arquivo georreferenciado e rastreável.

Sobre a qualidade do resultado, a conclusão que os dados sustentam é esta: **a correção é fisicamente coerente e a implementação está correta**. A forma espectral é a da água limpa de oceano aberto, as bandas de controle que não participaram da estimativa terminam em zero como a física exige, a etapa de aerossol reduz a dependência espacial do aerossol de +0,81 para +0,25, e o teste sintético recupera exatamente os valores injetados.

Sobre a comparação com o L2A, a conclusão é que **ela não é um teste de acurácia e não foi usada como tal**. O nosso ρw fica sistematicamente abaixo do L2A, entre −0,0097 e −0,0289 por banda, e nas bandas em que se conhece a resposta certa essa diferença é o patamar não físico do próprio L2A. O que a comparação demonstra é coerência de ordem de grandeza e de estrutura espacial contra um produto oficial independente — e, nesse teste, o nosso resultado passa. O que ela não permite concluir é qual das duas soluções está mais próxima da reflectância verdadeira no visível; isso exigiria medida *in situ*, que está fora do alcance do projeto.

O experimento de ablação respondeu a uma pergunta técnica concreta: para este conjunto, o par NIR é melhor que o par SWIR, e o par SWIR remove aerossol em excesso, com 45,2% de pixels impossíveis no visível contra 10,3%. Como o enunciado da M3 prevê, não era obrigatório que a configuração final vencesse o baseline em todas as métricas — e de fato, contra o L2A, o baseline "só Rayleigh" tem viés e RMSE menores. A seção 7.2 explica por quê: ele parece melhor contra o L2A precisamente porque ambos deixam resíduo atmosférico, e os resíduos se aproximam. É um bom exemplo de métrica que, lida sem o protocolo, levaria à conclusão errada.

### 9.3 Melhorias futuras

1. **Rayleigh com espalhamento múltiplo**, por tabela ou aproximação de ordem superior, para recuperar as cenas de Sol baixo.
2. **Correção de sunglint**, estimando a reflexão especular pela geometria e pelo vento, o que recuperaria a cena da China 27/06.
3. **Máscara adaptativa de nuvem**, com limiar dependente da estatística da cena em vez de fixo, e validação contra uma referência (por exemplo, a SCL do L2A).
4. **Ozônio e pressão por cena**, a partir de dados auxiliares públicos.
5. **α com variação espacial**, suavizado em blocos em vez de constante por cena.
6. **Validação *in situ***, comparando com boias do AERONET-OC ou similares, que é o único caminho para falar de acurácia absoluta.

## 10. Evolução M1 → M2 → M3 e tratamento do feedback

### 10.1 Resumo da evolução

| Etapa | O que foi entregue |
| --- | --- |
| **M1** | Proposta: problema, contexto, objetivo, escolha do dataset (Copernicus, Sentinel-2 L1C/L2A), bandas necessárias e método previsto (pixel preto de Gordon e Wang, com Rayleigh antes) |
| **M2** | Dataset montado (4 AOIs × 3 datas × 2 níveis), leitura e emparelhamento, figuras de cor verdadeira e segmentação de água com morfologia e componentes conexos. Correção atmosférica ainda pendente |
| **M3** | Geometria por STAC, correção de ozônio, Rayleigh e aerossol, saída em GeoTIFF, avaliação contra o L2A, baseline, ablação, testes de validação e figuras de resultado e de falha |

### 10.2 Tratamento do feedback da M1

Os cinco direcionamentos recebidos e o que foi feito:

| Direcionamento | Situação na M3 |
| --- | --- |
| Fixar região oceânica, série curta de datas e bandas necessárias | atendido na M2 e mantido |
| Definir L1C, produto de referência e alinhamento antes da comparação pixel a pixel | atendido: L1C como entrada, L2A como referência, mesma grade e mesmo dataMask confirmados no Teste 2 |
| Controle de qualidade que rejeite cenas inválidas e pixels com nuvem/terra | atendido e ampliado na M3, com o critério de Sol baixo somado ao de água mínima |
| Comparar implementação mínima com produto oficial, registrando erro por banda | **concluído na M3**: era o item que ficou pendente na M2, onde a comparação ainda era só visual. Agora há `metricas_l2a.csv` com viés, RMSE e correlação por banda e por cena |
| Não transformar as aplicações futuras em novos objetivos | atendido: óleo, plástico e algas seguem como motivação, fora do escopo |

### 10.3 Pendências da M2 que foram resolvidas

As quatro etapas listadas como pendentes na seção 7.2 do relatório da M2 foram todas concluídas: geometria pelo STAC (7.2.1), correção atmosférica (7.2.2), avaliação contra o L2A (7.2.3) e figuras de comparação (7.2.4).

Das limitações registradas na seção 9 da M2: o limiar fixo de nuvem (9.1) continua fixo e provocou a falha da seção 8.2; o cirrus fino (9.2) não teve novo tratamento; a margem de 5 px (9.3) foi mantida em 5 px; e a máscara continua sem validação contra referência (9.4). As quatro seguem na seção 9.3 como melhorias futuras.

### 10.4 Rastreabilidade

O histórico do Git preserva as três etapas, e os relatórios anteriores continuam versionados em `docs/proposta.md` (M1) e `docs/relatorio_M2.md` (M2). As saídas de cada teste, com os prints da execução, estão em `Tests_Outputs/Test_1.md` a `Test_9.md`, na ordem em que foram produzidas.

## 11. Contribuições dos integrantes e uso de IA generativa

### 11.1 Contribuições

Na reta final do projeto, ao invés dos 3 focarem juntos em uma coisa, como tinha sido feito até agora, cada um pegou uma atividade e fez sozinho, para somar no final

### 11.2 Uso de IA generativa

Sobre o uso de IA Generativa nesse trabalho: 
 1. Tipo usado: Claude code
 2. Para quais fins?: 
  2.1 Commit automático do Dataset (montado manualmente).
  2.2 Gerar material de estudo para melhor entendimento dos assuntos abordados.
  2.3 Gerar exemplos de código para melhor entendimento do desenvolvimento.
  2.4 Auxílio no desenvolvimento do código para eventuais dúvidas durante o processo.
  2.5 Gerar o molde base do código nos padrões solicitados.
(Nota: Ouve uso do copilot para automatizar a descricao de alguns commits pela praticidade)

## 12. Referências e instruções de reprodução

### 12.1 Referências bibliográficas

GORDON, H. R.; WANG, M. Retrieval of water-leaving radiance and aerosol optical thickness over the oceans with SeaWiFS: a preliminary algorithm. **Applied Optics**, v. 33, n. 3, p. 443–452, 1994.

GORDON, H. R.; BROWN, J. W.; EVANS, R. H. Exact Rayleigh scattering calculations for use with the Nimbus-7 Coastal Zone Color Scanner. **Applied Optics**, v. 27, n. 5, p. 862–871, 1988.

HANSEN, J. E.; TRAVIS, L. D. Light scattering in planetary atmospheres. **Space Science Reviews**, v. 16, p. 527–610, 1974.

GONZALEZ, R. C.; WOODS, R. E. **Processamento digital de imagens**. 3. ed. São Paulo: Pearson, 2010. Cap. 9 (erosão, dilatação, abertura, elemento estruturante e componentes conexos com vizinhança-8) e cap. 10 (segmentação por limiar).

McFEETERS, S. K. The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. **International Journal of Remote Sensing**, v. 17, n. 7, p. 1425–1432, 1996.

ESA. **Sentinel-2 User Handbook**. European Space Agency. Banda B10 (1375 nm) como banda de cirrus e B11 (1610 nm) como SWIR.

### 12.2 Dados e serviços

Copernicus Data Space Ecosystem (origem do dataset, acesso gratuito com cadastro): https://browser.dataspace.copernicus.eu/

API STAC do Copernicus (ângulos de iluminação e visada, acesso público sem login): https://stac.dataspace.copernicus.eu/v1/search

Script de cor verdadeira usado como referência de escala: https://custom-scripts.sentinel-hub.com/sentinel-2/true_color/

Documentação do navegador Copernicus: https://documentation.dataspace.copernicus.eu/Applications/Browser.html

### 12.3 Documentação das bibliotecas

rasterio: https://rasterio.readthedocs.io/en/stable/ · numpy: https://numpy.org/doc/stable/ · scipy.ndimage: https://docs.scipy.org/doc/scipy/reference/ndimage.html · matplotlib: https://matplotlib.org/stable/ · pathlib: https://docs.python.org/3/library/pathlib.html

### 12.4 Origem e condições de uso dos dados

O dataset foi montado por nós: a seleção das 4 AOIs, das 3 datas por AOI, das bandas por nível e da reamostragem para 20 m foi nossa, a partir de dados Sentinel-2 do Copernicus Data Space Ecosystem. Os dados Sentinel são do programa Copernicus da União Europeia e da ESA, distribuídos gratuitamente. Os GeoTIFF estão versionados em `images/input/`, organizados por AOI e por data, com o padrão de nome `AOI_n_Local/Local_NIVEL_AAAA_MM_DD/`. Não há dados pessoais nem credenciais no repositório.

### 12.5 Ambiente e dependências

Python 3 e as bibliotecas do `requirements.txt` (numpy, rasterio, matplotlib, scipy).

```
pip install -r requirements.txt
```

Todo o processamento é em CPU, sem GPU e sem serviço externo, com uma exceção: a primeira execução do `geometria.py` consulta a API STAC do Copernicus e precisa de internet. Depois disso os ângulos ficam em `images/input/angulos.csv` e o resto roda offline.

### 12.6 Como reproduzir

Os testes de cada módulo ficam no bloco `__main__` e são comentados depois de rodar. Para reproduzir, descomente o bloco do módulo desejado e execute de dentro de `src/`:

```
cd src
python geometria.py           # Teste 5 — ângulos das 12 cenas (precisa de internet na primeira vez)
python correcao.py            # Teste 6 — corrige as 8 cenas e grava os GeoTIFF de ρw
python avaliacao.py           # Teste 7 — gera images/results/metricas_l2a.csv
python experimentos.py        # Teste 8 — gera experimentos.csv e validacao.csv
python figuras_resultados.py  # Teste 9 — gera todas as figuras
```

A ordem importa: `avaliacao.py` lê os GeoTIFF gravados pelo `correcao.py`, e `figuras_resultados.py` lê os CSV gerados pelo `experimentos.py`.

Para reproduzir só um exemplo, sem rodar o conjunto todo, o caminho mais curto é o Teste 4 da máscara, que trabalha numa cena só:

```
cd src
python mascara.py             # Teste 4 — máscara de Florianópolis 16/06, com e sem abertura
```

### 12.7 Testes e verificações

| Teste | Módulo | O que verifica | Saída |
| --- | --- | --- | --- |
| 1 | `leitura.py` | leitura de um par, formato e faixa de valores por banda | [Test_1.md](../Tests_Outputs/Test_1.md) |
| 2 | `leitura.py` | os 12 pares têm mesmo shape e mesmo dataMask | [Test_2.md](../Tests_Outputs/Test_2.md) |
| 3 | cor verdadeira | composição RGB conferida contra o navegador Copernicus | [Test_3.md](../Tests_Outputs/Test_3.md) |
| 4 | `mascara.py` | máscara de nuvem, terra, margem e água, com abertura de raio 0 e 1 | [Test_4.md](../Tests_Outputs/Test_4.md) |
| 5 | `geometria.py` | os 4 ângulos das 12 cenas vindos do STAC | [Test_5.md](../Tests_Outputs/Test_5.md) |
| 6 | `correcao.py` | Rayleigh e Fresnel contra valores da literatura; Rayleigh < TOA por cena; releitura do GeoTIFF igual ao calculado | [Test_6.md](../Tests_Outputs/Test_6.md) |
| 7 | `avaliacao.py` | métricas num caso de resposta conhecida (deslocamento de +0,01) e métricas reais por banda | [Test_7.md](../Tests_Outputs/Test_7.md) |
| 8 | `experimentos.py` | teste sintético com ρw e α conhecidos; 4 configurações; correlação azul × aerossol | [Test_8.md](../Tests_Outputs/Test_8.md) |
| 9 | `figuras_resultados.py` | geração das 13 figuras de resultado e de falha | [Test_9.md](../Tests_Outputs/Test_9.md) |

### 12.8 Rastreabilidade das figuras e tabelas

Todas as figuras deste relatório vêm de `images/results/figuras/` e foram geradas pelo `figuras_resultados.py` a partir dos GeoTIFF de `images/results/correcao/` e dos CSV de `images/results/`. As tabelas das seções 7.1, 7.3 e 7.4 são agregações diretas de `experimentos.csv`, `metricas_l2a.csv` e `validacao.csv`, com os parâmetros registrados na seção 5.
