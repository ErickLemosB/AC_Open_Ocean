# Atmospheric Correction Open Ocean

Projeto longitudinal de Processamento Digital de Imagens (PDI) — etapas M1, M2 e M3.

**Proposta:** Correção atmosférica (AC) de imagens de sensoriamento remoto para áreas de oceano aberto

**Integrantes: Erick Lemos Barreto, Janine de Paula, Melissa Moreira de Oliveira**

**Link para apresentação M1:** https://youtu.be/p47_E4aDF2k

**Link para apresentação M2:** https://youtu.be/hud27jPzctY

**Link para apresentação M3:** (a preencher)

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [docs/relatorio_final.md](docs/relatorio_final.md) | **Relatório final da M3**: método, protocolo, baseline, ablação, resultados, análise de erros e instruções de reprodução |
| [docs/relatorio_M2.md](docs/relatorio_M2.md) | Relatório da M2: segmentação, morfologia e descrição de regiões |
| [docs/proposta.md](docs/proposta.md) | Proposta da M1 |
| [Tests_Outputs/](Tests_Outputs) | Saída de cada um dos 9 testes, com os prints da execução |
| [AI_Usage](AI_Usage) | Declaração de uso de IA generativa |

## Problema

Imagens de satélites ou imagens de sensoriamento remoto (SR) capturam, no topo da atmosfera (TOA), sinais provenientes da superfície, que se misturam com sinais introduzidos pela atmosfera (espalhamento e a absorção causados por aerossóis e gases) e essa mistura influencia o que se observa da TOA com o que realmente tem na superfície, ou base da atmosfera (BOA). Sobre áreas de oceano aberto, o problema do espalhamento e absorção é mais severo, e dificulta o estudo e quantificação dos dados observados, pois a radiância capturada pelo sensor tem cerca de 90% de origem da atmosfera, e não da água em si. Logo, para extrair informações mais confiáveis, é necessário fazer essa correção atmosférica.

**Contexto:** A AC se mostra como uma etapa obrigatória de pré-processamento de dados em praticamente toda pesquisa e análise de sensoriamento remoto, independentemente da área de concentração da aplicação final. No caso deste projeto, escolhemos como foco o **Oceano aberto**, a ideia inicial seria corpos oceânicos no geral, porem tanto pelo tempo, quanto pela complexidade do problema, devido a algumas dificuldades encontradas para se utilizar apenas de um método para todos os corpos de água, como por exemplo áreas costeiras (que se demonstraram as mais desafiadoras por ter muita influência de outros elementos), decidimos diminuir os escopo do projeto apenas para Oceano aberto.

**A correção da reflectância de água apoia um conjunto de aplicações, dentre elas:**

1. Detecção de manchas de oléo e derramamentos.
2. Rastreamento de resíduos plásticos e outros detritos flutuantes.
3. Alertas precoce de floração de algas nocivas.
4. Suporte a gestão da pesca e mapear habitats marinhos.

Dentre outros. O monitoramento da "cor do oceano" é apenas um deles. Essas aplicações são motivação do projeto e não objetivos dele.

## Objetivo

Desenvolver e avaliar um pipeline de correção atmosférica para imagens multiespectrais de satélite sobre águas oceânicas abertas, utilizando esse cenário como estudo de caso do problema geral de correção atmosférica em PDI, de modo a estimar a reflectância da água a partir de dados no topo da atmosfera e comparar os resultados com produtos oficiais de referência.

## Entradas e saídas

**Entrada:** uma cena Sentinel-2 **L1C** (reflectância de TOA) sobre oceano aberto, em GeoTIFF de 20 m, uma banda por arquivo, com dataMask.

**Saída final:** um GeoTIFF por cena em `images/results/correcao/`, com a **reflectância da água (ρw)** estimada banda por banda, georreferenciado na mesma grade da entrada, com `NaN` fora da água e o expoente de Ångström (α) usado guardado nos metadados do arquivo.

**Saídas intermediárias e de avaliação:**

