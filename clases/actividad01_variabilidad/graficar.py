"""Gráficos de variabilidad a partir de corridas/, codigos/ y resultados.json."""
import glob
import json
import pathlib
import re
import statistics
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

base = pathlib.Path(__file__).resolve().parent
res = json.loads((base / 'resultados.json').read_text(encoding='utf-8'))
textos = {int(pathlib.Path(f).stem): json.loads(pathlib.Path(f).read_text(encoding='utf-8'))['result']
          for f in glob.glob(str(base / 'corridas' / '*.json'))}
codigos = {int(pathlib.Path(f).stem): json.loads(pathlib.Path(f).read_text(encoding='utf-8'))['codigos']
           for f in glob.glob(str(base / 'codigos' / '*.json'))}
N = len(textos)
assert N == len(codigos) == len(res)

AZUL, VERDE, ROJO, GRIS, AMBAR = '#2F6DA3', '#2E8B57', '#C0392B', '#8A949E', '#E0A526'
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                     'font.family': 'DejaVu Sans'})


def guardar(fig, nombre):
    fig.savefig(base / f'{nombre}.png', dpi=200, bbox_inches='tight')
    plt.close(fig)


# 1. Semáforo por nivel
niveles = ['Decision', 'Objective', 'Alternatives', 'Uncertainty', 'Models', 'Data', 'Action']
fig, ax = plt.subplots(figsize=(8, 3.8))
izq = [0] * len(niveles)
for estado, color, trama in [('Verde', VERDE, ''), ('Amarillo', AMBAR, '///'), ('Rojo', ROJO, '')]:
    v = [sum(r['estados'].get(n) == estado for r in res) for n in niveles]
    ax.barh(niveles, v, left=izq, color=color, label=estado, hatch=trama, edgecolor='white')
    for i, x in enumerate(v):
        if x >= 6:
            ax.text(izq[i] + x / 2, i, str(x), ha='center', va='center', color='white', fontweight='bold')
    izq = [a + b for a, b in zip(izq, v)]
ax.invert_yaxis()
ax.set_xlim(0, N)
ax.set_xlabel(f'corridas (de {N})')
ax.legend(ncol=3, loc='lower center', bbox_to_anchor=(0.5, 1.0), frameon=False)
guardar(fig, 'g1_semaforo')

# 2. Posición de cada riesgo en el top 3
temas = ['Data leakage', 'Métrica y validación', 'Despliegue sin controles', 'Otro']
for r in res:
    for x in r['riesgos']:
        # Títulos como "Evaluación sin validez" pertenecen a métrica y validación
        if x['tema'] == 'Otro' and re.match(r'Evaluación', x['titulo']):
            x['tema'] = 'Métrica y validación'
fig, ax = plt.subplots(figsize=(8, 3.2))
izq = [0] * len(temas)
for pos, color in [(0, '#17466E'), (1, AZUL), (2, '#8DB5D9')]:
    v = [sum(len(r['riesgos']) > pos and r['riesgos'][pos]['tema'] == t for r in res) for t in temas]
    ax.barh(temas, v, left=izq, color=color, label=f'{pos + 1}.º lugar', edgecolor='white')
    for i, x in enumerate(v):
        if x >= 6:
            ax.text(izq[i] + x / 2, i, str(x), ha='center', va='center',
                    color='white' if pos < 2 else 'black', fontweight='bold')
    izq = [a + b for a, b in zip(izq, v)]
for i, x in enumerate(izq):
    ax.text(x + 1, i, str(x), va='center')
ax.invert_yaxis()
ax.set_xlim(0, N + 8)
ax.set_xlabel(f'corridas en que está entre los 3 mayores riesgos')
ax.legend(ncol=3, loc='lower center', bbox_to_anchor=(0.5, 1.0), frameon=False)
guardar(fig, 'g2_top3')

