# GOW III Mobile | Edge 30 Ultra
Rodada 2, branch `research/edge30-30fps`. Meta: **30 FPS sustentados**, ritmo normal de jogo e áudio sincronizado, sem afirmar ganhos até medir no aparelho.
 
## O que mudou
- Perfil opcional na tela inicial do APK Bionic: renderização interna 720p, timing nativo do motor (60), limite de apresentação 30 FPS, VSync e 2 quadros em fila. O perfil não escolhe driver, não toca nos saves e não altera configurações de quem não o aplica. A resolução só é aplicada pelo sistema de validação já existente para executáveis compatíveis.
- O apresentador AHardwareBuffer reaproveita a geometria da camada enquanto dimensões e modo não mudam. Visibilidade e opacidade são configuradas no primeiro quadro da camada; mudança de escala, dimensão ou criação de nova superfície reaplica o necessário. Sincronização, callbacks e fences continuam no mesmo caminho.
- Diagnóstico de quadros na tela inicial, desligado por padrão. Usa os contadores de flip já presentes no jogo; não equivale a FPS físicos exibidos pela tela.

- Consultas Vulkan repetidas de capacidade de um mesmo formato de imagem agora são reaproveitadas por dispositivo, inclusive em cenas que abrem muitas texturas. A criação, os uploads, a qualidade e a sincronização dos recursos não foram modificados.
- O diagnóstico registra quantos quadros passam de 34 ms em cada janela, mesmo quando todo o trecho fica lento.

## Ponto de partida medido
A captura anterior em 480p, com Turnip personalizado, teve 26,8 FPS em média nas 31 janelas, mínimo de 18,7 FPS por janela e uma pausa de 400 ms junto de 126,9 MB de uploads de imagens. Não houve compilação de shaders registrada. Esses números não são resultado de 720p; o reaproveitamento das consultas é uma otimização de CPU com ganho ainda a medir.

## Como medir
1. Testar a mesma edição/atualização e o mesmo save, driver e modo da tela. Desligar gravação, não carregar durante o teste e anotar temperatura inicial. Após compilar/carregar o cache ARM64, repetir o mesmo trecho de combate a frio e depois de 15 minutos. Não use a primeira compilação como benchmark.
2. Use renderização interna em 720p, não apenas saída de tela em 1280×720. Mantenha o mesmo Turnip e efeitos ao repetir o teste. Compare revisões inicialmente em 720p; 480p fica disponível apenas para isolamento de gargalo.
3. Ativar diagnóstico só para uma rodada curta; exportar o log pelo app. Conferir mediana dos flips, percentil 99 do tempo entre flips e travadas; validar ritmo e áudio. Se houver ADB, observar também o histograma físico da camada do jogo com [SurfaceFlinger timestats](https://developer.android.com/topic/performance/issues/slow-session). Para apresentação de 30 FPS, o orçamento é de cerca de 33,3 ms por quadro; a média isolada não basta.
4. Comparar Vulkan do sistema e Turnip só depois de fixar o perfil. Testar retomada após pausa e redimensionamento da superfície, e não alterar filtros, sombras ou filas junto da primeira comparação.
