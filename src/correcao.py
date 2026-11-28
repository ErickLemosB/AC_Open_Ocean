import numpy as np

from mascara import agua_suficiente, calcular_mascara

COMPRIMENTO_ONDE = {"B01": 0.443, "B02": 0.490, "B03": 0.560, "B04": 0.665, "B05": 0.705, "B06": 0.740,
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











