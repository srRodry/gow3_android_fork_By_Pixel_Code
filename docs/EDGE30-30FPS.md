# GOW III Mobile | Edge 30 Ultra
Rodada 1, branch `research/edge30-30fps`. Meta: **30 FPS sustentados**, ritmo normal de jogo e áudio sincronizado, sem afirmar ganhos até medir no aparelho.
 
## O que mudou
- Perfil opcional na tela inicial do APK Bionic: renderização 480p, timing nativo do motor (60), limite de apresentação 30 FPS, VSync e 2 quadros em fila. O perfil não escolhe driver, não toca nos saves e não altera configurações de quem não o aplica. A resolução só é aplicada pelo sistema de validação já existente para executáveis compatíveis.
- O apresentador AHardwareBuffer reaproveita a geometria da camada enquanto dimensões e modo não mudam. Visibilidade e opacidade são configuradas no primeiro quadro da camada; mudança de escala, dimensão ou criação de nova superfície reaplica o necessário. Sincronização, callbacks e fences continuam no mesmo caminho.
- Diagnóstico de quadros na tela inicial, desligado por padrão. Usa os contadores de flip já presentes no jogo; não equivale a FPS físicos exibidos pela tela.

## Como medir
1. Testar a mesma edição/atualização e o mesmo save, driver e modo da tela. Desligar gravação, não carregar durante o teste e anotar temperatura inicial. Após compilar/carregar o cache ARM64, repetir o mesmo trecho de combate a frio e depois de 15 minutos. Não use a primeira compilação como benchmark.
2. A/B com 720p e 480p, ambos limitados a 30 e com as demais variáveis iguais. 480p tem cerca de 56% menos pixels internos brutos que 720p, mas isso não se converte diretamente em FPS. Ganho consistente indica pressão gráfica; pouca diferença pede investigação de CPU, sincronização ou compilação de shaders.
3. Ativar diagnóstico só para uma rodada curta; exportar o log pelo app. Conferir mediana dos flips, percentil 99 do tempo entre flips e travadas; validar ritmo e áudio. Se houver ADB, observar também o histograma físico da camada do jogo com [SurfaceFlinger timestats](https://developer.android.com/topic/performance/issues/slow-session). Para apresentação de 30 FPS, o orçamento é de cerca de 33,3 ms por quadro; a média isolada não basta.
4. Comparar Vulkan do sistema e Turnip só depois de fixar o perfil. Testar retomada após pausa e redimensionamento da superfície, e não alterar filtros, sombras ou filas junto da primeira comparação.
