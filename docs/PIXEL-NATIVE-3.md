# GOW III Pixel Code: migração para 3.0.0 Bionic

Base: código 3.0.0 Bionic `ab63209f53442e7e7f025fd09d06198e0c46e102`, apontado pelo [lançamento do Daedalus](https://github.com/erickmendes22/gow3_android_daedalus_fork/releases/tag/v3.0.0-daedalus-bionic). O renderizador Snapdragon coincide com o código do runtime de origem `a87b1894d4dd` antes dos ajustes Pixel Code. O APK oficial é verificado pelo SHA-256 do release. CPU AOT, recompilador, probes, apresentações Snapdragon/Mali, drivers e GPU Mali são preservados; somente o renderizador Snapdragon é recompilado e a opção de diagnóstico é propagada no início do jogo. Verificamos compatibilidade de símbolos e dependências do novo renderizador e a identidade AOT dos dois runtimes. O APK não inclui arquivos do jogo.

O perfil Edge 30 Ultra aplica 720p de renderização, saída em 720p, alvo de 30 FPS na política unificada da 3.0, duas imagens em fila e filtro espacial desligado. Não altera sombras, driver nem arquivos salvos. Os ajustes de cache de formatos Vulkan, consulta da fila, telemetria de alocação e redução de depuração das rodadas anteriores foram portados para o renderizador Snapdragon. A otimização antiga no bridge SurfaceControl não foi aplicada sobre o compositor novo: mantivemos o mecanismo de pacing da 3.0 intacto.

## Instalação e comparação

- A série FEX 2.1.6 fica na branch `research/edge30-30fps`, com o pacote `com.gow3.android.bionic`. A prévia ARM64 usa `com.gow3.android.bionic.ub2`, portanto pode coexistir com ela. Se a 3.0 oficial já estiver instalada, usa o mesmo pacote mas uma assinatura diferente; não desinstale nem apague dados sem exportar os saves.
- Ao iniciar, a 3.0 vai compilar o jogo para ARM64 localmente. Aguarde essa etapa e valide o log AOT antes de medir; não inclua a primeira compilação no benchmark.
- No mesmo save, mantenha Turnip e sombras, aplique o perfil Edge, aqueça o aparelho e repita a transição do Cérbero e o trecho lento. Use o diagnóstico para comparar p99, quadros acima de 34 ms e picos de alocação. A referência FEX em 720p foi 25,7 FPS de média, mínimo por janela de 13,5 e pior intervalo de 566,5 ms; não representa esta build.

## Preview 2: confirmação do perfil e fechamento 23

A tela inicial distingue preferências salvas de uma execução que confirmou o patch interno de 720p e o limitador de 30 FPS. A confirmação só aparece após o log desta seleção registrar os dois; não significa que a taxa medida foi de 30 FPS. O registro da Preview 1 confirmou esses ajustes, mas o GPU parser encerrou o jogo ao encontrar um pacote PM4 tipo 0 na saída da abertura. O log não comprova a origem do pacote.

No Snapdragon, sob o perfil Edge e com o patch e limitador validados, a fila mantém uma cópia própria dos comandos principais até terminar de consumi-los. Isso protege contra alterações na memória original durante a leitura. Se o erro reaparecer, a build registra profundidade, posição, tamanho restante e presença da cópia; o comando não é ignorado. Não foi alterado o caminho da GPU Mali. Confirmar no aparelho a passagem pela mesma transição antes de medir FPS em gameplay.
