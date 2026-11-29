import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, LogNorm
from matplotlib.patches import Patch

from correcao import COMPRIMENTO_ONDA, espessura_rayleigh, ler_correcao, reflectancia_rayleigh, sol_alto_suficiente
from experimentos import ARQUIVO_EXPERIMENTOS, ARQUIVO_VALIDACAO
from figuras import cor_verdadeira
from geometria import ler_angulos
from leitura import RAIZ, ler_cena, listar_cenas
from mascara import LIMIAR_B11, calcular_mascara

PASTA_FIGURAS = RAIZ / "images" / "results" / "figuras"

CORES = {"nir": "#2a78d6", "l2a": "#eb6834", "rayleigh": "#1baf7a", "toa": "#eda100", "swir": "#e87ba4"}
#uma cor fixa para cada configuração em todas as figuras.
MARCADORES = {"nir": "o", "l2a": "s", "rayleigh": "^", "toa": "D", "swir": "v"}
#e um marcador diferente por série, para ninguém depender só da cor.
NOMES = {"nir": "nossa correção (NIR)", "l2a": "L2A (Sen2Cor)", "rayleigh": "só Rayleigh (baseline)",
         "toa": "TOA crua (baseline)", "swir": "par SWIR (ablação)"}

RAMPA_AZUL = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]  #do claro (pouco) ao escuro (muito)
AZUIS = LinearSegmentedColormap.from_list("azuis", RAMPA_AZUL)
AZUIS.set_under("#d03b3b")  #ρw negativo (impossível na física) aparece em vermelho
AZUIS.set_bad("#d9d9d6")    #fora da água (nuvem, margem, sem dado) aparece em cinza
DENSIDADE = LinearSegmentedColormap.from_list("densidade", RAMPA_AZUL)
ESCALA_B02 = 0.05  #mesma escala de cor em todos os mapas, para dar para comparar as cenas entre si
CINZA_TEXTO = "#52514e"

BANDAS = list(COMPRIMENTO_ONDA)
NM = {nome: round(onda * 1000) for nome, onda in COMPRIMENTO_ONDA.items()}

plt.rcParams.update({
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb",
    "text.color": "#0b0b0b", "axes.labelcolor": CINZA_TEXTO, "xtick.color": CINZA_TEXTO, "ytick.color": CINZA_TEXTO,
    "axes.edgecolor": "#c3c2b7", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "font.size": 10, "axes.titlesize": 11, "lines.linewidth": 1.6, "lines.markersize": 5,
})
#grade e eixos discretos, para o dado aparecer mais que a moldura.


def rotulo(cena):
    ano, mes, dia = cena["data"].split("_")
    return f"{cena['aoi'].split('_')[2]} {dia}/{mes}/{ano}"


def salvar(fig, nome):
    PASTA_FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_FIGURAS / nome
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    print("figura salva em", caminho.relative_to(RAIZ))


