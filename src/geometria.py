import csv
import json
import urllib.request
from pathlib import Path

import rasterio
from rasterio.warp import transform_bounds

from leitura import RAIZ, listar_cenas

URL_STAC = "https://stac.dataspace.copernicus.eu/v1/search"
#Devido a um imprevisto nos dados das cenas, tivemos que baixar os dados de geometria novamente, mas os dados são públicos e não precisam de login, então faremos aqui.

ARQUIVO_ANGULOS = RAIZ / "images" / "input" / "angulos.csv"
#vamos salvar depois de rodar uma vez pra não precisar acessar a URL toda vez (para rodar offline).

TROCA_DATA = {("AOI_3_Norway", "2026_10_20"): "2026_10_19"}
#Data adicionada errada, estamos trocando para a certa para obter os dados existentes do dia.


def consultar_stac( geometria, dia):
  corpo= {
    "collections": ["sentinel-2-l1c"],
    "intersects": geometria,
    "datetime": f"{dia}T00:00:00Z/{dia}T23:59:59Z"
  }
  pedido = urllib.request.Request(URL_STAC, data=json.dumps(corpo).encode(), headers = {"Content-Type": "application/json"})
  
  with urllib.request.urlopen(pedido, timeout=60) as resposta:
    return json.load(resposta)["features"]

def angulos_cena(cena):
  data = TROCA_DATA.get((cena["aoi"], cena["data"]), cena["data"])
  dia = data.replace("_", "-") #apenas mudando para data ficar com - no lugar de _

  tiff = sorted(Path(cena["pasta_l1c"]).glob("*.tiff"))[0]
  with rasterio.open(tiff) as arquivo:
    oeste, sul, leste, norte = transform_bounds(arquivo.crs, "EPSG:4326", *arquivo.bounds)
  centro = {"type": "Point", "coordinates" : [(oeste + leste) / 2, (sul + norte) / 2]} #longitude primeiro
  itens = consultar_stac(centro, dia)
  if not itens:
      caixa = {"type": "Polygon", "coordinates": [[[oeste, sul], [leste, sul], [leste, norte], [oeste, norte], [oeste, sul]]]}
      itens = consultar_stac (caixa, dia)
  if not itens:
    raise ValueError(f"Nenhuma passagem no STAC em {dia} para {cena["aoi"]}")

  ultima = max(item["properties"]["datetime"] for item in itens)
  props = [item["properties"] for item in itens if item["properties"]["datetime"] == ultima]

  def media(chave):
        #média simples também nos azimutes: nos nossos tiles eles diferem no máx. 4°, longe da virada 360° -> 0°.
        return sum(p[chave] for p in props) / len(props)

  return {
        "aoi": cena["aoi"],
        "data": cena["data"],
        "data_passagem": data,
        "zenite_sol": round(90 - media("view:sun_elevation"), 2),  #o STAC dá a elevação; zênite = 90 - elevação
        "azimute_sol": round(media("view:sun_azimuth"), 2),
        "zenite_visada": round(media("view:incidence_angle"), 2),
        "azimute_visada": round(media("view:azimuth"), 2),
    }

def ler_angulos():
    #lê o CSV salvo e devolve um dicionário (aoi, data) -> ângulos em graus, para a correção (parte 5).
    with open(ARQUIVO_ANGULOS, newline="", encoding="utf-8") as arquivo:
        return {(linha["aoi"], linha["data"]): {chave: float(valor) for chave, valor in linha.items() if chave.startswith(("zenite", "azimute"))}
                for linha in csv.DictReader(arquivo)}


"""if __name__ == "__main__":
    #teste 5: consulta o STAC para todas as cenas e salva o CSV (primeira vez precisa de internet).
    linhas = []
    for cena in listar_cenas():
        angulos = angulos_cena(cena)
        linhas.append(angulos)
        print(f"{angulos['aoi']:20s} {angulos['data']}  zênite sol {angulos['zenite_sol']:5.1f}  "
              f"azimute sol {angulos['azimute_sol']:6.1f}  zênite visada {angulos['zenite_visada']:4.1f}  "
              f"azimute visada {angulos['azimute_visada']:6.1f}")

    with open(ARQUIVO_ANGULOS, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)
    print("ângulos salvos em", ARQUIVO_ANGULOS.relative_to(RAIZ))"""






