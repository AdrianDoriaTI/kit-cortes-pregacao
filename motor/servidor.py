"""Motor de edição: monta o vídeo a partir de edicoes/<nome>.json (FFmpeg + placa NVIDIA).
Também é o servidor do editor opcional (ver opcional/editor/LEIA-ME.md).
Mídia: midia/videos, midia/musica, midia/imagens. Saídas: midia/videos finais."""
import json, shutil, os, re, runpy, subprocess, sys, threading, time, hashlib, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

if os.name == "nt":  # aberto pelo atalho (pythonw, sem console): cada ffmpeg/ffprobe abriria uma janela preta
    import functools
    subprocess.Popen.__init__ = functools.partialmethod(subprocess.Popen.__init__, creationflags=subprocess.CREATE_NO_WINDOW)

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PASTAS = {"video": RAIZ / "midia" / "videos", "musica": RAIZ / "midia" / "musica",
          "imagem": RAIZ / "midia" / "imagens"}
EDICOES = RAIZ / "edicoes"
FILTROS = AQUI / "filtros.json"  # filtros de cor salvos (todos os projetos)
MODELO = AQUI / "modelo-gameplay.json"  # posições padrão do modelo "Corte de gameplay"
SAIDAS = RAIZ / ".cache"
CACHE = SAIDAS
FINAIS = RAIZ / "midia" / "videos finais"
EXT_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
EXT_AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
EXT_IMG = {".jpg", ".jpeg", ".png", ".webp"}
EXT = {"video": EXT_VIDEO, "musica": EXT_AUDIO, "imagem": EXT_IMG}
TIPO_IMG = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
# transições (nomes do filtro xfade); mesmo conjunto do index.html. c["trans"] = entrada do clipe
TRANSICOES = set("""fade fadeblack fadewhite dissolve wipeleft wiperight wipeup wipedown wipetl wipetr wipebl wipebr
    slideleft slideright slideup slidedown smoothleft smoothright smoothup smoothdown coverleft coverright coverup coverdown
    revealleft revealright revealup revealdown circlecrop rectcrop circleopen circleclose vertopen vertclose horzopen horzclose
    diagtl diagtr diagbl diagbr hlslice hrslice vuslice vdslice hlwind hrwind vuwind vdwind radial pixelize hblur squeezeh squeezev zoomin""".split())
APAGAO = {"fadeblack": "black", "fadewhite": "white"}
FORMATOS = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
_info = {}
render = {"estado": "parado", "progresso": 0, "arquivo": None, "erro": None}


def info(p: Path):
    """Duração e se tem áudio (cache por caminho+mtime)."""
    chave = (str(p), p.stat().st_mtime)
    if chave not in _info:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                            "-of", "json", str(p)], capture_output=True, text=True)
        d = json.loads(r.stdout or "{}")
        tipos = [s.get("codec_type") for s in d.get("streams", [])]
        v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
        _info[chave] = {"dur": float(d.get("format", {}).get("duration", 0) or 0), "audio": "audio" in tipos,
                        "w": v.get("width"), "h": v.get("height")}
    return _info[chave]


def arquivo_seguro(tipo, nome):
    """Trust boundary: só arquivos dentro das pastas de mídia (subpastas valem, '..' não)."""
    base = PASTAS.get(tipo)
    if not base or not nome or "\\" in nome or any(x in ("", ".", "..") for x in nome.split("/")):
        return None
    p = (base / nome).resolve()
    return p if p.is_file() and p.is_relative_to(base.resolve()) else None


