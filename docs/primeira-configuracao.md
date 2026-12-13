# Primeira configuração

Explique cada passo em uma linha e peça autorização antes de instalar qualquer coisa.

## 1. Máquina e programas
Se a pasta ainda não existe, `git clone` do repositório. Rode `powershell -ExecutionPolicy Bypass -File ferramentas\verificar.ps1` e explique o que há e o que falta. Sem placa NVIDIA, pare e avise. Sem `winget`, oriente a instalar o "Instalador de Aplicativo" da Microsoft Store.

Só se faltar algo: `powershell -ExecutionPolicy Bypass -File instalar.ps1`. A primeira transcrição baixa o modelo de voz (cerca de 1,6 GB).

## 2. Organização
- Pasta clonada: `git remote rename origin kit` (assim dá para puxar atualizações e nada é enviado ao repositório do kit). Sem git: `git init`. Repositório próprio no GitHub é opcional e privado.
- Preencher `config.json` perguntando: chamada final, onde assistir (`onde`), cores e música (só arquivo que a pessoa tenha direito de usar, copiado para `midia/musica/`).

## 3. Economia de tokens (recomendado)
Antes de instalar, leia o README atual de cada projeto, pois os comandos mudam.
- **RTK** (compacta a saída dos comandos): `winget install rtk-ai.rtk` e depois `rtk init -g`. https://github.com/rtk-ai/rtk
- **token-savior** (MCP que busca no código sem ler arquivos inteiros; útil se a pessoa for evoluir o editor): pacote `token-savior-recall` em um venv próprio, registrado com `claude mcp add --scope user`. https://github.com/Mibayy/token-savior
- **Skills** só quando ajudarem (ex.: `humanizer`, para textos e legendas). Não instalar o que não for usar.

## 4. Editor visual (bônus)
Explique em duas linhas o que é (`opcional/editor/LEIA-ME.md`) e pergunte se a pessoa quer. Se quiser, pergunte o nome do aplicativo e instale.

## 5. Fechar
Anotar em `docs/estado-atual.md` o que foi instalado e sugerir um primeiro corte de teste.
