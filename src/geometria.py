import csv
import json
import urllib.rquest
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