| Arquivo | Conteúdo |
| --- | --- |
| `images/results/metricas_l2a.csv` | viés, RMSE, correlação e % de valores impossíveis, por cena e banda, contra o L2A |
| `images/results/experimentos.csv` | as 4 configurações (baselines, solução final e ablação) nas mesmas cenas e pixels |
| `images/results/validacao.csv` | α por cena e correlação azul × aerossol por configuração |
| `images/results/figuras/` | mapas por cena, dispersão contra o L2A, espectros, figura do experimento e os dois casos de falha |
| `images/input/angulos.csv` | os 4 ângulos de iluminação e visada de cada cena, vindos do STAC |

## Estágio atual

**Projeto concluído na M3.** O pipeline completo está implementado e avaliado: leitura, segmentação de água, geometria, correção de ozônio, Rayleigh e aerossol, saída em GeoTIFF, avaliação quantitativa contra o L2A, baseline, ablação e figuras.

**Resumo dos resultados** (média das 8 cenas avaliadas, mediana na água; detalhes em [docs/relatorio_final.md](docs/relatorio_final.md)):

| Configuração | B02 (490 nm) | B11 (1610 nm) | B12 (2190 nm) | ρw < 0 (B01–B03) | corr. azul × aerossol |
| --- | ---: | ---: | ---: | ---: | ---: |
| TOA crua (baseline 1) | 0,0998 | 0,0107 | 0,0081 | 0,0% | — |
| só Rayleigh (baseline 2) | 0,0369 | 0,0101 | 0,0079 | 0,0% | +0,806 |
| **par NIR (solução final)** | **0,0117** | **0,0003** | **−0,0004** | **10,3%** | **+0,251** |
| par SWIR (ablação) | 0,0055 | 0,0000 | 0,0000 | 45,2% | −0,509 |
| L2A (referência) | 0,0345 | 0,0100 | 0,0093 | — | — |

As bandas B11 e B12 não participam da estimativa de aerossol no par NIR e terminam em zero, que é o valor que a física exige sobre oceano aberto — é o principal teste de coerência do projeto. O L2A é usado como **referência de coerência e de ordem de grandeza, não como verdade de campo**; a seção 3.3 do relatório final explica por quê.

## Tecnologias

Python 3, com `numpy` para as operações sobre as matrizes das bandas, `rasterio` para ler e gravar os GeoTIFF georreferenciados, `scipy.ndimage` para a morfologia e os componentes conexos e `matplotlib` para as figuras. As dependências estão em [requirements.txt](requirements.txt). Todo o processamento é em CPU.

## Estrutura do repositório

```
src/
  leitura.py              leitura das cenas e dos pares L1C/L2A       (Testes 1 e 2)
  mascara.py              segmentação de nuvem, terra, margem e água  (Teste 4)
  geometria.py            ângulos de iluminação e visada via STAC     (Teste 5)
  correcao.py             ozônio, Rayleigh e pixel preto -> ρw        (Teste 6)
  avaliacao.py            métricas contra o L2A                       (Teste 7)
  experimentos.py         baseline, ablação e testes de validação     (Teste 8)
  figuras_resultados.py   todas as figuras do relatório               (Teste 9)
docs/                     proposta (M1), relatório M2 e relatório final (M3)
Tests_Outputs/            Test_1.md a Test_9.md, com a saída de cada teste
images/input/             o dataset: 4 AOIs x 3 datas x (L1C e L2A), e angulos.csv
images/results/           correção, métricas, experimentos e figuras
requirements.txt
AI_Usage
```

## Dados

**Base utilizada:** Sentinel-2 MSI, níveis L1C (TOA) e L2A (BOA), obtidos no Copernicus Data Space Ecosystem: https://browser.dataspace.copernicus.eu/

O dataset foi montado por nós: a seleção das AOIs, das datas, das bandas e da reamostragem é nossa. Os dados Sentinel são do programa Copernicus da União Europeia e da ESA, distribuídos gratuitamente. Os arquivos estão versionados em `images/input/`.

**Montagem:** 4 AOIs (Areas of Interest) de oceano aberto, em 3 datas diferentes do ano, nos níveis L1C e L2A — 12 pares de cena. As datas variadas servem para cobrir posições diferentes do Sol.

| AOI | Datas |
| --- | --- |
| AOI_1_Florianopolis | 20/01, 16/06 e 17/10 de 2026 |
| AOI_2_Canada | 04/01, 14/05 e 21/10 de 2026 |
| AOI_3_Norway | 23/01, 17/05 e 20/10 de 2026 |
| AOI_4_China | 11/01, 27/06 e 18/10 de 2026 |

