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

## Rodada 3: transições e CPU de renderização, sem cortar qualidade

O log L1 do Edge 30 Ultra confirmou 720p interno, teto de 30 FPS, sombras ligadas e Turnip customizado. Nas 33 janelas, a média foi 25,7 FPS; 977/4.243 intervalos ficaram acima de 34 ms. A última parte desceu para 13,5 FPS. As duas piores travadas, 566,5 e 433,4 ms, coincidiram com 430,8 e 308,0 ms no temporizador amplo de criação de imagens. Não houve compilação de shaders nesse log. O trecho final teve cerca de 2.000 desenhos por quadro e pouca criação de imagens, portanto reduzir picos de alocação não basta para garantir 30 FPS.

- No jogo normal em Android, a criação de imagens não formata nem envia nomes de depuração para o driver. Validação, diagnóstico de falha e o opt-in `GOW3_VK_IMAGE_DEBUG_NAMES=1` preservam os nomes.
- O caminho que roda por desenho não bloqueia a fila nem consulta o contador Vulkan quando o primeiro trabalho de limpeza ainda nem foi enviado à GPU. Após o envio, a ordem das operações e a verificação de conclusão continuam as mesmas. O contador de desenhos de diagnóstico também não faz operação atômica quando o diagnóstico está desligado.
- Com o diagnóstico ligado, travadas agora separam tempo de `vmaCreateImage` do total de criação de imagens e reportam quantidade e tamanho dos blocos de memória que o alocador pediu ao Vulkan. O tempo do VMA inclui criação, subalocação e vínculo, não só a alocação de memória física. Os contadores de blocos são do alocador inteiro, não só de texturas. [VMA: orçamento de memória](https://gpuopen-librariesandsdks.github.io/VulkanMemoryAllocator/html/staying_within_budget.html) e [Vulkan: semáforos temporais](https://docs.vulkan.org/spec/latest/chapters/synchronization.html#synchronization-semaphores).
- Mantidos resolução, sombras, driver, orçamento de memória, readbacks, ordem dos desenhos e sincronização. Sem evidência de que o custo vem de criar blocos grandes, não aumentamos a reserva de RAM e não forçamos o reuso de imagens ainda em uso pela GPU.

Repetir a transição do Cérbero e o trecho final do L1 com o mesmo driver, save, efeitos e limite de 30 FPS. Comparar pausas, proporção acima de 34 ms e o novo detalhamento de alocação. Conferir também uma rodada sem o diagnóstico para avaliar a fluidez sem a sobrecarga da coleta.
