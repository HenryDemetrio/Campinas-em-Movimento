"""Consulta a FastAPI e verifica a execução do painel sem depender dos CSVs."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

BASE = "http://127.0.0.1:8000"


def consultar(path: str) -> dict:
    with urlopen(BASE + path, timeout=15) as response:
        return json.load(response)


def main() -> int:
    encontrados = list(Path("dados").glob("*.csv"))
    print(f"Arquivos CSV na pasta dados/: {len(encontrados)}")
    print("A API deve funcionar mesmo quando essa contagem é zero.\n")

    try:
        status = consultar("/api/health")
        anos = consultar("/api/anos")
        resumo = consultar("/api/overview?ano=2025")
        graficos = consultar("/api/charts?ano=2025")
        grafo = consultar("/api/grafo?ano=2025")
    except (HTTPError, URLError, TimeoutError, ValueError) as erro:
        print(f"Falha ao consultar a API: {erro}")
        print("Verifique se a FastAPI esta rodando e conectada ao Atlas.")
        return 1

    print(f"Atlas via FastAPI: {status.get('status')}")
    print(f"Anos cadastrados: {anos.get('anos', [])}")
    print(f"Sinistros de 2025: {resumo.get('sinistros')}")
    print(f"Veiculos envolvidos: {resumo.get('veiculos_envolvidos')}")
    print(f"Pessoas registradas: {resumo.get('pessoas')}")
    print(f"Frota Senatran: {resumo.get('frota_set_2026')}")
    print(f"Conjuntos de graficos: {len(graficos)}")
    print(f"Conexoes no grafo: {len(grafo.get('arestas', []))}")

    esperado = {'mensal','horarios','semana','tipos','gravidade','veiculos','vias','frota'}
    if status.get('status') != 'ok' or resumo.get('sinistros', 0) <= 0 or not esperado.issubset(graficos):
        print("Falha: a API nao retornou os dados esperados.")
        return 1
    print("OK: os dados estao sendo consultados pela FastAPI, sem leitura de CSV neste teste.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