def ler_csv(caminho):
    with open(caminho, newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def figura_mapa(cena):
    #cor verdadeira + ρw B02 nosso + B02 do L2A nos mesmos pixels, com a mesma escala de cor.
    bandas, tem_dado = ler_cena(cena["pasta_l1c"])
    l2a, _ = ler_cena(cena["pasta_l2a"])
    refl_agua, alfa = ler_correcao(cena)
    agua = np.isfinite(refl_agua["B02"])

    fig, eixos = plt.subplots(1, 3, figsize=(16, 4.6), layout="constrained")
    eixos[0].imshow(cor_verdadeira(bandas, tem_dado))
    eixos[0].set_title("TOA (L1C), cor verdadeira")
    for eixo, matriz, titulo in ((eixos[1], refl_agua["B02"], "ρw B02 (490 nm), nossa correção"),
                                 (eixos[2], np.where(agua, l2a["B02"], np.nan), "B02 do L2A, mesmos pixels")):
        imagem = eixo.imshow(matriz, cmap=AZUIS, vmin=0, vmax=ESCALA_B02, interpolation="nearest")
        eixo.set_title(titulo)
    fig.colorbar(imagem, ax=eixos[1:], extend="both", shrink=0.9, label="reflectância")
    for eixo in eixos:
        eixo.axis("off")
    fig.suptitle(f"{rotulo(cena)}   (α = {alfa:.2f};  vermelho: ρw < 0;  cinza: fora da água)")
    salvar(fig, f"mapa_{cena['aoi']}_{cena['data']}.png")


def figura_dispersao(cenas, bandas_figura=("B01", "B02", "B03", "B04", "B11", "B12"), por_cena=20000):
    #nosso ρw contra o L2A, pixel a pixel, juntando as cenas. Cor = quantos pixels caem em cada ponto.
    #a B8A fica de fora: no par NIR ela é zero por construção. B11 e B12 são o teste cruzado (água preta).
    sorteio = np.random.default_rng(0)  #semente fixa: a amostra (e a figura) sai igual toda vez
    pontos = {nome: ([], []) for nome in bandas_figura}
    for cena in cenas:
        refl_agua, _ = ler_correcao(cena)
        l2a, dado_l2a = ler_cena(cena["pasta_l2a"])
        validos = np.flatnonzero(np.isfinite(refl_agua["B01"]) & dado_l2a)
        escolhidos = sorteio.choice(validos, size=min(por_cena, validos.size), replace=False)
        for nome in bandas_figura:
            pontos[nome][0].append(l2a[nome].ravel()[escolhidos])
            pontos[nome][1].append(refl_agua[nome].ravel()[escolhidos])

    fig, eixos = plt.subplots(2, 3, figsize=(13, 8.4), layout="constrained")
    for eixo, nome in zip(eixos.ravel(), bandas_figura):
        x, y = np.concatenate(pontos[nome][0]), np.concatenate(pontos[nome][1])
        baixo = min(np.percentile(y, 0.5), 0)
        alto = np.percentile(np.concatenate([x, y]), 99.5)  #corta os 0,5% mais extremos para a escala não esticar
        eixo.hist2d(x, y, bins=120, range=[[baixo, alto], [baixo, alto]], cmap=DENSIDADE, norm=LogNorm(), cmin=1)
        eixo.plot([baixo, alto], [baixo, alto], "--", color=CINZA_TEXTO, linewidth=1)
        eixo.axhline(0, color="#c3c2b7", linewidth=0.8)
        ponto = baixo + 0.85 * (alto - baixo)
        eixo.annotate("1:1", (ponto, ponto), xytext=(6, -6), textcoords="offset points", ha="left", va="top",
                      color=CINZA_TEXTO)  #abaixo e à direita da linha, para não ficar em cima dela
        eixo.text(0.03, 0.97, f"viés {np.mean(y - x):+.4f}\nr {np.corrcoef(x, y)[0, 1]:.2f}",
                  transform=eixo.transAxes, va="top")
        eixo.set_title(f"{nome} ({NM[nome]} nm)")
        eixo.set_xlabel("L2A (Sen2Cor)")
        eixo.set_ylabel("nossa correção (ρw)")
    fig.suptitle(f"Nossa correção x L2A, pixels de água das {len(cenas)} cenas ({por_cena} pixels sorteados por cena)")
    salvar(fig, "dispersao_nosso_x_l2a.png")


def figura_espectros(linhas):
    #mediana de cada banda, por cena: nossa correção e L2A. A água limpa tem que ir a ~0 do B05 em diante.
    cenas = list(dict.fromkeys((l["aoi"], l["data"]) for l in linhas))
    fig, eixos = plt.subplots(2, 4, figsize=(15, 7), sharey=True, layout="constrained")
    for eixo, (aoi, data) in zip(eixos.ravel(), cenas):
        da_cena = {l["banda"]: l for l in linhas if l["config"] == "nir" and l["aoi"] == aoi and l["data"] == data}
        for chave, config in (("mediana_nosso", "nir"), ("mediana_l2a", "l2a")):
            eixo.plot(range(len(BANDAS)), [float(da_cena[b][chave]) for b in BANDAS], color=CORES[config],
                      marker=MARCADORES[config], label=NOMES[config])
        eixo.axhline(0, color=CINZA_TEXTO, linewidth=0.8)
        eixo.set_xticks(range(len(BANDAS)), BANDAS, rotation=90)
        eixo.set_title(rotulo({"aoi": aoi, "data": data}))
    for eixo in eixos[:, 0]:
        eixo.set_ylabel("reflectância (mediana na água)")
    eixos[0, 0].legend(loc="upper right")
    fig.suptitle("Espectro mediano por cena: nossa correção x L2A")
    salvar(fig, "espectros_por_cena.png")


def figura_experimentos(linhas, validacao):
    #baseline e ablação lado a lado: (a) espectro médio, (b) % de ρw negativo, (c) correlação azul x aerossol.
    fig, eixos = plt.subplots(1, 3, figsize=(16, 4.8), layout="constrained", gridspec_kw={"width_ratios": [1.6, 1, 1]})

    eixo = eixos[0]
    finais = {}
    for config in ("rayleigh", "swir", "nir", "l2a"):
        chave, fonte = ("mediana_l2a", "nir") if config == "l2a" else ("mediana_nosso", config)
        medias = [np.mean([float(l[chave]) for l in linhas if l["config"] == fonte and l["banda"] == b]) for b in BANDAS]
        eixo.plot(range(len(BANDAS)), medias, color=CORES[config], marker=MARCADORES[config], label=NOMES[config])
        finais[config] = medias[-1]
    #nome no fim de cada linha; NIR e SWIR terminam quase no mesmo ponto, então afastamos os nomes na vertical.
    anterior = -np.inf
    for config, valor in sorted(finais.items(), key=lambda item: item[1]):
        altura = max(valor, anterior + 0.0025)
        eixo.annotate(NOMES[config], (len(BANDAS) - 1, valor), xytext=(len(BANDAS) - 0.6, altura),
                      va="center", color=CINZA_TEXTO, fontsize=9)
        anterior = altura
    eixo.plot([-0.5, len(BANDAS) - 0.5], [0, 0], color=CINZA_TEXTO, linewidth=0.8)  #linha do zero só sob os dados, não sob os nomes
    eixo.set_xticks(range(len(BANDAS)), BANDAS, rotation=90)
    eixo.set_xlim(-0.5, len(BANDAS) + 2.5)  #espaço para os nomes no fim das linhas
    eixo.set_ylabel("reflectância (média das medianas)")
    eixo.set_title("(a) espectro médio das 8 cenas\n(a TOA crua fica fora da escala: B02 ≈ 0,10)", fontsize=10)
    eixo.legend(loc="upper center", fontsize=9)

    eixo = eixos[1]
    configs = ["toa", "rayleigh", "nir", "swir"]
    negativos = [np.mean([float(l["negativos_nosso_pct"]) for l in linhas
                          if l["config"] == c and l["banda"] in ("B01", "B02", "B03")]) for c in configs]
    barras = eixo.bar(range(len(configs)), negativos, width=0.6, color=[CORES[c] for c in configs])
    eixo.bar_label(barras, fmt="%.1f%%", padding=2)
    eixo.set_xticks(range(len(configs)), [NOMES[c] for c in configs], rotation=20, ha="right")
    eixo.set_ylabel("% de pixels com ρw < 0 (B01 a B03)")
    eixo.set_title("(b) valores impossíveis no azul e verde", fontsize=10)

    eixo = eixos[2]
    configs = ["rayleigh", "nir", "swir"]
    for posicao, config in enumerate(configs):
        valores = [float(v[f"corr_azul_aerossol_{config}"]) for v in validacao]
        eixo.bar(posicao, np.mean(valores), width=0.6, color=CORES[config], alpha=0.35)
        eixo.scatter(posicao + np.linspace(-0.15, 0.15, len(valores)), valores, color=CORES[config],
                     marker=MARCADORES[config], s=40, edgecolor="#fcfcfb", linewidth=1, zorder=3)
    eixo.axhline(0, color=CINZA_TEXTO, linewidth=0.8)
    eixo.set_ylim(-1, 1)
    eixo.set_xticks(range(len(configs)), [NOMES[c] for c in configs], rotation=20, ha="right")
    eixo.set_ylabel("correlação (barra = média; pontos = cenas)")
    eixo.set_title("(c) correlação ρw B02 x aerossol (blocos 20x20)\n0 = removido; > 0 sobrou; < 0 tirou demais", fontsize=10)
    salvar(fig, "experimentos_baseline_ablacao.png")


def figura_sol_baixo(cenas, todos_angulos):
    #falha 1: com o Sol baixo o Rayleigh calculado (espalhamento simples) passa da própria TOA no azul.
    fig, eixos = plt.subplots(1, len(cenas), figsize=(5 * len(cenas), 4.2), sharey=True, layout="constrained")
    visiveis_nir = BANDAS[:9]  #até a B8A; no SWIR os dois ficam perto de zero e não mostram nada
    for eixo, cena in zip(np.atleast_1d(eixos), cenas):
        angulos = todos_angulos[(cena["aoi"], cena["data"])]
        bandas, tem_dado = ler_cena(cena["pasta_l1c"])
        agua = calcular_mascara(bandas, tem_dado)["agua"]
        toa = [np.median(bandas[b][agua]) for b in visiveis_nir]
        rayleigh = [reflectancia_rayleigh(espessura_rayleigh(COMPRIMENTO_ONDA[b]), angulos) for b in visiveis_nir]
        eixo.plot(range(len(visiveis_nir)), toa, color=CORES["toa"], marker=MARCADORES["toa"], label="TOA medida (mediana na água)")
        eixo.plot(range(len(visiveis_nir)), rayleigh, color=CORES["rayleigh"], marker=MARCADORES["rayleigh"],
                  label="Rayleigh calculado")
        eixo.set_xticks(range(len(visiveis_nir)), visiveis_nir, rotation=90)
        eixo.set_title(f"{rotulo(cena)}, zênite solar {angulos['zenite_sol']:.0f}°")
    np.atleast_1d(eixos)[0].set_ylabel("reflectância")
    np.atleast_1d(eixos)[0].legend()
    fig.suptitle("Falha com Sol baixo: o Rayleigh calculado passa da TOA, então ρw sairia negativo (cenas excluídas)")
    salvar(fig, "falha_sol_baixo.png")


def figura_falha_mascara(cena, angulos):
    #falha 2: a máscara marca quase a cena toda como nuvem, mas a cor verdadeira mostra água com nuvens pequenas.
    #o B11 fica acima do limite na água toda e o cirrus (B10) está baixo: com o Sol a 18° do zênite, o mais provável
    #é reflexo do sol na água (sunglint), que clareia o NIR/SWIR por igual e engana o limiar do B11.
    bandas, tem_dado = ler_cena(cena["pasta_l1c"])
    classes = calcular_mascara(bandas, tem_dado)
    mapa = np.zeros(tem_dado.shape)  #mesmas classes e cores da figura da máscara (mascara.py)
    for valor, nome in enumerate(("agua", "margem", "terra", "nuvem"), start=1):
        mapa[classes[nome]] = valor
    cores = ["white", "navy", "orange", "green", "lightgray"]

    fig, eixos = plt.subplots(1, 3, figsize=(17, 4.9), layout="constrained")
    eixos[0].imshow(cor_verdadeira(bandas, tem_dado))
    eixos[0].set_title("TOA (L1C), cor verdadeira")
    imagem = eixos[1].imshow(np.where(tem_dado, bandas["B11"], np.nan), cmap=DENSIDADE, vmin=0, vmax=0.08,
                             interpolation="nearest")
    barra = fig.colorbar(imagem, ax=eixos[1], extend="max", shrink=0.9, label="reflectância B11")
    barra.ax.axhline(LIMIAR_B11, color="#d03b3b", linewidth=2)  #linha vermelha = limite de nuvem do B11 (mascara.py)
    eixos[1].set_title(f"B11 (1610 nm): acima do limite {LIMIAR_B11} (linha vermelha)\n"
                       f"em {100 * np.mean(bandas['B11'][tem_dado] > LIMIAR_B11):.0f}% da cena")
    eixos[2].imshow(mapa, cmap=ListedColormap(cores), vmin=0, vmax=4, interpolation="nearest")
    eixos[2].set_title(f"máscara: {100 * classes['agua'][tem_dado].mean():.1f}% de água")
    eixos[2].legend(handles=[Patch(color=c, label=n) for c, n in zip(cores[1:], ("água", "margem", "terra", "nuvem"))],
                    loc="lower right")
    for eixo in (eixos[0], eixos[2]):
        eixo.axis("off")
    eixos[1].set_xticks([])
    eixos[1].set_yticks([])
    fig.suptitle(f"Falha da máscara: {rotulo(cena)}, Sol a {angulos['zenite_sol']:.0f}° do zênite. O B11 alto na água toda "
                 f"(com cirrus baixo) indica provável reflexo do sol, não nuvem; a cena fica fora da correção")
    salvar(fig, f"falha_mascara_{cena['aoi']}_{cena['data']}.png")


"""if __name__ == "__main__":
    #teste 9: figuras dos resultados (rodar correcao.py e experimentos.py antes).
    todos_angulos = ler_angulos()
    linhas, validacao = ler_csv(ARQUIVO_EXPERIMENTOS), ler_csv(ARQUIVO_VALIDACAO)
    corrigidas = [c for c in listar_cenas() if (c["aoi"], c["data"]) in {(v["aoi"], v["data"]) for v in validacao}]

    for cena in corrigidas:
        figura_mapa(cena)
    figura_dispersao(corrigidas)
    figura_espectros(linhas)
    figura_experimentos(linhas, validacao)

    fora = [c for c in listar_cenas() if c not in corrigidas]
    figura_sol_baixo([c for c in fora if not sol_alto_suficiente(todos_angulos[(c["aoi"], c["data"])])], todos_angulos)
    for cena in fora:
        angulos = todos_angulos[(cena["aoi"], cena["data"])]
        if sol_alto_suficiente(angulos):
            figura_falha_mascara(cena, angulos)  #a que sobra fora com Sol alto é a da máscara (China 27/06)"""
