"""Diagnostico SOMENTE de leitura: verifica Atlas, colecoes, indices e agregacao.

Uso dentro da API no modo Atlas:
  docker compose --env-file .env.atlas -f docker-compose.atlas.yml exec api python -m backend.validar_atlas
Nao imprime usuario, senha, URI nem documentos de pessoas.
"""
from __future__ import annotations

import os
import sys
from pymongo import MongoClient
from pymongo.errors import (
    ConfigurationError, OperationFailure, PyMongoError, ServerSelectionTimeoutError,
)

COLECOES = ("sinistros", "veiculos", "pessoas", "frota")
ESPERADOS = {"sinistros": 2590, "veiculos": 4524, "pessoas": 5407, "frota": 21}


def main() -> int:
    uri = os.environ.get("MONGO_URI", "")
    database = os.environ.get("MONGO_DB", "campinas_em_movimento")
    if not uri.startswith("mongodb+srv://"):
        print("[ERRO] MONGO_URI nao aponta para mongodb+srv:// do Atlas.")
        return 2
    try:
        with MongoClient(uri, serverSelectionTimeoutMS=12000, connectTimeoutMS=10000) as client:
            client.admin.command("ping")
            db = client[database]
            print("[OK] Python (PyMongo) conectou ao MongoDB Atlas.")
            print(f"[OK] Banco selecionado: {database}")
            existentes = set(db.list_collection_names())
            ausentes = [c for c in COLECOES if c not in existentes]
            if ausentes:
                print("[ATENCAO] Colecoes ainda nao importadas: " + ", ".join(ausentes))
                print("Rode o importador antes de validar novamente.")
                return 1
            divergencia = False
            for nome in COLECOES:
                total = db[nome].count_documents({})
                indices = sorted(db[nome].index_information())
                esperado = ESPERADOS[nome]
                ok = total == esperado
                if not ok:
                    divergencia = True
                print(f"{'[OK]' if ok else '[ATENCAO]'} {nome}: {total} documentos "
                      f"(base de referencia: {esperado}); indices: {', '.join(indices)}")
            # Prova do uso de pipeline de agregacao no proprio MongoDB, nao no Python.
            agrupamento = list(db["sinistros"].aggregate([
                {"$group": {"_id": "$ano", "total": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ]))
            print("[OK] Aggregation Pipeline executada no Atlas: " +
                  ", ".join(f"{r['_id']}: {r['total']}" for r in agrupamento))
            if divergencia:
                print("[ATENCAO] Confira se importou os mesmos CSVs tratados do projeto.")
                return 1
            print("[OK] Integracao Atlas + colecoes + indices + agregacao validada.")
            return 0
    except ServerSelectionTimeoutError:
        print("[ERRO] Atlas indisponivel. Confira cluster ativo, host, rede e IP autorizado.")
    except OperationFailure:
        print("[ERRO] Autenticacao/permissao. Confira usuario do banco, senha e role readWrite.")
    except ConfigurationError:
        print("[ERRO] String mongodb+srv invalida ou problema de resolucao DNS. Confira URI e dnspython.")
    except PyMongoError as exc:
        print(f"[ERRO] MongoDB: {type(exc).__name__}. Confira configuracao do Atlas (segredos ocultos).")
    return 2


if __name__ == "__main__":
    sys.exit(main())
