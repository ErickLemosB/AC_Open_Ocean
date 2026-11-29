import numpy as np
from pathlib import Path, 
import rasterio 
from leitura import RAIZ

from mascara import agua_suficiente, calcular_mascara

PASTA_SAIDA = RAIZ / "images" / "results" / "correcao"

COMPRIMENTO_ONDA = {"B01": 0.443, "B02": 0.490, "B03": 0.560, "B04": 0.665, "B05": 0.705, "B06": 0.740,
                    "B07": 0.783, "B08": 0.842, "B8A": 0.865, "B11": 1.610, "B12": 2.190}
#centro das bandas em micrômetros.

OZONIO_DU = 300
#coluna fixa, pegamos o valor médio do planeta. (n foi baixado esse dado de cada cena)

K_OZONIO = {"B01": 0.0027, "B02": 0.0215, "B03": 0.1048, "B04": 0.0505, "B05": 0.0204, "B06": 0.0109,
            "B07": 0.0072, "B08": 0.0021, "B8A": 0.0019, "B11": 0.0, "B12": 0.0}
#quanto o ozônio vai absorver de cada banda, conta necessária. (atm-cn)^-1

INDICE_AGUA = 1.34
#índice de refração da água do mar (basicamente quanto de luz a superfície da água reflete)

PARES = {"NIR": ("B07", "B8A"), "SWIR": ("B11", "B12")}
#pares de bandas onde a água fica "preta". NIR classico de Howard R. Gordon e Menghua Wang (1994).

PAR_PADRAO = "NIR"

ALFA_MIN, ALFA_MAX = 0, 3
#limites para ver como o aerossol muda com a onda.

LIMITE_ZENITE_SOL = 70
#quando o sol fica muito baixo, pode afetar algumas cenas, em algumas cenas da Noruega e Canadá pode acontecer/aconteceu.

def espessura_rayleigh(onda):
    #espessura óptica de Rayleigh (Hansen & Travis, 1974), quanto o ar limpo espalha a luz. Onda em µm.
    #vale para a pressão padrão no nível do mar (1013,25 hPa); em oceano aberto isso é razoável.
    return 0.008569 * onda ** -4 * (1 + 0.0113 * onda ** -2 + 0.00013 * onda ** -4)

def fresnel(angulo):
    #fração de luz que a superfície da água (lisa, sem ondas) reflete, para um ângulo em radianos.
    if angulo < 1e-6:  #olhando reto para baixo a fórmula vira 0/0; o limite nesse caso é este:
        return ((INDICE_AGUA - 1) / (INDICE_AGUA + 1)) ** 2
    refratado = np.arcsin(np.sin(angulo) / INDICE_AGUA)  #lei de Snell
    s = np.sin(angulo - refratado) / np.sin(angulo + refratado)
    p = np.tan(angulo - refratado) / np.tan(angulo + refratado)
    return (s ** 2 + p ** 2) / 2  #média das duas polarizações, luz do Sol não é polarizada

def fase_rayleigh(cosseno):
    #função de fase de Rayleigh: para onde o ar espalha a luz (mais para frente e para trás, menos para o lado).
    return 0.75 * (1 + cosseno ** 2)

def reflectancia_rayleigh(tau, angulos):
    #reflectância de Rayleigh por espalhamento simples (Gordon et al., 1988), um valor por banda para a cena toda.
    #convenção: os dois azimutes apontam do pixel para o Sol e do pixel para o satélite.
    #conferimos no STAC: na mesma passagem, tiles a oeste do nadir têm azimute de visada ~105° (satélite a leste).
    zs, zv = np.radians(angulos["zenite_sol"]), np.radians(angulos["zenite_visada"])
    relativo = np.radians(angulos["azimute_sol"] - angulos["azimute_visada"])
    mus, muv = np.cos(zs), np.cos(zv)
    lado = np.sin(zs) * np.sin(zv) * np.cos(relativo)
    direto = -mus * muv - lado    #cosseno do ângulo de espalhamento: Sol -> ar -> satélite
    refletido = mus * muv - lado  #luz que também bate na água, antes ou depois de passar pelo ar
    return tau * (fase_rayleigh(direto) + (fresnel(zs) + fresnel(zv)) * fase_rayleigh(refletido)) / (4 * mus * muv)


