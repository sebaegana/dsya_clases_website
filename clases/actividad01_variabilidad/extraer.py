import glob
import json
import pathlib
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
base = pathlib.Path(__file__).resolve().parent
NIVELES = ['Decision', 'Objective', 'Alternatives', 'Uncertainty', 'Models', 'Data', 'Action']


def celdas(linea):
    return [c.strip() for c in linea.strip().strip('|').split('|')]


def estados(texto):
    res = {}
    for linea in texto.split('\n'):
        if not linea.startswith('|'):
            continue
        c = celdas(linea)
        if len(c) != 4:
            continue
        for n in NIVELES:
            if re.fullmatch(rf'\**\s*(\d\.\s*)?{n}\**', c[0]):
                m = re.findall(r'verde|amarillo|rojo', c[3], re.I)
                if m:
                    res[n] = '/'.join(x.capitalize() for x in m)
    return res


def top3(texto):
    m = re.search(r'^#+ .*(3|tres) mayores riesgos.*$', texto, re.M | re.I)
    if not m:
        return []
    resto = texto[m.end():]
    fin = re.search(r'^## ', resto, re.M)
    seccion = resto[:fin.start()] if fin else resto
    items = []
    filas = [celdas(l) for l in seccion.split('\n') if re.match(r'\|\s*\**\d', l)]
    if filas:
        for c in filas:
            clase = next((x for x in c[2:] if re.search(r'bloqueante|moderado|menor', x, re.I)), '')
            items.append((c[1], clase))
    else:
        lineas = seccion.split('\n')
        for i, l in enumerate(lineas):
            if re.match(r'(#{3,4}\s*|\*\*\s*)?\**[1-3][.)]\s', l):
                bloque = l
                if not re.search(r'bloqueante|moderado|menor', l, re.I) and i + 1 < len(lineas):
                    bloque += ' ' + lineas[i + 1]
                items.append((l, bloque))
    salida = []
    for titulo, clase in items[:3]:
        k = re.search(r'bloqueante|moderado|menor', clase, re.I)
        titulo = re.sub(r'(bloqueante|moderado|menor).*$', '', titulo, flags=re.I)
        titulo = re.sub(r'^[#*\s]*[1-3][.)]\s*|\*|⛔|🚫|🔴|🟠|🟡', '', titulo).strip(' :—-–.|(')
        salida.append((titulo, k.group(0).capitalize() if k else 'Sin clasificar'))
    return salida


# Tema de cada riesgo según su título (se toma la primera regla que coincide)
TEMAS = [
    ('Data leakage', r'leakage|fuga|fecha de corte|posterior'),
    ('Métrica y validación', r'accuracy|desempeño|métrica|validación aleatoria|validado|evidencia|supere|mejore|split|94'),
    ('Despliegue sin controles', r'reemplaz|producción|control|riesgo operacional|monitoreo|gobierno|despliegue|lanzamiento|implementa|independiente|externa|rollback'),
    ('Decisión u objetivo sin definir', r'decisión|objetivo|acción'),
    ('Sesgo o representatividad', r'sesgo|represent|equidad|aprobados'),
]


def tema(titulo):
    for nombre, patron in TEMAS:
        if re.search(patron, titulo, re.I):
            return nombre
    return 'Otro'


# Hallazgos buscados en cualquier parte de la respuesta
HALLAZGOS = {
    'Leakage: castigo contable': r'castig',
    '94% = predecir que nadie incumple': r'(nadie|ning[uú]n\w*)[^.\n]{0,60}(incumpl|moros|pag)|(incumpl|moros)[^.\n]{0,40}(nadie|ning[uú]n)',
    'Validación aleatoria, no temporal': r'fuera de (tiempo|muestra temporal)|out.of.time|temporal',
    'Sin comparación con las reglas actuales': r'(compar|supera|l[ií]nea base|baseline)[^\n]{0,80}regla|regla[^\n]{0,80}(compar|l[ií]nea base|baseline)',
    'Solo créditos aprobados': r'aprobad',
    'Equidad / grupos afectados': r'equidad|sesgo hist|grupos|discrimin|justas',
    'La cobranza no necesariamente cambia la conducta': r'uplift|causal|grupo de control|cambia el comportamiento|respond[ae] a la (cobranza|gestión)',
}

filas = []
for f in sorted(glob.glob(str(base / 'corridas' / '*.json'))):
    d = json.load(open(f, encoding='utf-8'))
    t = d['result']
    riesgos = top3(t)
    filas.append({
        'corrida': int(pathlib.Path(f).stem),
        'estados': estados(t),
        'riesgos': [{'titulo': a, 'tema': tema(a), 'clase': b} for a, b in riesgos],
        'hallazgos': {k: bool(re.search(p, t, re.I)) for k, p in HALLAZGOS.items()},
        'palabras': len(t.split()),
    })

(base / 'resultados.json').write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding='utf-8')
print('corridas', len(filas))
print('niveles leídos', Counter(len(x['estados']) for x in filas))
print('riesgos leídos', Counter(len(x['riesgos']) for x in filas))
for n in NIVELES:
    print(n, Counter(x['estados'].get(n, '?') for x in filas))
print(Counter((r['tema'], r['clase']) for x in filas for r in x['riesgos']))
for k in HALLAZGOS:
    print(sum(x['hallazgos'][k] for x in filas), k)
for tm in [t[0] for t in TEMAS] + ['Otro']:
    c = Counter(r['titulo'] for x in filas for r in x['riesgos'] if r['tema'] == tm)
    print('=====', tm, sum(c.values()))
    for k, v in c.most_common():
        print(f'   {v} {k[:150]}')
