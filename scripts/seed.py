"""Reconstroi as quatro colecoes reais do projeto em um MongoDB proprio.

Le snapshots JSONL compactados e previamente tratados, SEM CSVs e SEM acesso
as credenciais originais do grupo. A aplicacao FastAPI/Streamlit consulta o DB.

Uso: python -m scripts.seed
     python -m scripts.seed --dry-run
     python -m scripts.seed --force  # APENAS para sobrescrever as 4 colecoes
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv

BASE = Path(__file__).resolve().parents[1]
DADOS = BASE / "dados" / "seed"
COLECOES = ("sinistros", "veiculos", "pessoas", "frota")


def ler_snapshot() -> tuple[dict, dict]:
    """Confere SHA-256, quantidade, IDs e chaves de relacao."""
    manifest = json.loads((DADOS / "manifesto.json").read_text(encoding="utf-8"))
    payload = {}
    for nome in COLECOES:
        meta = manifest["colecoes"][nome]
        file = DADOS / meta["arquivo"]
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Integridade invalida em {file.name}. Baixe novamente do GitHub.")
        with gzip.open(file, "rt", encoding="utf-8") as f:
            docs = [json.loads(line) for line in f if line.strip()]
        if len(docs) != meta["documentos"]:
            raise ValueError(f"Total inesperado em {nome}: {len(docs)}")
        ids = [doc.get("_id") for doc in docs]
        if any(i is None for i in ids) or len(set(ids)) != len(ids):
            raise ValueError(f"IDs ausentes ou repetidos em {nome}")
        if nome == "sinistros":
            for doc in docs:
                if doc.get("data"):
                    doc["data"] = datetime.fromisoformat(doc["data"])
        payload[nome] = docs
    ids_sinistros = {d["_id"] for d in payload["sinistros"]}
    for nome in ("veiculos", "pessoas"):
        if any(d["id_sinistro"] not in ids_sinistros for d in payload[nome]):
            raise ValueError(f"Chave estrangeira sem sinistro em {nome}")
    if sum(d["quantidade"] for d in payload["frota"]) != 1037057:
        raise ValueError("Soma da frota difere do total validado")
    return payload, manifest


def configurar_indices(coll, nome):
    from pymongo import ASCENDING
    if nome == "sinistros":
        coll.create_index([("ano", ASCENDING), ("mes", ASCENDING)])
        for c in ("hora", "tipo_sinistro", "logradouro"):
            coll.create_index(c)
    elif nome == "veiculos":
        for c in ("id_sinistro", "tipo_veiculo"):
            coll.create_index(c)
    elif nome == "pessoas":
        for c in ("id_sinistro", "gravidade"):
            coll.create_index(c)
    elif nome == "frota":
        coll.create_index("competencia")


def main():
    parser = argparse.ArgumentParser(description="Seed REAL do banco Campinas em Movimento")
    parser.add_argument("--dry-run", action="store_true", help="Confere arquivos sem acessar o MongoDB")
    parser.add_argument("--force", action="store_true", help="Permite substituir as quatro colecoes no banco escolhido")
    args = parser.parse_args()
    docs, manifest = ler_snapshot()
    print("Snapshot real validado:")
    for nome in COLECOES:
        print(f"  {nome}: {len(docs[nome]):,} documentos".replace(",", "."))
    if args.dry_run:
        print("[OK] Arquivos validos; nenhum acesso ou gravacao no MongoDB.")
        return

    load_dotenv(BASE / ".env.atlas", override=False)
    uri = os.getenv("MONGO_URI", "").strip()
    db_name = os.getenv("MONGO_DB", "campinas_em_movimento").strip()
    if not uri:
        raise SystemExit("ERRO: defina MONGO_URI no .env.atlas (veja .env.atlas.example).")
    if not db_name:
        raise SystemExit("ERRO: defina MONGO_DB.")

    from pymongo import MongoClient
    with MongoClient(uri, serverSelectionTimeoutMS=9000) as client:
        client.admin.command("ping")
        db = client[db_name]
        existem = [n for n in COLECOES if db[n].estimated_document_count() > 0]
        if existem and not args.force:
            raise SystemExit("O banco ja contem dados nas colecoes: " + ", ".join(existem) +
                             ". Nenhuma alteracao feita. Use --force SOMENTE se deseja sobrescreve-las.")

        # Insere e indexa primeiro em colecoes temporarias. So depois publica.
        tmp_names = [f"_seed_{n}" for n in COLECOES]
        try:
            for nome in COLECOES:
                tmp = db[f"_seed_{nome}"]
                tmp.drop()
                tmp.insert_many(docs[nome], ordered=False)
                configurar_indices(tmp, nome)
                if tmp.count_documents({}) != len(docs[nome]):
                    raise ValueError(f"Contagem divergente ao inserir {nome}")
            for nome in COLECOES:
                db[f"_seed_{nome}"].rename(nome, dropTarget=True)
        except Exception:
            for tmp in tmp_names:
                db.drop_collection(tmp)
            raise
        db["importacoes"].insert_one({
            "data_utc": datetime.now(timezone.utc),
            "origem": "seed_publico_snapshot_real_tratado",
            "estatisticas": manifest["estatisticas_etl"],
        })
        print(f"[OK] Banco {db_name} preparado com 4 colecoes e indices.")
        print("Agora inicie a API e execute: python -m scripts.conferir_api")


if __name__ == "__main__":
    main()
