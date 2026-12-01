"""Importação idempotente para MongoDB. Coleções são substituídas apenas após validação."""
import argparse
import json
import os
from pathlib import Path
from datetime import datetime,timezone
from .etl import prepare_data


def import_all(folder, uri=None):
    from pymongo import MongoClient, InsertOne, ASCENDING
    docs, stats=prepare_data(folder)
    mongo_url=uri or os.getenv('MONGO_URI','mongodb://localhost:27017')
    client=MongoClient(mongo_url,serverSelectionTimeoutMS=9000)
    client.admin.command('ping')
    db=client[os.getenv('MONGO_DB','campinas_em_movimento')]
    # Substituição de dados em coleções temporárias, para evitar meia carga em caso de falha
    names=['sinistros','veiculos','pessoas','frota']
    for name in names:
        tmp=f'_import_{name}'
        db.drop_collection(tmp)
        if docs[name]:
            db[tmp].insert_many(docs[name],ordered=False)
        if name=='sinistros':
            db[tmp].create_index([('ano',ASCENDING),('mes',ASCENDING)])
            db[tmp].create_index('hora')
            db[tmp].create_index('tipo_sinistro')
            db[tmp].create_index('logradouro')
        if name in ('pessoas','veiculos'):
            db[tmp].create_index('id_sinistro')
        if name=='pessoas':db[tmp].create_index('gravidade')
        if name=='veiculos':db[tmp].create_index('tipo_veiculo')
        if name=='frota':db[tmp].create_index('competencia')
    # Rename trocando coleções originais; pequena janela no carregamento de cada coleção.
    for name in names:
        db[f'_import_{name}'].rename(name,dropTarget=True)
    db['importacoes'].insert_one({'data_utc':datetime.now(timezone.utc),'estatisticas':stats,'diretorio':str(Path(folder))})
    print(json.dumps(stats,ensure_ascii=False,indent=2,default=str))
    print(f'[OK] 4 coleções atualizadas em {db.name}')
    return stats

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data-dir',default='dados')
    a=p.parse_args()
    import_all(a.data_dir)
