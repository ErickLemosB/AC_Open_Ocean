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
