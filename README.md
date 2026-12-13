# Kit de cortes de pregação

Transforma a gravação de um culto em vídeos verticais com legenda, conversando com o Claude Code (Anthropic) ou com o Codex (ChatGPT). Legenda, textos, efeitos, música e enquadramento ficam editáveis.

> **Atenção:** leia as seções abaixo antes de usar. Elas explicam o que é cada coisa e como o projeto funciona.

## Veja um exemplo
[Vídeo de teste: corte "fornalha"](exemplo/video-teste-corte-fornalha.mp4) (49 s), editado neste sistema, mostra o padrão atual: enquadramento no pregador, legenda palavra a palavra e final com a chamada.

É só um exemplo para avaliação: não republique sem autorização da igreja. Música: "Inspired", de Kevin MacLeod (incompetech.com), licença [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/).

## 1. Começar
Use **um** dos dois assistentes.

### Com o Claude Code
1. Instale o [Claude Code](https://claude.com/claude-code) (precisa de conta paga da Anthropic).
2. Abra o Claude Code numa pasta vazia e escreva:

   > Acesse https://github.com/AdrianDoriaTI/kit-cortes-pregacao, leia o README e o CLAUDE.md, baixe o projeto, verifique minha máquina e faça a instalação completa. Explique cada passo e peça autorização antes de instalar.

O Claude confere o que já existe no seu computador e instala só o que faltar.

### Com o Codex (ChatGPT)
1. Precisa de um plano do ChatGPT com Codex (Plus, Pro, Business, Edu ou Enterprise).
2. Instale o Codex no Windows. No PowerShell:

       powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"

   Há também o aplicativo para computador e a extensão do VS Code: https://github.com/openai/codex
3. Abra o Codex numa pasta vazia, entre com a conta do ChatGPT e escreva:

   > Acesse https://github.com/AdrianDoriaTI/kit-cortes-pregacao, leia o README, o AGENTS.md e o CLAUDE.md, baixe o projeto nesta pasta, verifique minha máquina e faça a instalação completa. Explique cada passo e peça autorização antes de instalar.

4. Depois de baixado, abra o Codex sempre dentro da pasta do projeto, para ele ler o `AGENTS.md`.

Observações do Codex:
- Use no Windows direto (PowerShell), não no WSL. O Codex recomenda o Windows 11.
- Ele vai pedir aprovação para instalar programas, usar a internet ou mexer fora da pasta do projeto. Leia o pedido antes de aprovar. Não é preciso liberar acesso total.
- Se ele disser que não achou a placa de vídeo, peça: "rode nvidia-smi fora do sandbox".
- Para limpar a conversa: `/new` (ou `/compact` para resumir a atual).

No restante deste guia, onde está "Claude", vale também para o Codex.

## 2. O que a máquina precisa ter

| Item | Para quê | Como conferir |
|---|---|---|
| Windows 10 ou 11 | o kit foi feito para ele | `winver` |
| Placa NVIDIA com driver atualizado | transcrição e vídeo rodam nela (**obrigatório**) | `nvidia-smi` |
| Espaço livre (10 GB ou mais) | modelo de voz e vídeos | Explorador de Arquivos |
| Python 3.13 | roda as ferramentas | `py -3.13 --version` |
| FFmpeg | monta o vídeo | `ffmpeg -version` |
| yt-dlp | baixa o vídeo de um link | `yt-dlp --version` |
| Git | baixa o projeto e guarda o histórico | `git --version` |
| faster-whisper e bibliotecas CUDA | transcrevem a fala | instalados pelo `instalar.ps1` |
| Microsoft Edge | só para o editor visual | já vem no Windows |

`powershell -ExecutionPolicy Bypass -File ferramentas\verificar.ps1` mostra o que há e o que falta. `instalar.ps1` instala.

## 3. Como usar
- Coloque o vídeo em `midia/videos/` ou mande o link.
- Peça em português: "faça um corte sobre tal parte", "a legenda está baixa", "troque esta palavra", "tire o desfoque do final".
- Antes de gerar, ele mostra a primeira e a última frase e um quadro. O vídeo final só sai quando você pedir.
- Quer melhorar algo? Peça sugestões. O que você aprovar vira o novo padrão.

## 4. Organização dos arquivos

| Arquivo ou pasta | O que é |
|---|---|
| `CLAUDE.md` | regras que o assistente segue em toda sessão (Claude e Codex) |
| `AGENTS.md` | entrada do Codex: aponta para o `CLAUDE.md` e traz o que muda nele |
| `docs/estilo-cortes.md` | o padrão visual dos cortes |
| `docs/estado-atual.md` | resumo do que foi feito e do próximo passo |
| `docs/historico.md` | detalhes antigos, lidos só quando necessário |
| `config.json` | chamada final, cores, música e zoom |
| `edicoes/` | um arquivo por corte, com tudo editável |
| `midia/` | seus vídeos, músicas e imagens (não vão para o GitHub) |
| `motor/`, `ferramentas/` | o programa que transcreve e monta |

## 5. Economia de tokens
Tokens são o consumo do seu plano. Para gastar menos:
- **RTK** resume a saída dos comandos: https://github.com/rtk-ai/rtk
- **token-savior** acha trechos de código sem ler arquivos inteiros: https://github.com/Mibayy/token-savior
- **Skills** (instruções prontas para uma tarefa): só as que forem úteis, como `humanizer` para textos e legendas.
- **Documentos curtos:** o Claude lê o estado atual, não o histórico inteiro.
- **Limpar a conversa:** quando ela estiver grande, o Claude sugere salvar o status. Depois você digita `/clear` (no Codex, `/new`).

## 6. Opcional: seu próprio editor de vídeo
Uma tela no estilo CapCut para ajustar na mão ou editar outros vídeos. Vertical ou horizontal, linha do tempo, legendas e textos, efeitos, e exportação com 30 ou 60 fps, taxa de bits e tamanho estimado. Ele edita os mesmos arquivos que o Claude. Peça "instale o editor" e escolha o nome do seu aplicativo. Detalhes: [opcional/editor/LEIA-ME.md](opcional/editor/LEIA-ME.md).

## 7. Cuidados
- Publique só com autorização da igreja e de quem aparece.
- Confira a legenda: a transcrição erra nomes e referências bíblicas.
- Música: o Claude procura faixas livres de direitos autorais, de preferência sem exigir crédito. Quando exigir, ele entrega o texto para a descrição. Você também pode escolher a sua.
- O enquadramento não acompanha o pregador sozinho: o Claude olha os quadros e marca as posições.

A fonte Poppins é distribuída sob a licença em `motor/fontes/OFL.txt`.