def sol_alto_suficiente(angulos):
    return angulos["zenite_sol"] <= LIMITE_ZENITE_SOL
    #igual nosso água_suficiente, testa a altura do Sol.

def corrigir_cena(bandas, agua, angulos, par=PAR_PADRAO):
    #recebe a TOA (L1C), a máscara de água e os ângulos da cena; devolve a reflectância da água (ρw) por banda.
    #fora da água o resultado fica NaN (sem valor), assim nuvem e margem não entram em médias depois.
    mus = np.cos(np.radians(angulos["zenite_sol"]))
    muv = np.cos(np.radians(angulos["zenite_visada"]))
    massa_ar = 1 / mus + 1 / muv  #basicamente como luz passa no ar, do Sol para o satélite.


    #dividimos em parte para não confundir durante a implementação.
  
    #Primeira parte: ozônio e Rayleigh: tiramos a absorção do ozônio e depois o espalhamento do ar limpo.
    sem_rayleigh = {}
    rayleigh = {}
    for nome, onda in COMPRIMENTO_ONDA.items():
        ozonio = np.exp(-K_OZONIO[nome] * OZONIO_DU / 1000 * massa_ar)  #transmitância do ozônio (1 = não absorve)
        rayleigh[nome] = reflectancia_rayleigh(espessura_rayleigh(onda), angulos)
        sem_rayleigh[nome] = np.where(agua, bandas[nome] / ozonio - rayleigh[nome], np.nan)


  
    #Segunda parte: pixel preto: no par NIR/SWIR (nossos infravermelhos) a água não reflete, então o que sobrou depois do Rayleigh é aerossol.
      alfa = np.nan
    #com par=None pulamos esta parte (aerossol = 0): sobra só ozônio + Rayleigh, que é o baseline da parte 9.
      if par is not None:
      curta, longa = PARES[par]
      validos = agua & (sem_rayleigh[curta] > 0) & (sem_rayleigh[longa] > 0)
      if not validos.any():
          raise ValueError(f"Nenhum pixel de água com aerossol positivo em {curta} e {longa}")
        #α pela razão entre as duas bandas: ρa(λ) proporcional a λ^-α.
      alfas = np.log(sem_rayleigh[curta][validos] / sem_rayleigh[longa][validos]) / \ np.log(COMPRIMENTO_ONDA[longa] / COMPRIMENTO_ONDA[curta])
        alfa = float(np.clip(np.median(alfas), ALFA_MIN, ALFA_MAX))
        #usamos um α só por cena (a mediana): nas bandas escuras o ruído do sensor deixa o α de cada pixel instável.
        aerossol_longa = np.clip(sem_rayleigh[longa], 0, None)  #Aqui temos que cortar aerossol negativo, pois ele não existe; pode ter vindo de ruído ou do Rayleigh.
    #Terceira parte: tiramos o aerossol de cada banda e dividimos pela transmitância difusa (luz que passa pelo ar, ida e volta).
    refl_agua = {}
    for nome, onda in COMPRIMENTO_ONDA.items():
        aerossol = 0 if par is None else aerossol_longa * (onda / COMPRIMENTO_ONDA[longa]) ** -alfa
        tau = espessura_rayleigh(onda)
        transmitancia = np.exp(-tau / 2 / mus) * np.exp(-tau / 2 / muv)
        refl_agua[nome] = (sem_rayleigh[nome] - aerossol) / transmitancia 
    return refl_agua, {"alfa": alfa, "rayleigh": rayleigh, "par": par}

def arquivo_saida(cena):
    return PASTA_SAIDA / f"{cena['aoi']}_{cena['data']}_rhow.tif"