Das 12 cenas, **8 entram na avaliação** e 4 são rejeitadas automaticamente pelo próprio pipeline: 3 por Sol baixo (zênite solar acima de 70°) e 1 por máscara de água insuficiente. Os dois casos de falha estão analisados na seção 8 do relatório final e têm figura própria.

**1. Formato dos dados:** As imagens baixadas do Copernicus vêm em formato TIFF, pois vêm com a reflectância física (0-1) já pronta, em duas camadas: a reflectância da banda e o dataMask.

**2. Resolução da imagem:** Resolução custom para 20m, onde vêm com a resolução por volta de 2100 x 1416 px (dependendo da seleção). Essa escolha se deve por que as bandas B8A, B11 e B12 são nativas de 20m, e são as bandas mais importantes para o projeto (NIR e SWIR).

**3. Dados de posição:** Sobre o sistema de coordenadas, é UTM da zona do tile escolhido, para facilitar alguns cálculos e entendimento, pois ela representa posições geográficas em metros.

**4. Bandas extraídas:**

| Banda            | λ (nm)          | Motivos/descrição                                                                    |
| ---------------- | --------------- | ------------------------------------------------------------------------------------ |
| B01              | 443             | Banda aerossol/costeira, essencial para cor do oceano e mais sensível à atmosfera    |
| B02, B03, B04    | 490 / 560 / 665 | Visível, onde está o sinal da água                                                   |
| B05              | 705             | Red-edge, útil para clorofila e floração de algas                                    |
| B06, B07         | 740 / 783       | B07 + B8A formam um par NIR                                                          |
| B08              | 842             | NIR largo, usado no NDWI da máscara de terra                                         |
| B8A              | 865             | NIR estreito, a banda clássica do black-pixel                                        |
| B11, B12         | 1610 / 2190     | Par SWIR. Sobre o oceano a água é de fato preta aqui; é a variante SWIR              |
| B10 (só L1C)     | 1375            | Cirrus, ótima para mascarar nuvens finas                                             |

**5. Ângulos:** além das bandas, cada cena precisa de 4 ângulos, usados na correção de Rayleigh. Eles são consultados na API STAC do Copernicus pelo `src/geometria.py` e ficam salvos em `images/input/angulos.csv`, para o projeto rodar offline depois da primeira execução.

**5.1 Ângulo zenital solar**: Ângulo entre a direção do Sol e a vertical local

<img width="300" height="250" alt="image" src="https://github.com/user-attachments/assets/861bec02-e290-44ab-920a-1e00e20d87d8" />

**5.2 Ângulo azimutal solar**: Indica a direção horizontal de onde vem a luz solar

<img width="300" height="250" alt="image" src="https://github.com/user-attachments/assets/2ab15f99-16e2-400b-8dfe-45a72be2684f" />

**5.3 Ângulo zenital médio de observação**: Representa o ângulo médio entre a direção de observação do sensor e a vertical local.

<img width="300" height="250" alt="image" src="https://github.com/user-attachments/assets/2636808d-9c38-4a19-8b3d-3510698ad885" />

**5.4 Ângulo azimutal médio de observação**: Indica a direção horizontal média para a qual o sensor está apontado

<img width="300" height="250" alt="image" src="https://github.com/user-attachments/assets/f20ec394-a658-4579-9232-d4ab6f066207" />

## Instalação

```
git clone https://github.com/ErickLemosB/AC_Open_Ocean.git
cd AC_Open_Ocean
pip install -r requirements.txt
```

O dataset já está versionado no repositório, então não há download de dados a fazer. A única etapa que precisaria de internet é a primeira execução do `geometria.py`, que consulta a API STAC do Copernicus (acesso público, sem login) — e os ângulos já vêm salvos em `images/input/angulos.csv`, então nem isso é necessário para reproduzir os resultados.

## Execução

O teste de cada módulo fica no bloco `__main__` dele e é comentado depois de rodar, para o import não disparar execução. Para rodar, descomente o bloco do módulo desejado.

**Pipeline completo**, de dentro de `src/` e nesta ordem:

