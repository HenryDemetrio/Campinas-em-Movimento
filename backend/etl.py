"""Tratamento reproduzível de bases oficiais. Não inventa dados ausentes."""
from __future__ import annotations
import re
import unicodedata
from pathlib import Path
import pandas as pd

ANO = 2025
CIDADE = 'CAMPINAS'
CODIGO_IBGE = '3509502'


def norm(value: object) -> str:
    if value is None:
        return ''
    value = unicodedata.normalize('NFKD', str(value))
    value = ''.join(c for c in value if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+','_',value.lower()).strip('_')


def first(row, *keys):
    for key in keys:
        value = row.get(key)
        if pd.notna(value) and str(value).strip() and str(value).strip().lower() not in ('nan','none','null','na','-'):
            return str(value).strip()
    return None


def optional_number(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        n = float(str(value).strip().replace(',','.'))
        return n if -180 <= n <= 180 else None
    except (ValueError,TypeError):
        return None


def parse_date(value):
    if value is None: return None
    dt = pd.to_datetime(str(value), dayfirst=True, errors='coerce')
    if pd.isna(dt): return None
    return dt.to_pydatetime()


def parse_hour(value):
    if value is None: return None
    match = re.match(r'\s*(\d{1,2})(?::|h|\.)?(\d{2})?', str(value))
    if not match: return None
    hour = int(match.group(1))
    return hour if 0 <= hour <= 23 else None


def text_or_nd(value):
    return value if value else 'Não informado'


def load_csv(path: str | Path) -> pd.DataFrame:
    # Arquivos Infosiga da etapa anterior: ; e utf-8-sig; Senatran: , e utf-8-sig.
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f'Arquivo necessário não encontrado: {path}')
    with path.open('r',encoding='utf-8-sig') as f:
        first_line=f.readline()
    sep = ';' if first_line.count(';') > first_line.count(',') else ','
    df=pd.read_csv(path,sep=sep,encoding='utf-8-sig',dtype=str,low_memory=False)
    df.columns=[norm(col) for col in df.columns]
    return df


def clean_sinistros(df: pd.DataFrame):
    if 'id_sinistro' not in df.columns:
        raise ValueError('Sinistros: falta id_sinistro no CSV')
    results=[]; stats={'entrada':len(df),'ignorados_sem_id':0,'notificacoes_excluidas':0,'duplicados':0,'fora_de_2025':0}
    seen=set()
    for _, row in df.iterrows():
        sid=first(row,'id_sinistro')
        if not sid:stats['ignorados_sem_id']+=1;continue
        if sid in seen:stats['duplicados']+=1;continue
        dt=parse_date(first(row,'data_sinistro'))
        ano=first(row,'ano_sinistro')
        if dt and dt.year != ANO:stats['fora_de_2025']+=1;continue
        if not dt and ano and str(ANO) not in ano:stats['fora_de_2025']+=1;continue
        if not dt:stats.setdefault('sem_data',0);stats['sem_data']+=1
        tipo_registro=first(row,'tipo_registro')
        if tipo_registro and 'notific' in norm(tipo_registro):
            stats['notificacoes_excluidas']+=1;continue
        seen.add(sid)
        hora=parse_hour(first(row,'hora_sinistro'))
        lat=optional_number(first(row,'latitude','lat'))
        lon=optional_number(first(row,'longitude','long','lng'))
        if lat is not None and not -23.5 <= lat <= -22.4:lat=None
        if lon is not None and not -48.1 <= lon <= -46.4:lon=None
        doc={
            '_id':sid,'id_sinistro':sid,'data':dt,'ano':dt.year if dt else ANO,
            'mes':dt.month if dt else None,'dia_semana_num':dt.weekday() if dt else None,
            'hora':hora,'periodo':('Madrugada' if hora < 6 else 'Manhã' if hora < 12 else 'Tarde' if hora < 18 else 'Noite') if hora is not None else 'Não informado',
            'tipo_sinistro':text_or_nd(first(row,'tp_sinistro_primario','tipo_sinistro_primario','tipo_sinistro','natureza_sinistro')),
            'tipo_registro':text_or_nd(tipo_registro),
            'tipo_via':text_or_nd(first(row,'tipo_via','circunscricao_via')),
            'logradouro':text_or_nd(first(row,'logradouro','nome_logradouro','via')),
            'latitude':lat,'longitude':lon,'municipio':'CAMPINAS', 'fonte':'Infosiga/Detran-SP'
        }
        results.append(doc)
    stats['saida']=len(results)
    return results,stats


def clean_veiculos(df, valid_ids: set):
    if 'id_sinistro' not in df.columns:raise ValueError('Veículos: falta id_sinistro')
    results=[];seen=set(); sem_chave=0
    for idx,row in df.iterrows():
        sid=first(row,'id_sinistro')
        if sid not in valid_ids:continue
        vid=first(row,'id_veiculo')
        if not vid:
            sem_chave+=1
            # Chave técnica rastreável, não um ID alegadamente publicado pela fonte
            vid=f'LINHA_ORIGEM_{idx+2}'
        _id=f'{sid}::{vid}'
        if _id in seen:continue
        seen.add(_id)
        results.append({'_id':_id,'id_sinistro':sid,'id_veiculo_origem':first(row,'id_veiculo'),
            'tipo_veiculo':text_or_nd(first(row,'tipo_veiculo','tipo_do_veiculo')),
            'ano_fabricacao':first(row,'ano_fab','ano_fabricacao'),'fonte':'Infosiga/Detran-SP'})
    return results,{'entrada':len(df),'saida':len(results),'id_veiculo_ausente':sem_chave}


def clean_pessoas(df, valid_ids: set):
    if 'id_sinistro' not in df.columns:raise ValueError('Pessoas: falta id_sinistro')
    results=[];seen=set(); sem_chave=0
    for idx,row in df.iterrows():
        sid=first(row,'id_sinistro')
        if sid not in valid_ids:continue
        pid=first(row,'id_pessoa')
        if not pid:
            sem_chave+=1;pid=f'LINHA_ORIGEM_{idx+2}'
        _id=f'{sid}::{pid}'
        if _id in seen:continue
        seen.add(_id)
        age=first(row,'idade','idade_vitima')
        try:idade=int(float(age)) if age else None
        except ValueError:idade=None
        if idade is not None and not (0<=idade<=120):idade=None
        results.append({'_id':_id,'id_sinistro':sid,'id_pessoa_origem':first(row,'id_pessoa'),
            'gravidade':text_or_nd(first(row,'gravidade_lesao','gravidade')),
            'sexo':text_or_nd(first(row,'sexo','sexo_vitima')),'idade':idade,
            'meio_locomocao':text_or_nd(first(row,'modo_transporte_vitima','meio_locomocao','meio_de_locomocao')),
            'fonte':'Infosiga/Detran-SP'})
    return results,{'entrada':len(df),'saida':len(results),'id_pessoa_ausente':sem_chave}


def clean_frota(df):
    if 'tipo_veiculo' in df.columns and 'quantidade' in df.columns:
        frame=df.copy()
    else:
        # aceita layout largura com 21 tipos, sem confundir TOTAL com categoria
        if 'total' not in df.columns:
            raise ValueError('Senatran: são necessárias colunas TOTAL ou TIPO_VEICULO/QUANTIDADE')
        frame=df.melt(id_vars=[c for c in ['uf','municipio'] if c in df],
                      value_vars=[c for c in df.columns if c not in ('uf','municipio','total')],
                      var_name='tipo_veiculo',value_name='quantidade')
    if 'municipio' in frame:
        frame=frame[frame['municipio'].map(norm)=='campinas']
    if 'uf' in frame:
        frame=frame[frame['uf'].str.upper().str.strip()=='SP']
    results=[];seen=set();total=0
    for _,row in frame.iterrows():
        typ=norm(row.get('tipo_veiculo',''))
        if not typ or typ=='total' or typ in seen:continue
        val=str(row.get('quantidade','')).strip().replace('.','').replace(',','.')
        try:quant=int(float(val))
        except (ValueError,TypeError):continue
        if quant<0:continue
        seen.add(typ);total+=quant
        results.append({'_id':f'2026-09::{typ}','tipo_veiculo':typ.replace('_',' ').title(),
                        'quantidade':quant,'competencia':'2026-09','municipio':'CAMPINAS',
                        'fonte':'Senatran/Ministério dos Transportes'})
    return results,{'entrada':len(df),'tipos':len(results),'soma_categorias':total}


def prepare_data(folder):
    folder=Path(folder)
    files={
        'sinistros':folder/'infosiga_sinistros_campinas_2025.csv',
        'veiculos':folder/'infosiga_veiculos_campinas_2025.csv',
        'pessoas':folder/'infosiga_pessoas_campinas_2025.csv',
    }
    frota_types=folder/'senatran_frota_por_tipo_campinas_2026.csv'
    frota_wide=folder/'senatran_frota_campinas_setembro_2026.csv'
    if not frota_types.exists() and not frota_wide.exists():
        raise FileNotFoundError(f'Senatran ausente: coloque {frota_types.name} ou {frota_wide.name} em {folder}')
    raw={k:load_csv(v) for k,v in files.items()}
    s,ss=clean_sinistros(raw['sinistros'])
    if not s:raise ValueError('Nenhum sinistro confirmado com id válido. Reveja filtros/cabeçalhos.')
    ids={x['_id'] for x in s}
    v,vs=clean_veiculos(raw['veiculos'],ids)
    p,ps=clean_pessoas(raw['pessoas'],ids)
    f,fs=clean_frota(load_csv(frota_types if frota_types.exists() else frota_wide))
    if not f:raise ValueError('Nenhuma categoria de frota Senatran válida')
    return {'sinistros':s,'veiculos':v,'pessoas':p,'frota':f},{'sinistros':ss,'veiculos':vs,'pessoas':ps,'frota':fs}