def salvar_correcao(refl_agua, info, cena):
    #grava a cena num GeoTIFF só: cada banda do arquivo é uma banda do Sentinel, com o nome guardado na descrição.
    #copiamos a georreferência (CRS e transform) de um TIFF da L1C, então o resultado abre no lugar certo (ex: QGIS).
    modelo = sorted(Path(cena["pasta_l1c"]).glob("*.tiff"))[0]
    with rasterio.open(modelo) as arquivo:
        perfil = arquivo.profile
    perfil.update(count=len(refl_agua), nodata=np.nan)
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    with rasterio.open(arquivo_saida(cena), "w", **perfil) as saida:
        for indice, (nome, matriz) in enumerate(refl_agua.items(), start=1):
            #arredondamos para 4 casas, a mesma precisão da L1C (reflectância guardada em passos de 0,0001).
            #sem isso o arquivo fica ~2,5x maior e algumas cenas passariam de 100 MB (limite do GitHub).
            saida.write(np.round(matriz, 4).astype("float32"), indice)
            saida.set_band_description(indice, nome)
        saida.update_tags(alfa=info["alfa"], par=info["par"])  #o α e o par usados ficam junto do resultado

def ler_correcao(cena):
    #lê de volta o GeoTIFF salvo: dicionário banda -> ρw (NaN fora da água) e o α da cena.
    with rasterio.open(arquivo_saida(cena)) as arquivo:
        refl_agua = {nome: arquivo.read(indice) for indice, nome in enumerate(arquivo.descriptions, start=1)}
        alfa = float(arquivo.tags()["alfa"])
    return refl_agua, alfa


if __name__ == "__main__":
    #teste 6: correção atmosférica em todas as cenas.
    from geometria import ler_angulos
    from leitura import ler_cena, listar_cenas

    #aqui primeiro vamos conferir as fórmulas com valores conhecidos da literatura.
    assert abs(espessura_rayleigh(0.443) - 0.236) < 0.001
    assert abs(espessura_rayleigh(0.865) - 0.0155) < 0.0005
    assert abs(fresnel(0) - 0.021) < 0.001

    todos_angulos = ler_angulos()
    visivel = ["B01", "B02", "B03", "B04"]
    for cena in listar_cenas():
        angulos = todos_angulos[(cena["aoi"], cena["data"])]
        if not sol_alto_suficiente(angulos):
            print(f"{cena['aoi']:20s} {cena['data']}  pulada: Sol baixo (zênite {angulos['zenite_sol']:.1f}°)")
            continue
        bandas, tem_dado = ler_cena(cena["pasta_l1c"])
        agua = calcular_mascara(bandas, tem_dado)["agua"]
        if not agua_suficiente(agua, tem_dado):
            print(f"{cena['aoi']:20s} {cena['data']}  pulada: pouca água (nuvem)")
            continue
        refl_agua, info = corrigir_cena(bandas, agua, angulos)
        #aqui temos etapa importante de checar, o Rayleigh tem que ser menor que a TOA, senão a correção deixa a água "negativa" de cara.
        rayleigh_ok = all(info["rayleigh"][nome] < np.median(bandas[nome][agua]) for nome in COMPRIMENTO_ONDA)
        medianas = "  ".join(f"{nome} {np.nanmedian(refl_agua[nome]):.4f}" for nome in visivel)
        negativos = np.mean([np.mean(refl_agua[nome][agua] < 0) for nome in visivel]) * 100
        print(f"{cena['aoi']:20s} {cena['data']}  α {info['alfa']:.2f}  ρw: {medianas}  "
              f"ρw<0 {negativos:4.1f}%  Rayleigh < TOA: {'sim' if rayleigh_ok else 'NÃO'}")

        salvar_correcao(refl_agua, info, cena)
        relido, _ = ler_correcao(cena)  #confere se o arquivo guardou o que calculamos (até o arredondamento)
        assert all(np.allclose(relido[nome], refl_agua[nome], rtol=0, atol=1e-4, equal_nan=True) for nome in refl_agua)
    print("resultados salvos em", PASTA_SAIDA.relative_to(RAIZ))












