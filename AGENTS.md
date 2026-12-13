# AGENTS.md — Cortes de pregação (Codex)

**Antes de qualquer coisa, leia `CLAUDE.md` inteiro e siga-o.** As regras do projeto ficam só lá; valem para você também (onde diz "Claude" ou "Claude Code", entenda Codex). Este arquivo traz só o que muda no Codex.

## Ambiente
- Rode no Windows nativo, em PowerShell, **não no WSL**: os comandos, o `.venv` em `%LOCALAPPDATA%` e os atalhos são do Windows.
- Modo recomendado: `workspace-write` com aprovação `on-request`. Não peça nem sugira `danger-full-access`.
- Instalar programas (`winget`, `pip`), baixar (`yt-dlp`, modelo de voz), criar o ambiente em `%LOCALAPPDATA%` e criar atalhos saem da pasta do projeto ou usam a rede: peça aprovação para o comando, dizendo o que faz.
- A placa de vídeo pode não aparecer dentro do sandbox. Se `nvidia-smi`, NVENC ou CUDA falharem, repita o comando pedindo aprovação para rodar fora do sandbox antes de concluir que a placa não serve. **Nunca** troque por processador.

## Na configuração (substitui a parte de tokens de `docs/primeira-configuracao.md`)
- RTK: `winget install rtk-ai.rtk`, depois `rtk init -g --codex` e reiniciar o Codex.
- token-savior: registrar com `codex mcp add token-savior -- <comando do servidor>` (ver o README do projeto dele), no lugar de `claude mcp add`.
- Conferir os comandos nos READMEs atuais antes de instalar.

## Conversa
Não existe `/clear`: onde as regras pedem `/clear`, sugira `/new` (conversa nova) ou `/compact` (resume a atual). `/status` mostra o uso do contexto.
