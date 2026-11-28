import csv

import numpy as np

from correcao import arquivo_saida, ler_correcao
from leitura import RAIZ, ler_cena, listar_cenas

ARQUIVO_METRICAS = RAIZ / "images" / "results" / "metricas_l2a.csv"
#uma linha por cena e banda; é a tabela que vai para o relatório.

def metricas(nosso, referencia):
    #compara dois vetores de pixels (mesmos pixels, mesma banda) e devolve as medidas da tabela.
    diferenca = nosso - referencia
    if nosso.std() > 0 and referencia.std() > 0:
        correlacao = np.corrcoef(nosso, referencia)[0, 1]  #se os dois mapas sobem e descem juntos (1 = igual)
    else:
        correlacao = np.nan  #banda constante (exemplo: B8A, que é zero por construção no pixel preto) não tem correlação
    return {
        "pixels": nosso.size,
        "mediana_nosso": round(float(np.median(nosso)), 5),
        "mediana_l2a": round(float(np.median(referencia)), 5),
        "vies": round(float(diferenca.mean()), 5),  #negativo = nosso resultado fica abaixo do L2A
        "rmse": round(float(np.sqrt((diferenca ** 2).mean())), 5),  #erro quadrático médio: viés e espalhamento juntos
        "correlacao": round(float(correlacao), 3),
        "negativos_nosso_pct": round(100 * float(np.mean(nosso < 0)), 2),  #reflectância negativa não existe na física
        "negativos_l2a_pct": round(100 * float(np.mean(referencia < 0)), 2),
    }


def avaliar_cena(cena):
    #lê a correção salva na parte 5 e o L2A da mesma cena e calcula as métricas de cada banda.
    refl_agua, _ = ler_correcao(cena)
    l2a, tem_dado = ler_cena(cena["pasta_l2a"])
    linhas = []
    for nome, nosso in refl_agua.items():
        validos = np.isfinite(nosso) & tem_dado  #só água (fora dela salvamos NaN) e onde o L2A tem dado
        linhas.append({"aoi": cena["aoi"], "data": cena["data"], "banda": nome,
                       **metricas(nosso[validos], l2a[nome][validos])})
    return linhas


if __name__ == "__main__":
    #teste 7: métricas contra o L2A em todas as cenas corrigidas (rodar o correcao.py antes).

    #primeiro conferimos as métricas num caso que sabemos a resposta: tudo deslocado em +0,01. 
    teste = metricas(np.array([0.01, 0.02, 0.03]) + 0.01, np.array([0.01, 0.02, 0.03]))
    assert abs(teste["vies"] - 0.01) < 1e-9 and abs(teste["rmse"] - 0.01) < 1e-9 and teste["correlacao"] == 1

    linhas = []
    for cena in listar_cenas():
        if not arquivo_saida(cena).exists():
            print(f"{cena['aoi']:20s} {cena['data']}  sem correção salva (pulada na parte 5)")
            continue
        linhas += avaliar_cena(cena)

    with open(ARQUIVO_METRICAS, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)

    #resumo: média de cada métrica entre as cenas, banda por banda.
    print(f"\n{len(linhas) // len(set(l['banda'] for l in linhas))} cenas avaliadas. Média entre as cenas:")
    print("banda  mediana nosso  mediana L2A     viés    RMSE      r   ρw<0 nosso  ρw<0 L2A")
    for banda in dict.fromkeys(l["banda"] for l in linhas):  #dict.fromkeys mantém a ordem das bandas
        da_banda = [l for l in linhas if l["banda"] == banda]
        media = lambda chave: np.nanmean([l[chave] for l in da_banda])
        print(f"{banda:5s} {media('mediana_nosso'):13.4f} {media('mediana_l2a'):12.4f} {media('vies'):8.4f} "
              f"{media('rmse'):7.4f} {media('correlacao'):6.2f} {media('negativos_nosso_pct'):10.1f}% "
              f"{media('negativos_l2a_pct'):8.1f}%")
    print("métricas salvas em", ARQUIVO_METRICAS.relative_to(RAIZ))
