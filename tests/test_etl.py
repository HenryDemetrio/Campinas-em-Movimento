from pathlib import Path
import pandas as pd
from backend.etl import clean_sinistros,clean_pessoas,clean_veiculos,clean_frota,parse_hour,parse_date,prepare_data

def test_horario():
    assert parse_hour('14:30')==14
    assert parse_hour('25:00') is None
    assert parse_hour(None) is None

def test_data():
    assert parse_date('04/11/2025').month == 11
    assert parse_date('') is None

def test_sinistros_tira_notificacao_duplicata():
    df=pd.DataFrame({'id_sinistro':['1','1','2','3'], 'data_sinistro':['01/01/2025']*4,
                     'tipo_registro':['SINISTRO FATAL','SINISTRO FATAL','NOTIFICACAO','SINISTRO NÃO FATAL']})
    docs,stats=clean_sinistros(df)
    assert len(docs)==2
    assert stats['notificacoes_excluidas']==1
    assert stats['duplicados']==1

def test_veiculo_nao_multiplica_sinistro():
    df=pd.DataFrame({'id_sinistro':['1','1','2'],'id_veiculo':['v1','v2','v3']})
    docs,_=clean_veiculos(df,{'1'})
    assert len(docs)==2 and all(d['id_sinistro']=='1' for d in docs)

def test_frota_total_ignorado():
    df=pd.DataFrame({'uf':['SP'],'municipio':['CAMPINAS'],'total':['100'],'automovel':['80'],'moto':['20']})
    docs,stats=clean_frota(df)
    assert stats['soma_categorias']==100 and len(docs)==2

def test_amostra_artificial():
    folder=Path('tests/amostra_artificial')
    if not folder.exists():return
    docs,stats=prepare_data(folder)
    assert len(docs['sinistros'])==30
    assert len(docs['veiculos'])==30
    assert len(docs['pessoas'])==30
    assert stats['frota']['soma_categorias']==800


def test_sinistro_tipo_real_infosiga():
    df=pd.DataFrame({
        'id_sinistro':['123'],
        'data_sinistro':['11/03/2025'],
        'tipo_registro':['SINISTRO NAO FATAL'],
        'tp_sinistro_primario':['COLISAO'],
        'hora_sinistro':['17:40'],
        'latitude':['-22,8912342'],
        'longitude':['-47,0401539'],
    })
    docs,_=clean_sinistros(df)
    assert docs[0]['tipo_sinistro']=='COLISAO'
    assert docs[0]['hora']==17
    assert docs[0]['latitude'] is not None
    assert docs[0]['longitude'] is not None

def test_pessoa_transporte_real_infosiga():
    df=pd.DataFrame({'id_sinistro':['123'], 'id_pessoa':['p1'],
        'modo_transporte_vitima':['MOTOCICLETA'],'gravidade_lesao':['GRAVE']})
    docs,_=clean_pessoas(df, {'123'})
    assert docs[0]['meio_locomocao']=='MOTOCICLETA'
    assert docs[0]['gravidade']=='GRAVE'
