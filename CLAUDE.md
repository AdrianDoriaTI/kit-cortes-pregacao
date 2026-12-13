# CLAUDE.md — Cortes de pregação

Responda em português, curto, conclusão primeiro.

## Primeira vez ("configure este projeto")
Leia o `README.md` e siga `docs/primeira-configuracao.md`. Nas outras sessões, não releia.

## No início de cada sessão
Ler `docs/estado-atual.md`. Visual: `docs/estilo-cortes.md` (ler antes de editar). Antigo: `docs/historico.md`, só a seção necessária.

## Regras de todo vídeo
1. Placa de vídeo, nunca o processador (NVDEC, NVENC, Whisper em CUDA). O desenho do texto é a exceção: o FFmpeg só faz na CPU.
2. Pensamento inteiro: começa na abertura da ideia e termina na conclusão, sem partir frase nem distorcer o que o pregador quis dizer. Conferir a primeira e a última frase antes de renderizar.
3. Nunca esticar a pessoa: vertical = recorte que a mostra.
4. **Tudo editável:** legenda, textos, efeitos, música e enquadramento ficam em campos de `edicoes/<nome>.json`. Nunca gravar texto ou efeito dentro de um vídeo ou imagem. Todo efeito pode ser visto, trocado e removido.
5. Nunca apagar nem sobrescrever vídeo ou edição sem confirmar. A pessoa pode ter ajustado a edição à mão: ler de novo, mudar só o pedido, somar 1 em `versao`.
6. Render final só quando a pessoa pedir; para conferir, um quadro.
7. **Música:** só livre de direitos autorais (no copyright). Priorizar a que nem exige crédito (ex.: Pixabay Music, Biblioteca de Áudio do YouTube no filtro sem atribuição), conferindo a licença da faixa. Se exigir crédito, guardar o texto em `midia/musica/CREDITOS.txt` e entregá-lo junto com o vídeo para a descrição. A pessoa pode escolher a música dela.

## Fazer um corte
1. Baixar (se for link): `yt-dlp -f "b[protocol^=m3u8][height<=1080]/bv*[height<=1080]+ba" --merge-output-format mp4 -o midia/videos/culto.mp4 LINK`
2. Transcrever: `& "$env:LOCALAPPDATA\edicao-cortes\venv\Scripts\python.exe" ferramentas/transcrever.py midia/videos/culto.mp4 transcricoes/culto.json`
3. Escolher o trecho (30–60 s) na transcrição e mostrar a primeira e a última frase.
4. Ver onde está o pregador: `python ferramentas/quadros.py culto.mp4 INI FIM`
5. `python ferramentas/novo_corte.py nome culto.mp4 transcricoes/culto.json INI FIM --camera "INI:0.45,..."`
6. Corrigir a transcrição em `transcricoes` da edição (palavra a palavra: nomes e referências bíblicas).
7. Conferir: `python ferramentas/renderizar.py nome --quadro 5`
8. Com o OK: `python ferramentas/renderizar.py nome` (`--fps 60 --mbps 20` se pedirem).

## Campos da edição
- `formato` (`9:16` ou `16:9`), `fps`, `mbps`.
- `clipes[]`: `ini`, `fim`, `vel`, `vol`, `mudo`, `camera` (`[segundo, x 0..1]`), `camzoom`, `camy`, `cor`, `desfoque`, `abafado`, `afo` (apagar o som no fim), `zoom`, `trans` (transição).
- `efeitos[]`: efeito em um trecho (`t0`, `t1`, `cor`, `desfoque`, `abafado`).
- `legendas`, `legendaY`, `legendaEstilo`, `transcricoes` (palavras: `p`, `i`, `f`).
- `textos[]`: `tipo`, `texto`, `t0`, `t1`, `x`, `y`, `tam`, cores.
- `musica`: `arquivo` (em `midia/musica/`), `vol`, `sobe`, `fi`, `fo`.
`config.json` guarda o padrão dos próximos cortes (chamada, cores, música, zoom).

## Melhorias e editor visual
Sugira melhorias quando couber e deixe a pessoa escolher; o que ela aprovar entra em `docs/estilo-cortes.md` (reescrevendo a regra antiga). O editor visual é opcional: `opcional/editor/LEIA-ME.md`. Perguntar o nome antes de instalar.

## Economia de tokens e continuidade
- Buscar antes de ler; não abrir arquivos grandes inteiros (transcrições e edições: buscar o trecho). Mídia só por `ffprobe`.
- Não criar subagentes para tarefas simples.
- `docs/estado-atual.md`: resumo de até 60 linhas (feito, decisões, pendências, próximo passo). Detalhe antigo em `docs/historico.md`.
- "Salvar o status" = atualizar o estado-atual e fazer commit (push só se houver repositório remoto e a pessoa quiser).
- Quando o contexto estiver grande ou um assunto terminar, sugerir em uma linha: "vale salvar o status? Depois digite /clear para limpar o chat". O `/clear` é a pessoa que digita.