def gerar_proxy(p: Path):
    """Proxy 720p para o preview não engasgar com 4K/HEVC (mesmo caminho que o gabarito.py usa)."""
    px = CACHE / "proxy" / (hashlib.md5(str(p.resolve()).encode()).hexdigest() + ".mp4")
    px.parent.mkdir(parents=True, exist_ok=True)
    tmp = px.with_name(px.stem + ".tmp.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-i", str(p), "-vf", "scale=-2:720,format=yuv420p", "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "23", "-b:v", "0", "-c:a", "aac", str(tmp)])
    if r.returncode == 0:
        os.replace(tmp, px)


def nome_edicao(n):
    n = "".join(c for c in (n or "rascunho") if c.isalnum() or c in "-_")
    return n or "rascunho"


def falas(proj):
    """Palavras da transcrição levadas para o tempo da edição, em blocos de até 3 (mesma regra do index.html)."""
    out, t0 = [], 0.0
    for c in proj.get("clipes", []):
        ini, fim, vel = float(c["ini"]), float(c["fim"]), float(c.get("vel", 1) or 1)
        for w in (proj.get("transcricoes") or {}).get(c["arquivo"], []):
            if w["p"] and ini <= w["i"] < fim - 0.12:  # palavra no limite do corte não chega a ser falada
                out.append({"p": w["p"], "e": w.get("e"), "q": w.get("q"), "x": w.get("x"), "da": w.get("da"), "i": t0 + (w["i"] - ini) / vel, "f": t0 + (min(w["f"], fim) - ini) / vel})
        t0 += (fim - ini) / vel
    blocos = []
    for k, w in enumerate(out):
        b = blocos[-1] if blocos else None
        # frases inteiras: até 10 palavras/48 letras; quebra em pausa, fim de frase ou vírgula com 5+;
        # não deixa 1-2 palavras sobrando no fim da frase
        n = b and len(" ".join(x["p"] for x in b + [w]))
        resto = next((j - k + 1 for j in range(k, len(out)) if out[j]["p"].endswith((".", "?", "!"))), 99)
        cabe = b and len(b) < 10 and n <= 48
        rabo = b and resto <= 2 and n <= 52
        quebra = b and (w["i"] - b[-1]["f"] >= 0.9 or b[-1]["p"].endswith((".", "?", "!")) or
                        (b[-1]["p"].endswith(",") and len(b) >= 5))
        # quebra manual do editor: q True = começa bloco, False = junta ao anterior
        if b and (w["q"] is False or (w["q"] is not True and not quebra and (cabe or rabo))):
            b.append(w)
        else:
            blocos.append([w])
    # tempo manual do editor (mesma conta do index.html): da = desloca o início, x = desloca o fim; palavras reescalam
    for k, b in enumerate(blocos):
        a0 = b[0]["i"]; f0 = max(b[-1]["f"], a0 + 0.3)
        a = a0 + (b[0]["da"] or 0); f = f0 + (b[-1]["x"] or 0)
        if k: a = max(a, blocos[k - 1][-1]["f"])
        f = max(f, a + 0.2); e = (f - a) / (f0 - a0)
        for w in b:
            w["i"] = a + (w["i"] - a0) * e; w["f"] = a + (w["f"] - a0) * e
        b[-1]["f"] = f
    return blocos


def bgr(h):
    h = h.lstrip("#").upper()
    return h[4:6] + h[2:4] + h[0:2]


def grad_txt(txt, g):
    """Degradê horizontal letra a letra no ASS (g = [cor1, cor2]); espaços e quebras ficam como estão."""
    a, b = [tuple(int(x.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for x in g[:2]]
    n = max(sum(ch.strip() != "" for ch in txt) - 1, 1); k = 0; out = []
    for ch in txt:
        if not ch.strip():
            out.append(ch); continue
        f = k / n; k += 1
        out.append(rf"{{\1c&H{bgr('%02X%02X%02X' % tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3)))}&}}{ch}")
    return "".join(out)


def destaque(t, W, H, tc):
    """Título cinético: linhas de apoio condensadas + última linha grande em cor; entra palavra por palavra.
    Cada palavra é um evento com a frase inteira (só ela visível): o layout não muda e cada uma sobe sozinha."""
    a, b = float(t["t0"]), float(t["t1"])
    ms = round((b - a) * 1000)
    X, y = round(W * float(t.get("x", .5))), round(H * float(t.get("y", .17)))
    tam = float(t.get("tam") or 7.5)
    c = (t.get("cor") or "#FFCD28").lstrip("#").upper()
    c = c[4:6] + c[2:4] + c[0:2]
    esc = lambda s: s.upper().replace("{", "(").replace("}", ")")
    grande, apoio = round(W * tam / 100 * 1.3), round(W * tam / 100 * .62)  # fs do ASS = altura da linha
    linhas = [l.split() for l in t["texto"].split("\n") if l.split()]
    est = [("Segoe UI Black", grande, c, 0) if i == len(linhas) - 1 else
           ("Segoe UI Semibold", apoio, "FFFFFF", round(W * .0028)) for i in range(len(linhas))]
    if t.get("sub"):
        linhas.append(t["sub"].split())
        est.append(("Segoe UI Semibold", round(apoio * .7), c, round(W * .002)))
    palavras = [(i, j) for i, l in enumerate(linhas) for j in range(len(l))]
    passo = min(140, 900 // max(1, len(palavras)))
    pal = t.get("pal") or {}
    out = []
    for k, alvo in enumerate(palavras):
        d = k * passo
        fim = rf"\t({max(ms - 450, d + 700)},{ms},\alpha&HFF&\blur8)"
        for camada, sombra in ((1, True), (2, False)):
            txt = []
            for i, l in enumerate(linhas):
                fn, fs, cor, esp = est[i]
                seg = []
                for j, p in enumerate(l):
                    o = pal.get(str(palavras.index((i, j))), {})  # estilo só desta palavra
                    fn, fs, cor = o.get("fonte") or est[i][0], round(est[i][1] * o.get("esc", 1)), bgr(o["cor"]) if o.get("cor") else est[i][2]
                    base = rf"\r\fn{fn}\fs{fs}\fsp{esp}\shad0\alpha&HFF&"
                    if (i, j) != alvo:
                        tags = base + r"\bord0"
                    elif sombra:
                        tags = base + rf"\1c&H000000&\3c&H000000&\bord{round(W * .005)}\blur{round(W * .009)}\t({d},{d + 700},0.5,\alpha&H78&){fim}"
                    else:
                        tags = base + rf"\bord0\1c&H{cor}&\blur12\t({d},{d + 700},0.5,\alpha&H00&\blur0){fim}"
                    seg.append("{" + tags + "}" + esc(p))
                txt.append(("{\\r\\fs%d\\alpha&HFF&} " % est[i][1]).join(seg))
            pos = rf"{{\an5\q2\move({X},{y + round(H * .04)},{X},{y},{d},{d + 700})}}"
            out.append(f"Dialogue: {camada},{tc(a)},{tc(b)},Tit,{pos}" + r"\N".join(txt))
    return out


def escala_fonte(nome):
    """O libass mede o tamanho pela altura de linha (ascendente + descendente); o CSS, pelo quadratim.
    Para as fontes de editor/fontes, devolve a razão entre os dois, para o render sair igual à prévia."""
    f = AQUI / "fontes" / (nome.replace(" ", "-") + ".ttf")
    if not f.is_file():
        return 1
    d = f.read_bytes()
    tab = {d[i:i + 4]: int.from_bytes(d[i + 8:i + 12], "big") for i in range(12, 12 + 16 * int.from_bytes(d[4:6], "big"), 16)}
    u16 = lambda p: int.from_bytes(d[p:p + 2], "big")
    return (u16(tab[b"OS/2"] + 74) + u16(tab[b"OS/2"] + 76)) / u16(tab[b"head"] + 18)


def arquivo_ass(proj, W, H, destino: Path):
    """Legenda + textos na tela num único .ass. Tamanhos em % da largura (o index.html usa os mesmos em cqw)."""
    def tc(t):
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    def esc(s):
        return s.replace("{", "(").replace("}", ")").replace("\n", r"\N")
    pct = lambda p: round(W * p / 100)
    es = {"fonte": "Arial Black", "tam": 3.5, "cor": "#22d3c5", **(proj.get("legendaEstilo") or {})}
    cor = es["cor"].lstrip("#").upper(); cor = cor[4:6] + cor[2:4] + cor[0:2]  # ASS usa BGR
    # borda da legenda: padrão (contorno grosso + sombra), "sombra" (só sombra suave) ou "contorno" (contorno mínimo)
    ol, sh, fundo = {"sombra": (0, pct(0.55), "&HB0000000"), "brilho": (0, pct(0.55), "&HB0000000"), "contorno": (max(1, pct(0.13)), 0, "&H80000000")}.get(
        es.get("borda"), (max(3, pct(0.55)), 2, "&H80000000"))
    branco = bgr(es.get("txt") or "#FFFFFF")
    traco_cor, estilo_borda = f"&H00{bgr(es.get('corb') or '#000000')}", 1
    if es.get("borda") == "caixa":
        estilo_borda, ol, sh, traco_cor = 3, pct(0.7), 0, f"&H00{bgr(es.get('caixa') or '#000000')}"
    elif es.get("borda") == "nenhuma":
        ol, sh = 0, 0
    linhas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "", "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
              f"Style: L,{es['fonte']},{pct(es['tam'] * escala_fonte(es['fonte']))},&H00{branco},{traco_cor},{traco_cor if estilo_borda == 3 else fundo},1,{estilo_borda},{ol},{sh},2,{pct(4)},{pct(4)},{round(H * (1 - float(proj.get("legendaY", 0.78))))}",
              f"Style: G,{es['fonte']},{pct(es['tam'] * escala_fonte(es['fonte']))},&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,1,1,{pct(0.5)},0,2,{pct(4)},{pct(4)},{round(H * (1 - float(proj.get("legendaY", 0.78))))}",
              f"Style: Cap,Arial,{pct(3.4)},&H20FFFFFF,&H00000000,&H78000000,1,1,0,{max(1, pct(0.2))},8,0,0,0",
              f"Style: Box,Arial,{pct(3.8)},&H00FFFFFF,&H70000000,&H70000000,1,3,{pct(1.4)},0,7,0,0,0",
              f"Style: Tit,Georgia,{pct(6.2)},&H00F2F8FF,&H00000000,&H00000000,0,1,0,0,5,0,0,0",

              f"Style: Sub,Segoe UI,{pct(2.3)},&H007AC2E9,&H00000000,&H00000000,1,1,0,0,5,0,0,0",
              f"Style: T,Arial,{pct(5)},&H00FFFFFF,&H00000000,&H80000000,1,1,0,0,5,0,0,0",
              f"Style: X,Arial,{pct(5)},&H00FFFFFF,&H00000000,&H00000000,1,3,{pct(0.9)},0,5,0,0,0",
              "", "[Events]", "Format: Layer, Start, End, Style, Text"]
    if proj.get("legendas"):
        for b in falas(proj):
            for k, w in enumerate(b):  # um evento por palavra: a falada fica em ciano
                fim = b[k + 1]["i"] if k + 1 < len(b) else max(w["f"], b[0]["i"] + 0.3)
                if es.get("modo") == "fixa":  # frase parada, sem destacar a palavra (vídeo sem fala)
                    if k:
                        continue
                    frase = esc(" ".join(x["p"] for x in b).upper())
                    ate = max(b[-1]["f"], w["i"] + 0.3)
                    if es.get("borda") == "brilho":
                        linhas.append(f"Dialogue: 0,{tc(w['i'])},{tc(ate)},G,{{\\blur{pct(1.1)}\\alpha&H8C&}}{frase}")
                    linhas.append(f"Dialogue: 1,{tc(w['i'])},{tc(ate)},L,{frase}")
                    continue
                if es.get("modo") == "palavra":  # a palavra entra com um "pop" (cresce de 82% e aparece em 0,12 s)
                    pop = r"{\fscx82\fscy82\alpha&HFF&\t(0,120,\fscx100\fscy100\alpha&H00&)}"
                    txt = pop + esc(w["p"].upper())
                    if es.get("borda") == "brilho":  # halo claro e macio por baixo do texto nítido
                        linhas.append(f"Dialogue: 0,{tc(w['i'])},{tc(max(fim, w['i'] + 0.05))},G,{{\\blur{pct(1.1)}}}{pop.replace('alpha&H00&', 'alpha&H8C&')}{esc(w['p'].upper())}")
                else:
                    txt = " ".join((r"{\c&H" + cor + "&}" + esc(x["p"].upper()) + r"{\c&HFFFFFF&}") if j == k else esc(x["p"].upper())
                                   for j, x in enumerate(b)).replace(r"\c&HFFFFFF&", rf"\c&H{branco}&")
                linhas.append(f"Dialogue: 1,{tc(w['i'])},{tc(max(fim, w['i'] + 0.05))},L,{txt}")
    for t in proj.get("textos", []):
        a, b, tipo = float(t["t0"]), float(t["t1"]), t.get("tipo", "capitulo")
        if tipo == "destaque":
            linhas += destaque(t, W, H, tc)
        elif tipo == "titulo" and any(t.get(k) for k in ("fonte", "borda", "anim")):  # título da galeria de textos
            fn, bd = t.get("fonte") or es["fonte"], t.get("borda") or es.get("borda")
            fs = round(pct(float(t.get("tam") or 6.2)) * escala_fonte(fn))
            X, y = round(W * float(t.get("x", .5))), round(H * float(t.get("y", .84)))
            anim = t.get("anim") or "fade"
            entra = {"sobe": rf"\move({X},{y + pct(3)},{X},{y},0,450)\fad(300,300)",
                     "lado": rf"\move({X - pct(10)},{y},{X},{y},0,450)\fad(300,300)",
                     "pop": rf"\pos({X},{y})\fscx60\fscy60\t(0,180,\fscx108\fscy108)\t(180,300,\fscx100\fscy100)\fad(100,300)",
                     "zoom": rf"\pos({X},{y})\fscx150\fscy150\t(0,500,0.5,\fscx100\fscy100)\fad(250,300)",
                     "desfoca": rf"\pos({X},{y})\blur20\t(0,700,\blur0)\fad(500,300)",
                     "digita": rf"\pos({X},{y})\fad(0,300)",
                     "nenhuma": rf"\pos({X},{y})"}.get(anim, rf"\pos({X},{y})\fad(300,300)")
            sombra = rf"\bord0\shad{pct(0.55)}\4a&H60&"
            traco = {"sombra": sombra, "brilho": sombra, "nenhuma": r"\bord0\shad0", "contorno": rf"\bord{max(1, pct(0.13))}\shad0",
                     "caixa": rf"\bord{pct(0.9)}\shad0\3c&H{bgr(t.get('caixa') or '#000000')}&"}.get(bd, rf"\bord{max(3, pct(0.55))}\shad2")
            if t.get("corb") and bd != "caixa":
                traco += rf"\3c&H{bgr(t['corb'])}&"
            def letras(txt, k0=[0]):
                if anim != "digita":
                    if t.get("pal") and not t.get("grad"):  # cor por palavra (t["pal"]) como na prévia do Studio
                        base, k, out = bgr(t.get("cor") or "#FFFFFF"), 0, []
                        for p in re.split(r"(\s+)", txt):
                            o = t["pal"].get(str(k)) if p.strip() else None
                            k += bool(p.strip())
                            out.append(rf"{{\1c&H{bgr(o['cor'])}&}}{esc(p)}{{\1c&H{base}&}}" if o and o.get("cor") else esc(p))
                        return "".join(out)
                    return grad_txt(esc(txt), t["grad"]) if t.get("grad") else esc(txt)
                out = []
                for ch in txt:
                    if ch == "\n":
                        out.append(r"\N"); continue
                    d = k0[0] * 60; k0[0] += 1
                    out.append(rf"{{\alpha&HFF&\t({d},{d + 1},\alpha&H00&)}}" + esc(ch))
                return "".join(out)
            letras.__defaults__[0][0] = 0
            txt = letras(t["texto"].upper()) + (rf"\N{{\fs{round(fs * .5)}}}" + esc(t["sub"].upper()) if t.get("sub") else "")
            comum = rf"\an5{entra}\fn{fn}\fs{fs}"
            if bd == "brilho":
                halo = bgr(t.get("corb") or "#FFFFFF")
                linhas.append(f"Dialogue: 1,{tc(a)},{tc(b)},G,{{{comum}\\1c&H{halo}&\\3c&H{halo}&\\blur{pct(1.1)}\\alpha&H8C&}}{esc(t['texto'].upper())}")
            estilo = "X" if bd == "caixa" else "T"
            linhas.append(f"Dialogue: 2,{tc(a)},{tc(b)},{estilo},{{{comum}\\1c&H{bgr(t.get('cor') or '#FFFFFF')}&{traco}}}{txt}")
        elif tipo == "titulo":
            # título editorial: frase em serifa itálica leve (Constantia), halo suave em vez de contorno, selo dourado fino
            # (filete + legenda em caixa alta espaçada) que entra um instante depois. y = centro do bloco (0..1).
            ms = round((b - a) * 1000); X = round(W * float(t.get("x", 0.5))); y = round(H * float(t.get("y", 0.84)))
            tam = float(t.get("tam") or 6.2); n = t["texto"].count("\n") + 1; hp = pct(tam) * 1.18 * n
            ent = rf"\alpha&HFF&\blur14\fscx104\fscy104\move({X},{y + 22},{X},{y},0,1100)\t(0,1000,0.5,\alpha&H00&\blur0\fscx100\fscy100)"
            sai = rf"\t({max(ms - 700, 1100)},{ms},\alpha&HFF&\blur12)"
            halo = rf"\1c&H000000&\alpha&H88&\blur{pct(1.1)}\bord{pct(0.9)}\3c&H000000&\move({X},{y + 22},{X},{y},0,1100)\t(0,1000,0.5,\alpha&H88&)" + sai
            reto = t.get("reto")  # texto reto em Poppins (rótulos e título do modelo de gameplay)
            if reto:
                t = {**t, "pal": {str(k): {"fonte": "Poppins ExtraBold", **(t.get("pal") or {}).get(str(k), {})} for k in range(len(t["texto"].split()))}}
                tam *= escala_fonte("Poppins ExtraBold")
            ital = 0 if reto else 1
            def vestido(colorir):  # estilo por palavra (t["pal"]), restaurando o padrão depois de cada uma
                k, out = 0, []
                for p in re.split(r"(\s+)", t["texto"]):
                    o = (t.get("pal") or {}).get(str(k)) if p.strip() else None
                    k += bool(p.strip())
                    if o:
                        c1 = rf"\1c&H{bgr(o['cor'])}&" if colorir and o.get("cor") else ""
                        volta = r"\1c&HF2F8FF&" if c1 else ""
                        out.append(rf"{{\fn{o.get('fonte') or 'Georgia'}\fs{round(pct(tam) * o.get('esc', 1))}{c1}}}{esc(p)}{{\fnGeorgia\fs{pct(tam)}{volta}}}")
                    elif colorir and t.get("grad") and p.strip():
                        out.append(grad_txt(esc(p), t["grad"]))
                    else:
                        out.append(esc(p))
                return "".join(out)
            # o libass abre as linhas na altura da fonte (Poppins: bem larga); a prévia usa 1,15 do quadratim.
            # Por isso cada linha do título reto é um evento próprio, na mesma entrelinha da prévia.
            passo = pct(float(t.get("tam") or 6.2)) * 1.15
            partes = list(zip(vestido(False).split(r"\N"), vestido(True).split(r"\N"))) if reto else [(vestido(False), vestido(True))]
            for j, (sombra, frente) in enumerate(partes):
                yj = round(y + (j - (len(partes) - 1) / 2) * passo)
                mov = lambda txt: txt.replace(f"({X},{y + 22},{X},{y},", f"({X},{yj + 22},{X},{yj},")
                linhas.append(rf"Dialogue: 1,{tc(a)},{tc(b)},Tit,{{\an5\i{ital}\fs{pct(tam)}{mov(halo)}}}{sombra}")
                linhas.append(rf"Dialogue: 2,{tc(a)},{tc(b)},Tit,{{\an5\i{ital}\fs{pct(tam)}\bord0{mov(ent)}{sai}}}{frente}")
            if t.get("sub"):
                c = bgr((t.get("grad") or [t.get("cor") or "#F08A4B"])[0])
                ry = round(y + hp / 2 + H * 0.030); sy = ry + round(H * 0.034)
                regra = f"{{\\an5\\pos({X},{ry})\\p1\\bord0\\shad0\\1c&H{c}&\\alpha&HFF&\\fscx0\\t(250,1100,0.5,\\alpha&H00&\\fscx100)\\t({max(ms - 600, 1200)},{ms},\\alpha&HFF&)}}m -{pct(3.2)} 0 l {pct(3.2)} 0 l {pct(3.2)} 2 l -{pct(3.2)} 2"
                linhas.append(f"Dialogue: 2,{tc(a)},{tc(b)},Sub,{regra}")
                linhas.append(rf"Dialogue: 1,{tc(a)},{tc(b)},Sub,{{\an5\1c&H000000&\3c&H000000&\bord{pct(0.5)}\fsp{pct(0.45)}\alpha&HFF&\blur{pct(0.7)}\move({X},{sy + 12},{X},{sy},250,1200)\t(250,1200,0.5,\alpha&H66&)\t({max(ms - 600, 1300)},{ms},\alpha&HFF&)}}{grad_txt(esc(t['sub'].upper()), t['grad']) if t.get('grad') else esc(t['sub'].upper())}")
                linhas.append(rf"Dialogue: 2,{tc(a)},{tc(b)},Sub,{{\an5\1c&H{c}&\fsp{pct(0.45)}\alpha&HFF&\move({X},{sy + 12},{X},{sy},250,1200)\blur4\t(250,1200,0.5,\alpha&H00&\blur0)\t({max(ms - 600, 1300)},{ms},\alpha&HFF&)}}{esc(t['sub'].upper())}")
        elif tipo == "capitulo":
            linhas.append(rf"Dialogue: 1,{tc(a)},{tc(b)},Cap,{{\fad(300,300)\fsp{pct(0.5)}\pos({W // 2},{round(H * 0.06)})}}{esc(t['texto'].upper())}")
        else:  # ficha (canto superior esquerdo) ou resumo (centro)
            pos = (rf"\an7\pos({pct(6)},{round(H * 0.11)})" if tipo == "ficha" else
                   rf"\an5\fs{pct(4.6)}\pos({W // 2},{round(H * 0.40)})")
            linhas.append(rf"Dialogue: 1,{tc(a)},{tc(b)},Box,{{\fad(300,300){pos}}}{esc(t['texto'])}")
    destino.write_text("\n".join(linhas), "utf-8")


def cor(c):
    """Filtro de cor, mesmo campo `cor` do editor: b/c/s (eq), h (matiz em graus), t (temperatura -1..1),
    m (matriz 3x3 de cores) e v (vinheta 0..1)."""
    k = c.get("cor")
    if not k:
        return ""
    f = f",eq=brightness={float(k.get('b', 0)):.3f}:contrast={float(k.get('c', 1)):.3f}:saturation={float(k.get('s', 1)):.3f}"
    if k.get("h"):
        f += f",hue=h={float(k['h']):.1f}"
    m, t = k.get("m"), float(k.get("t") or 0)
    if m or t:
        m = [float(x) for x in (m or (1, 0, 0, 0, 1, 0, 0, 0, 1))]
        ganho = (1 + .18 * t, 1, 1 - .18 * t)
        nomes = ("rr", "rg", "rb", "gr", "gg", "gb", "br", "bg", "bb")
        f += ",format=gbrp,colorchannelmixer=" + ":".join(f"{n}={max(-2, min(2, v * ganho[i // 3])):.3f}" for i, (n, v) in enumerate(zip(nomes, m)))
    if k.get("v"):
        f += f",vignette=a={.25 + .55 * float(k['v']):.3f}"
    return f


def efeito_fx(nome, W):
    """Efeitos de imagem da galeria (campo `fx`); todos aceitam enable=, para valer só num trecho."""
    px = lambda v: max(2, round(v * W / 1920))
    return {"vinheta": "vignette=a=0.75", "granulado": "noise=alls=14:allf=t", "nitidez": "unsharp=5:5:1.2:5:5:0",
            "espelho": "hflip", "negativo": "negate", "pixel": f"pixelize=w={px(18)}:h={px(18)}",
            "glitch": f"rgbashift=rh=-{px(7)}:bh={px(7)}:edge=smear"}.get(nome)


def gameplay_filtro(regioes, W, H, p, i, vel):
    """Modelo "Corte de gameplay": cada região recorta um pedaço do vídeo (centro cx,cy e largura larg, em fração da origem)
    e o coloca no quadro 9:16 em `topo`, com altura `alt` (px num quadro 1080x1920). Mesma conta do index.html."""
    d, k, n = info(p), W / 1080, len(regioes)
    f = [f"setpts=(PTS-STARTPTS)/{vel},split={n + 1}[gf{i}]" + "".join(f"[gr{i}_{j}]" for j in range(n)),
         f"[gf{i}]scale={W}:{H},drawbox=color=black:t=fill[gb{i}_0]"]
    for j, r in enumerate(regioes):
        alt = round(float(r["alt"]) * k / 2) * 2
        cw = min(float(r["larg"]) * d["w"], d["w"])
        ch = cw * float(r["alt"]) / 1080
        if ch > d["h"]:
            cw, ch = cw * d["h"] / ch, d["h"]
        x = max(0, min(d["w"] - cw, float(r["cx"]) * d["w"] - cw / 2))
        y = max(0, min(d["h"] - ch, float(r["cy"]) * d["h"] - ch / 2))
        f.append(f"[gr{i}_{j}]crop={int(cw)}:{int(ch)}:{x:.0f}:{y:.0f},scale={W}:{alt}:flags=lanczos{cor(r)}[gc{i}_{j}]")
    for j, r in enumerate(regioes):
        fim = f"[gb{i}_{j + 1}]" if j + 1 < n else ""  # o último fica aberto: os filtros seguintes continuam dele
        f.append(f"[gb{i}_{j}][gc{i}_{j}]overlay=0:{round(float(r['topo']) * k)}{fim}")
    return ";".join(f)


def camera_filtro(c, W, H, p, fps, gpu=False):
    """Recorte que preenche o quadro, acompanha a pessoa e dá zoom, sem tremer: `perspective` interpola em subpixel
    (crop/zoompan arredondam para pixel inteiro). c["camera"] = [[seg. do original, centro x 0..1],...] (linear entre pontos),
    c["camzoom"] = zoom (1 = altura inteira), c["camy"] = centro vertical 0..1."""
    d = info(p)
    sw, Z, cy = H * d["w"] / d["h"], float(c.get("camzoom") or 1), float(c.get("camy") or .5)
    todos = sorted((float(a) - float(c["ini"]), float(b)) for a, b in c["camera"])
    lim = float(c["fim"]) - float(c["ini"]) + 2  # só o trecho usado (expressão menor); começa em t=0 com o valor interpolado
    v0 = next((todos[0][1] if t > 0 and k == 0 else todos[k - 1][1] + (x - todos[k - 1][1]) * (0 - todos[k - 1][0]) / (t - todos[k - 1][0])
               for k, (t, x) in enumerate(todos) if t > 0), todos[-1][1])
    pts = [(0.0, v0)] + [(t, x) for t, x in todos if 0 < t <= lim]
    mag = [pts[0]]  # expressão longa demais o ffmpeg recusa: no máximo 1 ponto a cada 0,9 s (a curva já é suave)
    for q in pts[1:]:
        if q[0] - mag[-1][0] >= 0.9:
            mag.append(q)
    pts = mag
    if len(pts) < 2:
        pts.append((lim, pts[-1][1]))
    # linha poligonal como soma de degraus: x0 + a0*t + sum((a_k - a_k-1) * max(0, t - t_k)); sem ifs aninhados
    ex, ant = f"{pts[0][1]:.5f}", 0.0
    for (t0, x0), (t1, x1) in zip(pts, pts[1:]):
        a = (x1 - x0) / max(t1 - t0, 1e-3)
        ex += f"+({a - ant:.6f})*max(0\\,T-{t0:.3f})"
        ant = a
    jan = W / Z  # largura da janela (px do quadro escalado)
    x0 = f"max(0\\,min({sw - jan:.2f}\\,({ex})*{sw:.2f}-{jan / 2:.2f}))"
    y0 = max(0.0, min(H - H / Z, cy * H - H / (2 * Z)))
    x1, y1 = f"({x0}+{sw / Z:.2f})", f"{y0 + H / Z:.2f}"
    if gpu:  # placa de vídeo (Vulkan/libplacebo): recorte em subpixel com a mesma curva, escala lanczos, sem tocar o processador
        k = d["h"] / H  # px do quadro escalado -> px do original
        e = ex.replace("T-", "t-")
        cx = f"max(0\\,min({sw - jan:.2f}\\,({e})*{sw:.2f}-{jan / 2:.2f}))*{k:.6f}"
        return (f"hwdownload,format=nv12,fps={fps},setpts=PTS-STARTPTS,libplacebo=w={W}:h={H}:crop_x='{cx}':crop_y={y0 * k:.3f}:"
                f"crop_w={jan * k:.3f}:crop_h={H / Z * k:.3f}:upscaler=lanczos:downscaler=lanczos:format=yuv420p")
    ex_t = f"in/{fps}"  # perspective não tem `t`: tempo = número do quadro / fps (o filtro fps vem antes)
    return (f"fps={fps},scale=-2:{H}:flags=lanczos,perspective=x0='{x0}':y0='{y0:.2f}':x1='{x1}':y1='{y0:.2f}':x2='{x0}':y2='{y1}':x3='{x1}':y3='{y1}'"
            f":sense=source:eval=frame:interpolation=cubic,crop={W}:{H}:0:0").replace("T-", ex_t + "-")


def zoom(c, W, H, fps, dur):
    """Zoom lento do clipe: c["zoom"] = {"de": 1, "ate": 1.12, "x": .5, "y": .5} (x/y = ponto de foco 0..1)."""
    z = c.get("zoom")
    if not z:
        return ""
    z0, z1, x, y, n = float(z.get("de", 1)), float(z.get("ate", 1.1)), float(z.get("x", .5)), float(z.get("y", .5)), max(1, round(dur * fps))
    # perspective interpola em subpixel; zoompan/crop arredondam para pixel inteiro e o movimento "treme"
    k = f"(1-1/({z0}+({z1 - z0})*min(on/{n}\\,1)))"  # fração cortada no quadro atual
    l, t, r, b = f"W*{k}*{x}", f"H*{k}*{y}", f"W-W*{k}*{1 - x}", f"H-H*{k}*{1 - y}"
    return (f",perspective=x0='{l}':y0='{t}':x1='{r}':y1='{t}':x2='{l}':y2='{b}':x3='{r}':y3='{b}'"
            f":sense=source:eval=frame:interpolation=cubic")


def transicao(clipes, i):
    """(tipo, segundos) da transição que entra no clipe i, ou None."""
    t = clipes[i].get("trans") if 0 < i < len(clipes) else None
    if not t or t.get("tipo") not in TRANSICOES:
        return None
    curto = min((float(c["fim"]) - float(c["ini"])) / float(c.get("vel", 1) or 1) for c in clipes[i - 1:i + 1])
    return t["tipo"], max(0.1, min(float(t.get("dur") or 0.6), curto))


def comando_render(proj, saida: Path):
    """Monta o comando ffmpeg: cada clipe aparado, encaixado no formato, áudio próprio ou silêncio, + música."""
    W, H = FORMATOS.get(proj.get("formato", "16:9"), FORMATOS["16:9"])
    fator = {"4k": 2, "1440p": 4 / 3, "720p": 2 / 3}.get(proj.get("qualidade"), 1)
    W, H = round(W * fator / 2) * 2, round(H * fator / 2) * 2
    fps = int(proj.get("fps", 30))
    clipes = proj.get("clipes", [])
    assert clipes, "edição sem clipes"
    cmd, filtros, partes, total = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1"], [], [], 0.0
    for i, c in enumerate(clipes):
        img = c.get("tipo") == "imagem"
        p = arquivo_seguro("imagem" if img else "video", c["arquivo"])
        assert p, f"clipe não encontrado: {c['arquivo']}"
        ini, fim, vel = float(c["ini"]), float(c["fim"]), float(c.get("vel", 1) or 1)
        dur = (fim - ini) / vel
        quadros = round((total + dur) * fps) - round(total * fps)
        total += dur
        # a transição do próximo clipe precisa de uma sobra deste (a linha do tempo não encurta)
        prox = transicao(clipes, i + 1)
        sobra = prox[1] if prox and prox[0] not in APAGAO else 0
        # apagar e acender: metade escurece no fim deste clipe, metade clareia no começo do próximo
        fades, aqui = "", transicao(clipes, i)
        if aqui and aqui[0] in APAGAO:
            fades += f",fade=t=in:st=0:d={aqui[1] / 2:.3f}:color={APAGAO[aqui[0]]}"
        if prox and prox[0] in APAGAO:
            fades += f",fade=t=out:st={max(0, dur - prox[1] / 2):.3f}:d={prox[1] / 2:.3f}:color={APAGAO[prox[0]]}"
        ler = fim - ini + sobra * vel
        # clipe só com enquadramento de câmera (sem zoom animado, cor, efeito, desfoque nem velocidade): decodifica e recorta/escala na placa
        gpu_ok = bool(c.get("camera")) and not img and not c.get("zoom") and not c.get("desfoque") and not c.get("fx") \
            and not cor(c) and vel == 1 and proj.get("modelo") != "gameplay" and float(c.get("camzoom") or 1) >= 1
        cmd += (["-loop", "1", "-framerate", str(fps), "-t", f"{ler:.3f}", "-i", str(p)] if img else
                ["-hwaccel", "cuda", *(["-hwaccel_output_format", "cuda"] if gpu_ok else []), "-threads", "1", "-ss", f"{ini:.3f}", "-t", f"{ler:.3f}", "-i", str(p)])
        m = 2 if c.get("zoom") else 1  # zoom feito no dobro da resolução para não perder nitidez
        zc = float(c.get("camzoom") or 1)
        if not c.get("camera") and not img and zc >= 1 and (proj.get("formato") == "9:16" or zc > 1):  # vertical sempre preenche o quadro (sem faixas pretas)
            c = {**c, "camera": [[c["ini"], .5]]}
        if proj.get("modelo") == "gameplay" and not img:
            ajuste = gameplay_filtro(proj["regioes"], W * m, H * m, p, i, vel)
        elif zc < 1 and not img:  # vídeo afastado: encolhe, recorta o que passar do quadro e posiciona com camx/camy (fundo preto)
            d = info(p)
            cx = float(c["camera"][0][1]) if c.get("camera") else .5
            cyy = float(c.get("camy") if c.get("camy") is not None else .5)
            sw_, sh_ = int(W * m * 0 + H * m * zc * d["w"] / d["h"]) // 2 * 2, int(H * m * zc) // 2 * 2
            cw, ch = min(sw_, W * m), min(sh_, H * m)
            ox = max(0, int((sw_ - cw) * cx)) if sw_ > W * m else 0
            oy = max(0, int((sh_ - ch) * cyy)) if sh_ > H * m else 0
            px = int((W * m - cw) * cx) if sw_ <= W * m else 0
            py = int((H * m - ch) * cyy) if sh_ <= H * m else 0
            ajuste = (f"setpts=(PTS-STARTPTS)/{vel},scale={sw_}:{sh_}:flags=lanczos,crop={cw}:{ch}:{ox}:{oy},"
                      f"pad={W * m}:{H * m}:{px}:{py}")
        elif c.get("camera") and not img:  # recorte que preenche o quadro e acompanha a pessoa
            ajuste = f"{camera_filtro(c, W * m, H * m, p, fps, gpu=gpu_ok)},setpts=(PTS-STARTPTS)/{vel}"
        else:
            ajuste = (f"setpts=(PTS-STARTPTS)/{vel},scale={W * m}:{H * m}:force_original_aspect_ratio=decrease:flags=lanczos,"
                      f"pad={W * m}:{H * m}:(ow-iw)/2:(oh-ih)/2")
        filtros.append(f"[{i}:v]{ajuste},fps={fps},setsar=1{zoom(c, W, H, fps, dur)},scale={W}:{H}:flags=lanczos{cor(c)}{',' + efeito_fx(c['fx'], W) if efeito_fx(c.get('fx'), W) else ''},format=yuv420p,"
                       f"tpad=stop_mode=clone:stop_duration={sobra + 1:.3f},trim=end_frame={quadros + round(sobra * fps)},"
                       f"fps={fps},settb=AVTB{fades}[v{i}{'r' if c.get('desfoque') else ''}]")
        if c.get("desfoque"):  # cópia desfocada que aparece por cima da nítida em `rampa` segundos
            df = c["desfoque"]
            filtros.append(f"[v{i}r]split[n{i}][b{i}];[b{i}]gblur=sigma={float(df.get('px', 20)) * W / 1080:.1f},format=yuva420p,"
                           f"fade=t=in:st=0:d={float(df.get('rampa', .6)):.2f}:alpha=1[d{i}];[n{i}][d{i}]overlay=format=auto,format=yuv420p[v{i}]")
        if not img and info(p)["audio"] and not c.get("mudo"):
            filtros.append(f"[{i}:a]atempo={vel},{'lowpass=f=650,' if c.get('abafado') else ''}volume={float(c.get('vol', 1))},aresample=48000,"
                           f"aformat=channel_layouts=stereo,apad,atrim=0:{dur:.3f}"
                           + (f",afade=t=out:st={max(0, dur - float(c['afo'])):.3f}:d={float(c['afo']):.3f}" if c.get("afo") else "") + f"[a{i}]")
        else:
            filtros.append(f"aevalsrc=0:c=stereo:s=48000:d={dur:.3f}[a{i}]")
        partes.append(f"[a{i}]")
    n = len(clipes)
    ant, ate = "v0", 0.0
    for i in range(1, n):
        c = clipes[i - 1]
        ate += (float(c["fim"]) - float(c["ini"])) / float(c.get("vel", 1) or 1)
        t = transicao(clipes, i)
        junta = (f"xfade=transition={t[0]}:duration={t[1]:.3f}:offset={round(ate * fps) / fps:.4f}" if t and t[0] not in APAGAO else
                 f"concat=n=2:v=1:a=0,fps={fps},settb=AVTB")
        filtros.append(f"[{ant}][v{i}]{junta}[x{i}]")
        ant = f"x{i}"
    # efeitos em trecho (trilha "Efeitos" do index.html): antes dos textos, para a legenda ficar nítida
    imagem, som = [], []
    for e in proj.get("efeitos", []):
        a, b = float(e["t0"]), float(total if e.get("t1") is None else e["t1"])
        quando = f":enable='between(t,{a:.3f},{b:.3f})'"
        if e.get("cor"):
            imagem.append(cor(e)[1:] + quando)
        if e.get("desfoque"):
            imagem.append(f"gblur=sigma={float(e['desfoque'].get('px', 20)) * W / 1080:.1f}{quando}")
        if e.get("fx") and efeito_fx(e["fx"], W):
            f = efeito_fx(e["fx"], W)
            imagem.append(f + (quando if "=" in f else "=" + quando[1:]))  # hflip/negate não têm outras opções
        if e.get("abafado"):
            som.append("lowpass=f=650" + quando)
    if imagem:
        filtros.append(f"[{ant}]{','.join(imagem)}[fx]")
        ant = "fx"
    filtros.append(f"{''.join(partes)}concat=n={n}:v=0:a=1{''.join(',' + f for f in som)}[fala]")
    if (proj.get("legendas") and proj.get("transcricoes")) or proj.get("textos"):
        CACHE.mkdir(parents=True, exist_ok=True)
        atual = runpy.run_path(__file__)  # texto com o código atual: servidor aberto antes de uma mudança exportava diferente da prévia
        atual["arquivo_ass"](proj, W, H, CACHE / "legenda.ass")  # ffmpeg roda com cwd=CACHE: caminho sem "C:" para escapar
        (CACHE / "fontes").mkdir(exist_ok=True)
        shutil.copy(AQUI / "fontes" / "Poppins-ExtraBold.ttf", CACHE / "fontes" / "Poppins-ExtraBold.ttf")  # fonte própria da legenda
        filtros.append(f"[{ant}]subtitles=legenda.ass:fontsdir=fontes[v]")
    else:
        filtros.append(f"[{ant}]null[v]")
    mus = proj.get("musica") or {}
    m = arquivo_seguro("musica", mus.get("arquivo")) or arquivo_seguro("video", mus.get("arquivo"))
    if m:
        cmd += ["-stream_loop", "-1", "-i", str(m)]
        # t0 = início na edição, ini = ponto do arquivo, fim = término na edição (mesmo modelo do index.html)
        t0, ini = float(mus.get("t0") or 0), float(mus.get("ini") or 0)
        L = max(min(float(mus.get("fim") or total), total) - t0, 0.05)
        fi = min(float(mus.get("fi") or 0), L / 2); fd = min(float(mus.get("fo", 2) or 0), L / 2)
        fades = (f"afade=t=in:st=0:d={fi:.3f}," if fi else "") + (f"afade=t=out:st={L - fd:.3f}:d={fd:.3f}," if fd else "")
        sb = mus.get("sobe")  # a música sobe para `vol` a partir de `t` (tempo da edição), em `dur` segundos
        vol = (f"volume='{float(mus.get('vol', 0.3))}+({float(sb['vol']) - float(mus.get('vol', 0.3))})*clip((if(isnan(t)\\,0\\,t)-{float(sb['t']) - t0:.3f})/{float(sb.get('dur', 1.5)):.3f}\\,0\\,1)':eval=frame"
               if sb else f"volume={float(mus.get('vol', 0.3))}")
        filtros.append(f"[{n}:a]{vol},atrim={ini:.3f}:{ini + L:.3f},asetpts=PTS-STARTPTS,{fades}"
                       f"adelay={round(t0 * 1000)}:all=1,aresample=48000,aformat=channel_layouts=stereo[m]")
        filtros.append("[fala][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=disabled[a]")  # limitador: soma fala+música nunca passa de 0 dBFS (evita estalo)
    else:
        filtros.append("[fala]alimiter=limit=0.89:level=disabled[a]")
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "grafo.txt").write_text(";\n".join(filtros), "utf-8")  # grafo grande (câmera suave): em arquivo, não na linha de comando
    cmd += ["-/filter_complex", "grafo.txt", "-map", "[v]", "-map", "[a]", "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-pix_fmt", "yuv420p",  # placa de vídeo (NVENC)
           
            *(["-b:v", f"{int(proj['mbps'])}M", "-maxrate", f"{float(proj.get('teto') or proj['mbps'] * 1.5):g}M", "-bufsize", f"{float(proj.get('teto') or proj['mbps']) * (1 if proj.get('teto') else 2):g}M"]  # teto: opcional, taxa final colada no alvo
              if proj.get("mbps") else ["-cq", "20", "-b:v", "0"]), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(saida)]
    return cmd, total


def destino_padrao(nome):
    """midia/videos finais/<pasta do projeto> (pasta do 1º clipe ou o nome da edição)."""
    texto = (EDICOES / f"{nome}.json").read_text("utf-8")
    m = re.search(r'"arquivo":\s*"([^"/]+)/', texto)
    return FINAIS / (json.loads(texto).get("pasta") or (m and m.group(1)) or nome)


def renderizar(nome, op):
    try:
        proj = json.loads((EDICOES / f"{nome}.json").read_text("utf-8"))
        # opções da janela de exportar valem só para esta exportação, não alteram a edição
        proj.update({k: op[k] for k in ("qualidade", "fps", "mbps", "teto") if op.get(k)})
        destino = Path(op.get("pasta") or destino_padrao(nome))
        destino.mkdir(parents=True, exist_ok=True)
        base = "".join(c for c in (op.get("arquivo") or nome) if c not in '\\/:*?"<>|').strip() or nome
        saida = destino / f"{base.removesuffix('.mp4')}.mp4"
        if saida.exists():  # nunca sobrescreve: ganha data e hora no nome
            saida = destino / f"{saida.stem}-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
        cmd, total = comando_render(proj, saida)
        render.update(estado="gerando", progresso=0, arquivo=str(saida), rel=str(saida), erro=None)
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=CACHE)
        for linha in pr.stdout:
            if linha.startswith("out_time_us=") and linha[12:].strip().isdigit():
                render["progresso"] = min(99, int(int(linha[12:]) / 1e6 / max(total, 0.1) * 100))
        erro = pr.stderr.read()
        if pr.wait() != 0:
            raise RuntimeError(erro[-800:])
        render.update(estado="pronto", progresso=100)
    except Exception as e:
        render.update(estado="erro", erro=str(e))


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def enviar(self, corpo, tipo="application/json", cod=200):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def arquivo(self, p: Path, tipo):
        tam = p.stat().st_size
        rng = self.headers.get("Range")
        ini, fim = 0, tam - 1
        if rng and rng.startswith("bytes="):  # Range é obrigatório para o player pular no vídeo
            a, _, b = rng[6:].split(",")[0].partition("-")
            ini = int(a) if a else max(0, tam - int(b))
            fim = int(b) if a and b else tam - 1
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(ini)
            falta = fim - ini + 1
            try:
                while falta > 0:
                    bloco = f.read(min(1 << 20, falta))
                    if not bloco:
                        break
                    self.wfile.write(bloco)
                    falta -= len(bloco)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        if u.path in ("/", "/index.html"):
            return self.enviar((AQUI / "index.html").read_bytes(), "text/html; charset=utf-8")
        if u.path == "/api/midia":
            out = {}
            for tipo, pasta in PASTAS.items():
                pasta.mkdir(parents=True, exist_ok=True)
                out[tipo] = [{"nome": p.relative_to(pasta).as_posix(),
                              **({"dur": 0, "audio": False} if tipo == "imagem" else info(p))}
                             for p in sorted(pasta.rglob("*")) if p.suffix.lower() in EXT[tipo] and not p.name.startswith("_")]
            return self.enviar(out)
        if u.path == "/api/edicao":
            p = EDICOES / f"{nome_edicao(q.get('nome'))}.json"
            return self.enviar(json.loads(p.read_text("utf-8")) if p.exists() else
                               {"versao": 0, "formato": "16:9", "clipes": [], "musica": None})
        if u.path == "/api/render":
            return self.enviar(render)
        if u.path.startswith("/fontes/") and (AQUI / "fontes" / Path(u.path).name).is_file():
            return self.enviar((AQUI / "fontes" / Path(u.path).name).read_bytes(), "font/ttf")
        if u.path in ("/recursos.js", "/estilo.css"):
            tipo = "text/javascript" if u.path.endswith(".js") else "text/css"
            return self.enviar((AQUI / u.path[1:]).read_bytes(), tipo + "; charset=utf-8")
        if u.path == "/icone.png":
            return self.arquivo(AQUI / "icone.png", "image/png")
        if u.path == "/api/destino":
            return self.enviar({"pasta": str(destino_padrao(nome_edicao(q.get("nome"))))})
        if u.path == "/api/filtros":  # filtros de cor salvos pelo usuário, valem para todos os projetos
            return self.enviar(json.loads(FILTROS.read_text("utf-8")) if FILTROS.exists() else {})
        if u.path == "/api/modelo":
            return self.enviar(json.loads(MODELO.read_text("utf-8")))
        if u.path == "/api/edicoes":
            return self.enviar(sorted(p.stem for p in EDICOES.glob("*.json")))
        if u.path.startswith("/midia/"):
            _, _, tipo, nome = u.path.split("/", 3)
            p = arquivo_seguro(tipo, urllib.parse.unquote(nome))
            if not p:
                return self.enviar({"erro": "não encontrado"}, cod=404)
            if tipo == "imagem":
                return self.arquivo(p, TIPO_IMG.get(p.suffix.lower(), "application/octet-stream"))
            # preview usa o proxy 720p (feito pelo gabarito.py) quando existe; a exportação usa sempre o original
            px = CACHE / "proxy" / (hashlib.md5(str(p.resolve()).encode()).hexdigest() + ".mp4")
            return self.arquivo(px if px.exists() and px.stat().st_mtime >= p.stat().st_mtime else p,  # proxy velho (arquivo trocado depois) não vale
                                 "video/mp4" if p.suffix.lower() in EXT_VIDEO else "audio/mpeg")
        if u.path == "/api/miniatura":
            p = arquivo_seguro("video", q.get("arquivo")) or arquivo_seguro("imagem", q.get("arquivo"))
            if not p:
                return self.enviar({"erro": "não encontrado"}, cod=404)
            if p.suffix.lower() in EXT_IMG:
                return self.arquivo(p, TIPO_IMG[p.suffix.lower()])
            t = float(q.get("t", 0))
            CACHE.mkdir(parents=True, exist_ok=True)
            alt = 720 if q.get("h") == "720" else 90
            jpg = CACHE / (hashlib.md5(f"{p}{p.stat().st_mtime}{t:.1f}{'' if alt == 90 else alt}".encode()).hexdigest() + ".jpg")
            if not jpg.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1",
                                "-vf", f"scale=-2:{alt}", str(jpg)])
            return self.arquivo(jpg, "image/jpeg") if jpg.exists() else self.enviar({}, cod=500)
        if u.path == "/saida" and render["arquivo"]:
            p = Path(render["arquivo"])
            if p.exists():
                return self.arquivo(p, "video/mp4")
        self.enviar({"erro": "rota desconhecida"}, cod=404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        nome = nome_edicao(q.get("nome"))
        if u.path == "/api/edicao":
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            assert isinstance(dados.get("clipes"), list)
            EDICOES.mkdir(parents=True, exist_ok=True)
            p = EDICOES / f"{nome}.json"
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
            os.replace(tmp, p)
            return self.enviar({"ok": True})
        if u.path == "/api/render":
            if render["estado"] == "gerando":
                return self.enviar({"erro": "já gerando"}, cod=409)
            op = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            render.update(estado="gerando", progresso=0, erro=None)
            threading.Thread(target=renderizar, args=(nome, op), daemon=True).start()
            return self.enviar({"ok": True})
        if u.path == "/api/abrir-pasta":  # abre no Explorador: ?tipo=&pasta= (biblioteca) ou ?de= (exportação)
            alvo = Path(q["de"]) if q.get("de") else PASTAS.get(q.get("tipo"), PASTAS["video"]) / q.get("pasta", "")
            while not alvo.is_dir() and alvo != alvo.parent:  # ainda não existe: abre a de cima (nunca abre arquivo)
                alvo = alvo.parent
            os.startfile(alvo)
            return self.enviar({"pasta": str(alvo)})
        if u.path == "/api/escolher-pasta":  # janela do Windows para escolher a pasta de destino
            import tkinter as tk
            from tkinter import filedialog
            raiz = tk.Tk(); raiz.withdraw(); raiz.attributes("-topmost", True)
            pasta = filedialog.askdirectory(parent=raiz, title="Salvar vídeo em", initialdir=q.get("de") or str(FINAIS))
            raiz.destroy()
            return self.enviar({"pasta": str(Path(pasta)) if pasta else ""})
        if u.path == "/api/filtros":
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            assert isinstance(dados, dict) and all({"b", "c", "s"} <= set(v) and all(isinstance(v[x], (int, float)) for x in "bcs") for v in dados.values())
            FILTROS.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
            return self.enviar({"ok": True})
        if u.path == "/api/modelo":
            dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            assert isinstance(dados.get("regioes"), list) and dados["regioes"]
            MODELO.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
            return self.enviar({"ok": True})
        if u.path == "/api/upload":  # arquivo arrastado para o editor: vai para midia/<tipo>/<pasta do projeto>/
            ext = Path(q.get("arquivo", "")).suffix.lower()
            tipo = next((t for t, e in EXT.items() if ext in e), None)
            nome_arq = Path(q.get("arquivo", "")).name
            pasta = "".join(c for c in q.get("pasta", "") if c.isalnum() or c in " -_")
            if not tipo or not nome_arq or nome_arq.startswith((".", "_")):
                return self.enviar({"erro": "tipo de arquivo não aceito"}, cod=400)
            base = PASTAS[tipo] / pasta if pasta else PASTAS[tipo]
            base.mkdir(parents=True, exist_ok=True)
            destino, k = base / nome_arq, 1
            while destino.exists():  # nunca sobrescreve
                destino, k = base / f"{Path(nome_arq).stem} ({k}){ext}", k + 1
            falta = int(self.headers.get("Content-Length", 0))
            tmp = destino.with_name(destino.name + ".parcial")
            with open(tmp, "wb") as f:
                while falta > 0:
                    bloco = self.rfile.read(min(1 << 20, falta))
                    if not bloco:
                        break
                    f.write(bloco)
                    falta -= len(bloco)
            if falta:
                tmp.unlink(missing_ok=True)
                return self.enviar({"erro": "envio interrompido"}, cod=400)
            os.replace(tmp, destino)
            if tipo == "video":
                threading.Thread(target=gerar_proxy, args=(destino,), daemon=True).start()
            return self.enviar({"ok": True, "tipo": tipo, "nome": destino.relative_to(PASTAS[tipo]).as_posix()})
        self.enviar({"erro": "rota desconhecida"}, cod=404)


def limitar_cpu():
    # mesmo teto de ferramentas/limite-cpu.mjs: metade das threads e prioridade abaixo do normal (o FFmpeg herda)
    n = int(os.environ.get("LIMITE_CPU", (os.cpu_count() or 2) // 2))
    if os.name != "nt" or not n:
        return
    import ctypes
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    eu = ctypes.c_void_p(k.GetCurrentProcess())
    k.SetPriorityClass(eu, 0x4000)
    k.SetProcessAffinityMask(eu, ctypes.c_size_t((1 << n) - 1))


if __name__ == "__main__":
    limitar_cpu()
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 3010
    print(f"Editor em http://localhost:{porta}")
    ThreadingHTTPServer(("127.0.0.1", porta), H).serve_forever()
