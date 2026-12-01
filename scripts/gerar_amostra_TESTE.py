"""Gera dataset ARTIFICIAL APENAS PARA TESTAR. JAMAIS usar no relatório como dado real."""
from pathlib import Path
import pandas as pd
import argparse
p=argparse.ArgumentParser();p.add_argument('--output',default='tests/amostra_artificial');a=p.parse_args()
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
s=[];v=[];p=[]
for i in range(1,31):
    sid=f'FAKE-{i:03d}'
    s.append({'id_sinistro':sid,'data_sinistro':f'{(i%28)+1:02d}/{(i%12)+1:02d}/2025',
              'hora_sinistro':f'{(i*3)%24:02d}:20','tipo_sinistro_primario':['COLISAO','ATROPELAMENTO','CHOQUE'][i%3],
              'tipo_registro':'SINISTRO NÃO FATAL','logradouro':f'AVENIDA TESTE {i%4}'})
    v.append({'id_sinistro':sid,'id_veiculo':f'VEIC-{i}',
              'tipo_veiculo':['AUTOMOVEL','MOTOCICLETA','ONIBUS'][i%3]})
    p.append({'id_sinistro':sid,'id_pessoa':f'PESS-{i}',
              'gravidade_lesao':['LEVE','GRAVE','ILESO'][i%3],'sexo':'NÃO INFORMADO'})
pd.DataFrame(s).to_csv(out/'infosiga_sinistros_campinas_2025.csv',sep=';',index=False,encoding='utf-8-sig')
pd.DataFrame(v).to_csv(out/'infosiga_veiculos_campinas_2025.csv',sep=';',index=False,encoding='utf-8-sig')
pd.DataFrame(p).to_csv(out/'infosiga_pessoas_campinas_2025.csv',sep=';',index=False,encoding='utf-8-sig')
pd.DataFrame({'UF':['SP','SP'],'MUNICIPIO':['CAMPINAS','CAMPINAS'],
              'TIPO_VEICULO':['AUTOMOVEL','MOTOCICLETA'],'QUANTIDADE':[500,300]}).to_csv(
              out/'senatran_frota_por_tipo_campinas_2026.csv',index=False,encoding='utf-8-sig')
print('AMOSTRA ARTIFICIAL. NÃO ENTREGAR COMO DADOS OFICIAIS. Arquivos:',out)
