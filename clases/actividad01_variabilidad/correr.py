import json
import pathlib
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

base = pathlib.Path(__file__).resolve().parent
prompt = (base / 'prompt.txt').read_bytes()
salida = base / 'corridas'
salida.mkdir(exist_ok=True)
(base / 'vacio').mkdir(exist_ok=True)
cmd = [shutil.which('claude'), '-p', '--safe-mode', '--tools', '', '--strict-mcp-config',
       '--no-session-persistence', '--model', 'claude-sonnet-5-5',
       '--system-prompt', 'Eres un asistente útil.', '--output-format', 'json']


def correr(i):
    destino = salida / f'{i:03}.json'
    if destino.exists():
        return True
    for _ in range(3):
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, timeout=300, cwd=base / 'vacio')
            d = json.loads(r.stdout.decode('utf-8'))
            if not d.get('is_error') and d.get('result'):
                destino.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
                print(i, 'ok', flush=True)
                return True
            print(i, 'error', str(d.get('result'))[:200], flush=True)
        except Exception as e:
            print(i, 'excepcion', repr(e)[:200], flush=True)
    return False


with ThreadPoolExecutor(max_workers=5) as ex:
    hechos = sum(ex.map(correr, range(1, 101)))
print('completadas', hechos)
