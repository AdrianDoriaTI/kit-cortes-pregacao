# Editor visual (bônus, opcional)

Uma tela de edição no estilo CapCut que roda no seu computador e edita os mesmos arquivos `edicoes/*.json` que o assistente. Você ajusta na mão e o assistente ajusta por conversa, no mesmo projeto.

Tem: vídeo vertical ou horizontal, biblioteca de vídeos, músicas e imagens (arraste para enviar), linha do tempo com corte, legenda e textos editáveis, efeitos que dá para ver, trocar e remover, enquadramento e zoom, transições, e janela de exportar com pasta, nome, resolução, 30 ou 60 fps, taxa de bits e tamanho estimado.

## Instalar
Peça ao assistente: "instale o editor". Ele pergunta o nome que você quer dar ao seu aplicativo e roda:

    powershell -ExecutionPolicy Bypass -File opcional\editor\instalar-editor.ps1 -Nome "NOME ESCOLHIDO"

Abre pelo atalho na Área de Trabalho (usa o Edge). Para abrir uma edição específica: http://localhost:3010/?nome=meu-corte