# 3. Frecuencia de cada idea
ETIQUETAS = {
    'define_incumplimiento': 'No se define "incumplimiento"',
    'accuracy_trivial': '94% = no detectar a nadie',
    'leakage_castigo': 'Leakage: castigo contable',
    'leakage_atraso_cuotas': 'Leakage: atraso / cuotas pagadas',
    'validacion_temporal': 'Falta validación temporal',
    'comparar_reglas': 'No se compara con las reglas',
    'solo_aprobados': 'Solo créditos aprobados',
    'equidad_grupos': 'Equidad / grupos afectados',
    'cobranza_pasada': 'La cobranza pasada altera los datos',
    'efecto_causal': 'Predecir no garantiza evitar la mora',
    'capacidad_cobranza': 'Capacidad de cobranza',
    'piloto_sombra': 'Piloto o ejecución en paralelo',
    'monitoreo_reversa': 'Monitoreo y reversión',
    'pandemia_ciclo': 'Pandemia / ciclo económico',
    'brecha_temporal': 'Datos hasta 2024: ¿siguen vigentes?',
    'clientes_repetidos': 'Operaciones no son clientes',
    'explicabilidad': 'Explicabilidad',
    'reentrenamiento': 'Reentrenamiento periódico',
    'regulacion': 'Regulación o normativa',
}
cuenta = {k: sum(c[k] for c in codigos.values()) for k in ETIQUETAS}
# El codificador confundía "reentrenar" (una vez) con reentrenamiento periódico: conteo literal
cuenta['reentrenamiento'] = sum(bool(re.search('reentrenamiento', t, re.I)) for t in textos.values())
orden = sorted(ETIQUETAS, key=lambda k: cuenta[k], reverse=True)
fig, ax = plt.subplots(figsize=(8, 6.4))
colores = [AZUL if cuenta[k] >= 95 else (AMBAR if cuenta[k] >= 50 else ROJO) for k in orden]
ax.barh([ETIQUETAS[k] for k in orden], [cuenta[k] for k in orden], color=colores)
for i, k in enumerate(orden):
    ax.text(cuenta[k] + 1, i, str(cuenta[k]), va='center')
ax.invert_yaxis()
ax.set_xlim(0, N + 8)
ax.set_xlabel(f'corridas que mencionan la idea (de {N})')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=AZUL, label='casi siempre (95 o más)'), Patch(color=AMBAR, label='a veces (50 a 94)'),
                   Patch(color=ROJO, label='rara vez (menos de 50)')],
          ncol=3, loc='lower center', bbox_to_anchor=(0.3, 1.0), frameon=False, fontsize=10)
guardar(fig, 'g3_ideas')

# 4. Forma de las respuestas
palabras = [r['palabras'] for r in res]
n_ideas = [sum(bool(re.search('reentrenamiento', textos[i], re.I)) if k == 'reentrenamiento' else codigos[i][k]
               for k in ETIQUETAS) for i in textos]
fig, (a, b) = plt.subplots(1, 2, figsize=(8, 3.2))
a.hist(palabras, bins=14, color=AZUL, edgecolor='white')
a.set_xlabel('palabras por respuesta')
a.set_ylabel('corridas')
c = Counter(n_ideas)
b.bar(sorted(c), [c[k] for k in sorted(c)], color=GRIS, edgecolor='white')
b.set_xlabel(f'ideas por respuesta (de {len(ETIQUETAS)})')
b.set_xticks(range(min(c), max(c) + 1))
fig.tight_layout()
guardar(fig, 'g4_forma')

firmas = Counter(tuple(r['estados'][n] for n in niveles) for r in res)
print('palabras min/mediana/max', min(palabras), statistics.median(palabras), max(palabras))
print('ideas min/mediana/max', min(n_ideas), statistics.median(n_ideas), max(n_ideas))
print('semáforo más repetido', firmas.most_common(1)[0][1], 'combinaciones distintas', len(firmas))
print('ordenes distintos del top3', Counter(tuple(x['tema'] for x in r['riesgos']) for r in res).most_common())
print('todos bloqueantes', sum(len(r['riesgos']) == 3 and all(x['clase'] == 'Bloqueante' for x in r['riesgos']) for r in res))
print('no bloqueantes', [(r['corrida'], x['titulo'], x['clase']) for r in res for x in r['riesgos'] if x['clase'] != 'Bloqueante'])
print('mencionan 2026', sum('2026' in t for t in textos.values()))
print({k: cuenta[k] for k in orden})
