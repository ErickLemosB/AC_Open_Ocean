import csv

import numpy as np

from avaliacao import metricas
from correcao import (COMPRIMENTO_ONDA, K_OZONIO, OZONIO_DU, PARES, corrigir_cena, espessura_rayleigh,
                      reflectancia_rayleigh, sol_alto_suficiente)
from geometria import ler_angulos
from leitura import RAIZ, ler_cena, listar_cenas
from mascara import agua_suficiente, calcular_mascara

ARQUIVO_EXPERIMENTOS = RAIZ / "images" / "results" / "experimentos.csv"
ARQUIVO_VALIDACAO = RAIZ / "images" / "results" / "validacao.csv"

CONFIGURACOES = {
    "toa": "baseline 1: sem correção nenhuma (a própria L1C)",
    "rayleigh": "baseline 2: só ozônio + Rayleigh, sem a etapa do aerossol",
    "nir": "solução final: pixel preto com o par NIR (B07/B8A)",
    "swir": "ablação: o mesmo método trocando só o par para SWIR (B11/B12)",
}
#todas rodam nas mesmas cenas, nos mesmos pixels de água e contra a mesma referência (L2A), com as mesmas métricas.
#rayleigh x nir isola a contribuição da etapa do aerossol; nir x swir isola a escolha do par de bandas.

VISIVEL = ["B01", "B02", "B03", "B04"]

TAMANHO_BLOCO = 20
#a correlação azul x aerossol é feita na média de blocos de 20x20 pixels (400 m). Pixel a pixel, o ruído do sensor
#na banda de referência entra com sinal trocado no azul corrigido e sozinho já dá correlação negativa (conferimos:
#o sinal muda quando fazemos a média em blocos). A média tira o ruído e deixa a variação real do aerossol.


def configuracoes(bandas, agua, angulos):
    #devolve uma configuração por vez (nome, ρ por banda, α), assim só uma fica na memória.
    yield "toa", {nome: np.where(agua, bandas[nome], np.nan) for nome in COMPRIMENTO_ONDA}, np.nan
    for nome, par in (("rayleigh", None), ("nir", "NIR"), ("swir", "SWIR")):
        refl, info = corrigir_cena(bandas, agua, angulos, par)
        yield nome, refl, info["alfa"]