```
cd src
python geometria.py           # Teste 5 — ângulos das 12 cenas (precisa de internet na primeira vez)
python correcao.py            # Teste 6 — corrige as 8 cenas e grava os GeoTIFF de ρw
python avaliacao.py           # Teste 7 — gera metricas_l2a.csv
python experimentos.py        # Teste 8 — gera experimentos.csv e validacao.csv
python figuras_resultados.py  # Teste 9 — gera todas as figuras
```

A ordem importa: o `avaliacao.py` lê os GeoTIFF gravados pelo `correcao.py`, e o `figuras_resultados.py` lê os CSV gerados pelo `experimentos.py`.

**Um exemplo rápido**, sem rodar o conjunto todo — a máscara de uma cena só:

```
cd src
python mascara.py             # Teste 4 — Florianópolis 16/06, com e sem abertura morfológica
```

## Resultados

As saídas estão em `images/results/`, e a discussão completa, com as tabelas consolidadas, os exemplos de sucesso e os dois casos de falha, está em [docs/relatorio_final.md](docs/relatorio_final.md).

| Figura | O que mostra |
| --- | --- |
| [experimentos_baseline_ablacao.png](images/results/figuras/experimentos_baseline_ablacao.png) | baseline, solução final e ablação lado a lado |
| [espectros_por_cena.png](images/results/figuras/espectros_por_cena.png) | espectro mediano de cada cena, nossa correção contra o L2A |
| [dispersao_nosso_x_l2a.png](images/results/figuras/dispersao_nosso_x_l2a.png) | nosso ρw contra o L2A, pixel a pixel, com a linha 1:1 |
| `mapa_*.png` | por cena: cor verdadeira, nosso ρw em B02 e o B02 do L2A nos mesmos pixels |
| [falha_sol_baixo.png](images/results/figuras/falha_sol_baixo.png) | falha 1: com Sol baixo o Rayleigh calculado passa da TOA medida |
| [falha_mascara_AOI_4_China_2026_06_27.png](images/results/figuras/falha_mascara_AOI_4_China_2026_06_27.png) | falha 2: provável reflexo do sol confundido com nuvem pela máscara |

## Testes

| Teste | Módulo | O que verifica |
| --- | --- | --- |
| [1](Tests_Outputs/Test_1.md) | `leitura.py` | leitura de um par, formato e faixa de valores por banda |
| [2](Tests_Outputs/Test_2.md) | `leitura.py` | os 12 pares têm mesmo shape e mesmo dataMask |
| [3](Tests_Outputs/Test_3.md) | cor verdadeira | composição RGB conferida contra o navegador Copernicus |
| [4](Tests_Outputs/Test_4.md) | `mascara.py` | máscara de nuvem, terra, margem e água, com abertura de raio 0 e 1 |
| [5](Tests_Outputs/Test_5.md) | `geometria.py` | os 4 ângulos das 12 cenas vindos do STAC |
| [6](Tests_Outputs/Test_6.md) | `correcao.py` | Rayleigh e Fresnel contra valores da literatura; Rayleigh < TOA; releitura do GeoTIFF |
| [7](Tests_Outputs/Test_7.md) | `avaliacao.py` | métricas num caso de resposta conhecida e métricas reais por banda |
| [8](Tests_Outputs/Test_8.md) | `experimentos.py` | teste sintético com ρw e α conhecidos; as 4 configurações |
| [9](Tests_Outputs/Test_9.md) | `figuras_resultados.py` | geração das 13 figuras de resultado e de falha |

## Fontes e uso de IA

As referências bibliográficas, as fontes de dados e as condições de uso estão na seção 12 do [relatório final](docs/relatorio_final.md). A declaração de uso de IA generativa está em [AI_Usage](AI_Usage) e na seção 11 do relatório final.

Exemplo de correção atmosférica em terra/região costeira: <img width="900" height="748" alt="Correccion-atmosférica-de-imágenes-Sentinel-2" src="https://github.com/user-attachments/assets/70372420-6f6b-41da-ad25-7242b311c70a" />

GIS & BEERS. Lo deberías saber sobre las imágenes Sentinel-2. [S. l.], [s. d.]. Disponível em: https://www.gisandbeers.com/lo-deberias-saber-imagenes-sentinel-2/. Acesso em: 31 ago. 2026.
