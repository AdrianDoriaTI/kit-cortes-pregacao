"""Gera o vídeo de uma edição. Uso: python ferramentas/renderizar.py <nome> [--fps 30|60] [--mbps 12] [--quadro 5]
Sai em midia/videos finais/ sem sobrescrever. --quadro T: gera só um rascunho e salva o quadro do segundo T."""
import json, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "motor"))
import servidor as m

a = sys.argv[1:]
op = {}
quadro = None
for chave in ("--fps", "--mbps", "--quadro"):
    if chave in a:
        k = a.index(chave)
        if chave == "--quadro":
            quadro = float(a[k + 1])
        else:
            op[chave[2:]] = int(a[k + 1])
        del a[k:k + 2]
if len(a) != 1:
    sys.exit(__doc__)
proj = json.loads((m.EDICOES / f"{a[0]}.json").read_text("utf-8"))
proj.update(op)
if quadro is not None:
    m.CACHE.mkdir(exist_ok=True)
    rasc, jpg = m.CACHE / "rascunho.mp4", m.CACHE / f"{a[0]}-quadro.jpg"
    subprocess.run(m.comando_render(proj, rasc)[0], cwd=m.CACHE, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(quadro), "-i", str(rasc), "-frames:v", "1", str(jpg)], check=True)
    sys.exit(print(jpg))
total = sum((c["fim"] - c["ini"]) / c.get("vel", 1) for c in proj["clipes"])
if proj.get("mbps"):
    print(f"{total:.0f} s, {proj.get('fps', 30)} fps, cerca de {(proj['mbps'] + .192) * total / 8:.0f} MB")
m.renderizar(a[0], op)
if m.render["estado"] != "pronto":
    sys.exit(m.render["erro"])
print(m.render["arquivo"])
