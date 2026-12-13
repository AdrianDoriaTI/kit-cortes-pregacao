"""Transcrição por palavra. Uso: python transcrever.py <video> <saida.json>
Exige placa de vídeo NVIDIA (não usa o processador). MODELOS_VOZ (opcional) = pasta dos modelos."""
import os, sys, json, glob, site

for base in site.getsitepackages():
    for d in glob.glob(os.path.join(base, "nvidia", "*", "bin")):
        os.add_dll_directory(d); os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel

video, saida = sys.argv[1:3]
m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="float16",
                 download_root=os.environ.get("MODELOS_VOZ"))
gen, info = m.transcribe(video, language="pt", beam_size=5, vad_filter=True, word_timestamps=True,
                         condition_on_previous_text=False, initial_prompt="Pregação em uma igreja, em português.")
dur = info.duration
segs = [{"inicio": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(),
         "palavras": [{"p": w.word.strip(), "i": round(w.start, 2), "f": round(w.end, 2)} for w in s.words or []]}
        for s in gen]
json.dump({"duracao": dur, "segmentos": segs}, open(saida, "w", encoding="utf-8"), ensure_ascii=False)
print("ok", len(segs), "segmentos")
