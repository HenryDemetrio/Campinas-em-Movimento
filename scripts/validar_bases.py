"""Inspeciona os arquivos locais e imprime estatísticas antes de ligar o MongoDB."""
import json
from pathlib import Path
from backend.etl import prepare_data

if __name__=='__main__':
    dados,stats=prepare_data(Path('dados'))
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    print('Coleções preparadas:', {name:len(rows) for name,rows in dados.items()})
    print('IDs de sinistros distintos:',len({x['_id'] for x in dados['sinistros']}))
    print('Frota por categorias:',sum(v['quantidade'] for v in dados['frota']))