def media_blocos(matriz, n=TAMANHO_BLOCO):
    #média de cada bloco n x n; blocos com menos de 90% de água (borda de nuvem, margem) ficam NaN.
    altura, largura = (matriz.shape[0] // n) * n, (matriz.shape[1] // n) * n
    blocos = matriz[:altura, :largura].reshape(altura // n, n, largura // n, n)
    contagem = np.isfinite(blocos).sum(axis=(1, 3))
    soma = np.nansum(blocos, axis=(1, 3))
    return np.where(contagem >= 0.9 * n * n, soma / np.maximum(contagem, 1), np.nan)


def correlacao_blocos(a, b):
    a, b = media_blocos(a), media_blocos(b)
    ok = np.isfinite(a) & np.isfinite(b)
    return round(float(np.corrcoef(a[ok], b[ok])[0, 1]), 3)


def teste_sintetico(angulos):
    #montamos uma TOA artificial com ρw e aerossol conhecidos (as fórmulas da correção feitas ao contrário)
    #e conferimos se a correção devolve o que pusemos. Isso testa o código, não a física: o mesmo modelo gera e corrige.
    rho_w = {"B01": 0.012, "B02": 0.010, "B03": 0.005, "B04": 0.001, "B05": 0.0005}  #demais bandas: água preta (0)
    alfa_real = 1.2
    aerossol_865 = np.linspace(0.005, 0.02, 100)  #aerossol mudando de pixel para pixel
    mus = np.cos(np.radians(angulos["zenite_sol"]))
    muv = np.cos(np.radians(angulos["zenite_visada"]))
    bandas = {}
    for nome, onda in COMPRIMENTO_ONDA.items():
        tau = espessura_rayleigh(onda)
        ozonio = np.exp(-K_OZONIO[nome] * OZONIO_DU / 1000 * (1 / mus + 1 / muv))
        transmitancia = np.exp(-tau / 2 / mus) * np.exp(-tau / 2 / muv)
        aerossol = aerossol_865 * (onda / 0.865) ** -alfa_real
        bandas[nome] = ozonio * (reflectancia_rayleigh(tau, angulos) + aerossol + transmitancia * rho_w.get(nome, 0))
    agua = np.ones(aerossol_865.shape, dtype=bool)

    resultado = {}
    for par in PARES:
        refl, info = corrigir_cena(bandas, agua, angulos, par)
        erro = max(np.abs(refl[nome] - rho_w.get(nome, 0)).max() for nome in COMPRIMENTO_ONDA)
        resultado[par] = {"alfa": info["alfa"], "erro_max": erro}
        assert abs(info["alfa"] - alfa_real) < 1e-6 and erro < 1e-9, f"teste sintético falhou com o par {par}"
    return resultado


def salvar_csv(caminho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)


"""if __name__ == "__main__":
    #teste 8: baseline, ablação e testes de validação em todas as cenas corrigíveis.
    todos_angulos = ler_angulos()

    #1) teste sintético: a correção tem que devolver exatamente o ρw e o α que colocamos.
    for par, r in teste_sintetico(todos_angulos[("AOI_1_Florianopolis", "2026_06_16")]).items():
        print(f"teste sintético, par {par}: α {r['alfa']:.3f} (real 1.200), erro máximo no ρw {r['erro_max']:.1e}")

    #2) as quatro configurações em cada cena.
    linhas, validacao = [], []
    for cena in listar_cenas():
        angulos = todos_angulos[(cena["aoi"], cena["data"])]
        bandas, tem_dado = ler_cena(cena["pasta_l1c"])
        agua = calcular_mascara(bandas, tem_dado)["agua"]
        if not sol_alto_suficiente(angulos) or not agua_suficiente(agua, tem_dado):
            print(f"{cena['aoi']:20s} {cena['data']}  fora (Sol baixo ou pouca água)")
            continue
        l2a, dado_l2a = ler_cena(cena["pasta_l2a"])
        validos = agua & dado_l2a

        guardados = {}  #só as bandas que a validação usa, para não guardar a cena inteira de cada configuração
        linha_validacao = {"aoi": cena["aoi"], "data": cena["data"]}
        for config, refl, alfa in configuracoes(bandas, agua, angulos):
            for nome in COMPRIMENTO_ONDA:
                linhas.append({"config": config, "aoi": cena["aoi"], "data": cena["data"], "banda": nome,
                               **metricas(refl[nome][validos], l2a[nome][validos])})
            if config in ("nir", "swir"):
                linha_validacao[f"alfa_{config}"] = round(alfa, 3)
            guardados[config] = {nome: np.where(validos, refl[nome], np.nan) for nome in ("B02", "B8A", "B12")}

        #3) o azul corrigido não pode acompanhar o aerossol de um lugar para outro da cena.
        #usamos o "só Rayleigh" na banda longa de cada par como mapa do aerossol (ali a água é preta).
        #perto de 0 = aerossol bem removido; positivo = sobrou aerossol; negativo = tiramos demais.
        ray = guardados["rayleigh"]
        linha_validacao["corr_azul_aerossol_rayleigh"] = correlacao_blocos(ray["B02"], ray["B8A"])
        linha_validacao["corr_azul_aerossol_nir"] = correlacao_blocos(guardados["nir"]["B02"], ray["B8A"])
        linha_validacao["corr_azul_aerossol_swir"] = correlacao_blocos(guardados["swir"]["B02"], ray["B12"])
        validacao.append(linha_validacao)
        print(f"{cena['aoi']:20s} {cena['data']}  α NIR {linha_validacao['alfa_nir']:.2f}  α SWIR {linha_validacao['alfa_swir']:.2f}  "
              f"corr azul x aerossol: só Rayleigh {linha_validacao['corr_azul_aerossol_rayleigh']:+.2f}  "
              f"NIR {linha_validacao['corr_azul_aerossol_nir']:+.2f}  SWIR {linha_validacao['corr_azul_aerossol_swir']:+.2f}")

    salvar_csv(ARQUIVO_EXPERIMENTOS, linhas)
    salvar_csv(ARQUIVO_VALIDACAO, validacao)

    #4) resumo: média entre as cenas de cada configuração.
    #B8A, B11 e B12 são o teste cruzado: a água é preta ali, então o que sobra é atmosfera não removida.
    #(no NIR a B8A dá 0 por construção e B11/B12 são o teste; no SWIR é o contrário.)
    print(f"\n{len(validacao)} cenas. Média entre as cenas (medianas na água):")
    print("config     ρw B02   viés vis  RMSE vis  r vis  ρw<0 B01-B03     B8A      B11      B12")
    for config in CONFIGURACOES:
        da_config = [l for l in linhas if l["config"] == config]
        media = lambda chave, bandas: np.nanmean([l[chave] for l in da_config if l["banda"] in bandas])
        print(f"{config:9s} {media('mediana_nosso', ['B02']):7.4f}  {media('vies', VISIVEL):8.4f}  "
              f"{media('rmse', VISIVEL):8.4f}  {media('correlacao', VISIVEL):5.2f}  "
              f"{media('negativos_nosso_pct', VISIVEL[:3]):11.1f}%  {media('mediana_nosso', ['B8A']):7.4f}  "
              f"{media('mediana_nosso', ['B11']):7.4f}  {media('mediana_nosso', ['B12']):7.4f}")
    l2a = lambda banda: np.mean([l["mediana_l2a"] for l in linhas if l["config"] == "nir" and l["banda"] == banda])
    print(f"{'L2A':9s} {l2a('B02'):7.4f}{'':43s}{l2a('B8A'):7.4f}  {l2a('B11'):7.4f}  {l2a('B12'):7.4f}")
    print("salvos:", ARQUIVO_EXPERIMENTOS.relative_to(RAIZ), "e", ARQUIVO_VALIDACAO.relative_to(RAIZ))"""
