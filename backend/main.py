"""Consultas aos dados tratados armazenados no MongoDB Atlas."""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from dotenv import load_dotenv

# Carrega conexao LOCAL; nenhum segredo deve ficar no codigo ou no GitHub.
load_dotenv(".env.atlas", override=False)

app = FastAPI(title='Campinas em Movimento | API', version='1.1')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['GET'],
    allow_headers=['*'],
)
client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017'), serverSelectionTimeoutMS=4000)
db = client[os.getenv('MONGO_DB', 'campinas_em_movimento')]


def filtro_ano(ano):
    return {'ano': ano} if ano is not None else {}


def ids_por_ano(ano):
    """Veículos e pessoas têm id_sinistro, mas não têm campo ano."""
    return db.sinistros.distinct('_id', filtro_ano(ano)) if ano is not None else None


def filtro_vinculados(ids):
    return {'id_sinistro': {'$in': ids}} if ids is not None else {}


def grouped(coll, field, match=None, limit=30):
    pipeline = []
    if match:
        pipeline.append({'$match': match})
    pipeline.extend([
        {'$group': {'_id': f'${field}', 'total': {'$sum': 1}}},
        {'$sort': {'total': -1}},
        {'$limit': limit},
    ])
    return [
        {
            'categoria': x['_id'] if x['_id'] is not None else 'Não informado',
            'total': x['total'],
        }
        for x in db[coll].aggregate(pipeline)
    ]


@app.get('/api/health')
def health():
    try:
        client.admin.command('ping')
        return {'status': 'ok', 'sinistros': db.sinistros.estimated_document_count()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'MongoDB indisponível: {type(exc).__name__}')


@app.get('/api/anos')
def anos():
    """Anos que realmente existem na coleção de sinistros."""
    encontrados = db.sinistros.distinct('ano')
    return {'anos': sorted({int(x) for x in encontrados if isinstance(x, (int, float)) and 1900 <= x <= 2100})}


@app.get('/api/overview')
def overview(ano: int | None = Query(default=None, ge=1900, le=2100)):
    ids = ids_por_ano(ano)
    filtro_relacionados = filtro_vinculados(ids)
    frota = list(db.frota.aggregate([
        {'$group': {'_id': None, 'total': {'$sum': '$quantidade'}}}
    ]))
    return {
        'sinistros': db.sinistros.count_documents(filtro_ano(ano)),
        'veiculos_envolvidos': db.veiculos.count_documents(filtro_relacionados),
        'pessoas': db.pessoas.count_documents(filtro_relacionados),
        'frota_set_2026': frota[0]['total'] if frota else 0,
        'periodo_sinistros': str(ano) if ano is not None else 'todos os anos importados',
        'periodo_frota': 'setembro/2026',
        'aviso': 'Sinistros e frota são de períodos distintos. A frota não é a quantidade de veículos envolvidos.',
    }


@app.get('/api/charts')
def charts(ano: int | None = Query(default=None, ge=1900, le=2100)):
    filtro = filtro_ano(ano)
    ids = ids_por_ano(ano)
    vinculados = filtro_vinculados(ids)

    mensal = list(db.sinistros.aggregate([
        {'$match': {**filtro, 'mes': {'$gte': 1, '$lte': 12}}},
        {'$group': {'_id': '$mes', 'total': {'$sum': 1}}},
        {'$sort': {'_id': 1}},
    ]))
    horarios = list(db.sinistros.aggregate([
        {'$match': {**filtro, 'hora': {'$gte': 0, '$lte': 23}}},
        {'$group': {'_id': '$hora', 'total': {'$sum': 1}}},
        {'$sort': {'_id': 1}},
    ]))
    semana = list(db.sinistros.aggregate([
        {'$match': {**filtro, 'dia_semana_num': {'$gte': 0, '$lte': 6}}},
        {'$group': {'_id': '$dia_semana_num', 'total': {'$sum': 1}}},
        {'$sort': {'_id': 1}},
    ]))
    frota = list(db.frota.aggregate([
        {'$sort': {'quantidade': -1}},
        {'$project': {'_id': 0, 'categoria': '$tipo_veiculo', 'total': '$quantidade'}},
    ]))

    return {
        'mensal': [{'mes': x['_id'], 'total': x['total']} for x in mensal],
        'horarios': [{'hora': x['_id'], 'total': x['total']} for x in horarios],
        'semana': [{'dia': x['_id'], 'total': x['total']} for x in semana],
        'tipos': grouped('sinistros', 'tipo_sinistro', filtro, limit=12),
        'gravidade': grouped('pessoas', 'gravidade', vinculados, limit=12),
        'veiculos': grouped('veiculos', 'tipo_veiculo', vinculados, limit=12),
        'vias': grouped('sinistros', 'logradouro', {**filtro, 'logradouro': {'$ne': 'Não informado'}}, limit=12),
        'frota': frota,
    }


@app.get('/api/grafo')
def grafo(ano: int | None = Query(default=None, ge=1900, le=2100)):
    # Relaciona os veículos aos sinistros pelo id_sinistro.
    pipeline = [
        {'$lookup': {'from': 'sinistros', 'localField': 'id_sinistro', 'foreignField': '_id', 'as': 'ocorrencia'}},
        {'$unwind': '$ocorrencia'},
    ]
    if ano is not None:
        pipeline.append({'$match': {'ocorrencia.ano': ano}})
    pipeline.extend([
        {'$group': {'_id': {'sinistro': '$ocorrencia.tipo_sinistro', 'veiculo': '$tipo_veiculo'}, 'total': {'$sum': 1}}},
        {'$sort': {'total': -1}},
        {'$limit': 35},
    ])
    arestas = [
        {'origem': x['_id']['sinistro'], 'destino': x['_id']['veiculo'], 'peso': x['total']}
        for x in db.veiculos.aggregate(pipeline)
    ]
    return {
        'arestas': arestas,
        'definicao': 'Quantidade de registros de veículos associada a cada tipo de sinistro. Um sinistro pode ter mais de um veículo.',
    }


@app.get('/api/meta')
def meta():
    last = list(db.importacoes.find({}, {'_id': 0, 'data_utc': 1, 'estatisticas': 1}).sort('data_utc', -1).limit(1))
    if last and last[0].get('data_utc'):
        last[0]['data_utc'] = last[0]['data_utc'].isoformat()
    return {'ultima_importacao': last[0] if last else None, 'colecoes': db.list_collection_names()}
