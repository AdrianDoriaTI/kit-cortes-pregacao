# Editor visual (bônus, opcional)

Uma tela de edição no estilo CapCut que roda no seu computador e edita os mesmos arquivos `edicoes/*.json` que o assistente. Você ajusta na mão e o assistente ajusta por conversa, no mesmo projeto.

Tem: vídeo vertical ou horizontal, biblioteca de vídeos, músicas e imagens (arraste para enviar), linha do tempo com corte, legendas selecionáveis (arraste para marcar várias, mova juntas por botões ou setas) e trilha própria de textos, galerias de transições, filtros de cor (salvos para todos os projetos), efeitos e textos com fontes, estilos e animações, legenda em frase fixa, enquadramento com zoom (inclusive afastar) e posição vertical, layout de gameplay (câmera + jogo), decodificação e render na placa NVIDIA, e janela de exportar com pasta, nome, resolução (até 4K), 30 ou 60 fps, taxa de bits, teto de taxa e tamanho estimado.

## Instalar
Peça ao assistente: "instale o editor". Ele pergunta o nome que você quer dar ao seu aplicativo e roda:

    powershell -ExecutionPolicy Bypass -File opcional\editor\instalar-editor.ps1 -Nome "NOME ESCOLHIDO"

Abre pelo atalho na Área de Trabalho (usa o Edge). Para abrir uma edição específica: http://localhost:3010/?nome=meu-corte
