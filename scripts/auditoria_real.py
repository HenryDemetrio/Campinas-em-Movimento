"""Audita os CSVs reais (Infosiga/Senatran) antes da importação MongoDB.

Executar na raiz do projeto:
    python -m scripts.auditoria_real
"""
from pathlib import Path
from collections import Counter
from datetime import date
import json
from backend.etl import load_csv, prepare_data

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / 'dados'
SAIDA = RAIZ / 'docs' / 'VALIDACAO_BASES_REAIS.md'


def run():
    docs, stats = prepare_data(PASTA)
    sinistros = docs['sinistros']
    pessoas = docs['pessoas']
    veiculos = docs['veiculos']
    frota = docs['frota']
    ids = {s['_id'] for s in sinistros}
    assert len(ids) == len(sinistros), 'IDs repetidos nos sinistros tratados'
    assert all(x['id_sinistro'] in ids for x in pessoas + veiculos), 'Pessoa/veículo órfão'
    assert all(x['ano'] == 2025 for x in sinistros), 'Ano inválido'
    assert len(frota) >= 3, 'Frota sem categorias suficientes'
    assert sum(x['quantidade'] for x in frota) == 1037057, 'Frota difere do valor da fonte'
    n_tipados = sum(s['tipo_sinistro'] != 'Não informado' for s in sinistros)
    assert n_tipados > 0.90 * len(sinistros), 'Problema no mapeamento do tipo de sinistro'
    frota_wide = load_csv(PASTA / 'senatran_frota_campinas_setembro_2026.csv')
    declarado = int(frota_wide.loc[0, 'total'])
    assert declarado == sum(x['quantidade'] for x in frota), 'Divergência no total da frota'
    contagens_tipos = Counter(s['tipo_sinistro'] for s in sinistros)
    contagens_gravidade = Counter(p['gravidade'] for p in pessoas)
    coords = sum(s['latitude'] is not None and s['longitude'] is not None for s in sinistros)
    datas = [s['data'] for s in sinistros if s['data'] is not None]
    tipos_registro = Counter(s['tipo_registro'] for s in sinistros)
    m = [
        '# Auditoria dos dados oficiais de Campinas', '',
        'Validação realizada por script Python (`python -m scripts.auditoria_real`) sobre os CSVs fornecidos pelo grupo.',
        'O resultado comprova o processamento dos CSVs; **não comprova por si só a execução do MongoDB, da API ou do frontend**.', '',
        '## Origem e escopo', '',
        '- Infosiga/Detran-SP: CSVs filtrados para Campinas, ano de 2025.',
        '- Senatran/Ministério dos Transportes: frota de Campinas, setembro de 2026.',
        '- Sinistros e frota são de períodos diferentes; não converter diretamente em taxa de risco.', '',
        '## Contagens antes e depois do tratamento', '',
        '| Dataset | Linhas de entrada | Registros após tratamento | Observações |',
        '|---|---:|---:|---|',
        f"| Sinistros | {stats['sinistros']['entrada']} | {len(sinistros)} | {stats['sinistros']['notificacoes_excluidas']} notificações excluídas; {stats['sinistros']['duplicados']} duplicatas |",
        f"| Veículos envolvidos | {stats['veiculos']['entrada']} | {len(veiculos)} | Apenas veículos associados aos sinistros selecionados |",
        f"| Pessoas registradas | {stats['pessoas']['entrada']} | {len(pessoas)} | Apenas pessoas relacionadas aos sinistros selecionados |",
        f"| Frota por tipo | {stats['frota']['entrada']} | {len(frota)} | Quantidade agregada de {sum(x['quantidade'] for x in frota):,} veículos |", '',
        f'- Datas dos sinistros tratados: {min(datas).date().isoformat()} a {max(datas).date().isoformat()}.',
        f'- Sinistros com coordenadas válidas: {coords} de {len(sinistros)}.',
        f'- Sinistros com tipo identificado: {n_tipados} de {len(sinistros)}.',
        '- Chaves de pessoas e veículos são vinculadas aos IDs de sinistros válidos.', '',
        '## Tipos de registros mantidos', '',
    ]
    for k, v in tipos_registro.most_common():m.append(f'- {k}: {v}')
    m += ['', '## Tipos principais de sinistro', '']
    for k, v in contagens_tipos.most_common():m.append(f'- {k}: {v}')
    m += ['', '## Gravidade dos registros de pessoas', '']
    for k, v in contagens_gravidade.most_common():m.append(f'- {k}: {v}')
    m += ['', '## Limitações e próximos testes', '',
        '- O total de pessoas **não é necessariamente** o total de vítimas; inclui ilesos.',
        '- O total de veículos envolvidos é diferente da frota municipal.',
        '- Nem todos os sinistros possuem veículos/pessoas associados ou coordenadas utilizáveis.',
        '- Ainda é necessário subir MongoDB, importar os documentos e testar os endpoints e as visualizações.',
    ]
    SAIDA.write_text('\n'.join(m) + '\n', encoding='utf-8')
    print('AUDITORIA DOS DADOS REAIS: OK')
    print('Registros tratados:', {k:len(v) for k,v in docs.items()})
    print('Tipos de sinistro:', dict(contagens_tipos))
    print('Gravidade das pessoas:', dict(contagens_gravidade))
    print('Relatório:', SAIDA)
    return docs, stats

if __name__ == '__main__':run()
