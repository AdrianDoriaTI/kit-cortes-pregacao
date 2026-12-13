"""Cria edicoes/<nome>.json no padrão dos cortes de pregação.
Uso: python ferramentas/novo_corte.py <nome> <video em midia/videos> <transcricao.json> <inicio_s> <fim_s> [--camera "t:x,t:x"]
inicio/fim: segundos do vídeo original (o pensamento inteiro). O corte nunca parte uma palavra.
--camera: centro do pregador na horizontal (0 = esquerda, 1 = direita) em cada segundo do original."""
import json, sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
cam = None
if "--camera" in a:
    k = a.index("--camera")
    cam = [[float(t), float(x)] for t, x in (p.split(":") for p in a[k + 1].split(","))]
    del a[k:k + 2]
if len(a) != 5:
    sys.exit(__doc__)
nome, video, transc, ini, fim = a[0], a[1], a[2], float(a[3]), float(a[4])
cfg = json.loads((R / "config.json").read_text("utf-8"))
destino = R / "edicoes" / f"{nome}.json"
if destino.exists():
    sys.exit(f"já existe, não sobrescrevo: {destino}")
if not (R / "midia/videos" / video).is_file():
    sys.exit(f"não achei midia/videos/{video}")

pal = [w for s in json.loads(Path(transc).read_text("utf-8"))["segmentos"] for w in s["palavras"]]
dentro = [k for k, w in enumerate(pal) if w["f"] > ini + 0.05 and w["i"] < fim - 0.05]
if not dentro:
    sys.exit("não há fala nesse intervalo")
p, u = dentro[0], dentro[-1]
ini = round(max(pal[p - 1]["f"] if p else 0, pal[p]["i"] - 0.45), 2)
depois = pal[u + 1]["i"] if u + 1 < len(pal) else pal[u]["f"] + 1
fim = round(min(depois, pal[u]["f"] + 0.35) + 0.12, 2)  # a folga de 0,12 s mantém a última legenda
FINAL = 5.0

base = {"arquivo": video, "vel": 1, "camera": cam or [[ini, 0.5]], "camzoom": cfg["zoom"], "camy": cfg["altura_rosto"]}
clipes = [{"id": "fala", **base, "ini": ini, "fim": fim, "mudo": False, "vol": 1, "afo": 0.3},
          {"id": "final", **base, "ini": fim, "fim": round(fim + FINAL, 2), "mudo": True, "vol": 1,
           "desfoque": {"px": 20, "rampa": 0.6}}]
t0 = round(fim - ini, 2)
cartao = {"tipo": "titulo", "texto": cfg["chamada"], "sub": cfg["onde"], "t0": t0, "t1": round(t0 + FINAL, 2),
          "x": 0.5, "y": 0.5, "tam": 5.2, "grad": cfg["cores_cartao"],
          "pal": {str(i): {"cor": "#fafaf9"} for i in range(len(cfg["chamada"].split()))}}
musica = None
if cfg.get("musica"):
    musica = {"arquivo": cfg["musica"], "vol": 0.08, "ini": 0, "sobe": {"t": t0, "vol": 0.45, "dur": 1.5}, "fo": 2}
destino.parent.mkdir(exist_ok=True)
destino.write_text(json.dumps({
    "versao": 1, "formato": "9:16", "fps": 30, "mbps": 12, "clipes": clipes, "musica": musica, "legendas": True,
    "legendaY": 0.5, "legendaEstilo": {"fonte": "Poppins ExtraBold", "tam": 6.2, "cor": "#ffffff", "borda": "brilho", "modo": "palavra"},
    "transcricoes": {video: [w for w in pal[p:u + 1]]}, "textos": [cartao],
}, ensure_ascii=False, indent=1), "utf-8")
texto = [w["p"] for w in pal[p:u + 1]]
print("Primeira frase:", " ".join(texto[:12]))
print("Última frase:  ", " ".join(texto[-12:]))
print(f"{destino}  ({t0 + FINAL:.0f} s)")
