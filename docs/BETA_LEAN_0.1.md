# Beta Lean 0.1 — `3.0.1-beta-lean` (rebase 0.2 na base 3.0.0 nativa ARM)

## O que é o beta

A **Beta Lean 0.1** (`3.0.1-beta-lean`) é um build experimental do
God of War III — Daedalus Fork (Android/Bionic) focado em **reduzir o
custo de GPU por frame**. É um beta: o objetivo é medir se as mudanças
Lean melhoram o jogo no aparelho real, não entregar uma versão final.

**Correção de base (0.2):** a Beta Lean 0.1 original foi construída
sobre a linha antiga com FEX (`c09b82f`, `versionName`
2.1.6-daedalus.4) — a versão errada. Esta branch
(`beta/lean-gpu-0.2`) faz o rebase da mesma receita Lean para a base
correta, `c396a02` (tag `v3.0.0-pixel-preview.5`, Preview 5, base
Daedalus Bionic 3.0.0 **nativa ARM, sem FEX**). O artefato da CI da
0.1 (run 47453452780) foi descartado para o teste.

**Baseline antiga (linha FEX, NÃO comparável com a base nativa):**
FPS médio **26,6** · GPU **37,27 ms/frame** (58% das amostras acima do
orçamento de 33,3 ms de um frame a 30 FPS) · **446 stalls** (mediana
50,0 ms; p95 85,0 ms). Esses números foram medidos no build FEX e
servem só como referência histórica. A baseline válida para o A/B
agora é a **Preview 5 pura**, medida no teste B0 abaixo.

**O que muda nesta beta:**

- **Perfil Beta Lean** (`tools/android/config/gow3-lean-beta.ini`, opt-in):
  render interno 640×360 com saída 720p (FSR 3 Performance como
  valor-alvo, `preset=3`, divisor 2.0), `frames_queued=1`, sombras
  dinâmicas desligadas. O perfil default (`gow3-default.ini`) está
  inalterado. O perfil agora é baseado no default novo da base 3.0.0
  (`fps_limit=60`, `engine_fps=60`, `vsync=0`, controles UB2
  `patch_msaa_1x`/`ub2_texture_lod`).
- **Botão do perfil Lean no launcher** (novo): na tela inicial, em
  "VÍDEO E DESEMPENHO", "Aplicar perfil Lean: 360p / sombras off"
  aplica de uma vez render 360p, `frames_queued=1` e sombras
  dinâmicas off, gravando o token `pixel_lean` no `gow3.ini` — o
  mesmo mecanismo do perfil Edge 30 Ultra. O status mostra não
  aplicado / salvo / alterado / confirmado na próxima abertura (linha
  `PIXEL_LEAN` no log, verificada por `EdgeProfileStatus`).
- **Cache de pipelines: sem mudança de código nesta beta.** Na base
  3.0.0 o `PipelineCache::CheckCacheProfile()` já isola cada perfil de
  driver no seu próprio diretório (`profile-<hash xxh3>` de
  `profile.CacheKeyFields()`), com o comentário "switching drivers can
  return to each previously warmed cache". Como
  `IsPipelineCacheArchived()` retorna `false` no Android, o caminho de
  diretórios por perfil está ativo e o `Clear()` só limpa o diretório
  do perfil cujo blob interno está danificado — a troca de driver não
  apaga mais o cache aquecido (na baseline FEX, a troca apagou 4.085
  arquivos). O patch de preservação da 0.1 (`ArchiveIncompatible`,
  que renomeava a loja para `<serial>.incompatible-<hash-do-perfil>`)
  **não foi portado** porque o problema que ele resolvia não existe
  mais nesta base.
- **Nenhuma remoção de código morto**: a varredura não encontrou
  código morto comprovado e removível por deleção pura (0 arquivos,
  0 linhas). O resíduo LSFG é cadeia viva (build, CI e testes ainda o
  exigem) e só sai como pacote coordenado — fora desta beta.
- **Fix do submódulo dxbc** (`tools/android/build/build_lsfg.sh`):
  o LSFG continua sendo construído pelo `android-dev-apk` ("Build
  Turnip and LSFG variants") e o clone ainda usava
  `--recurse-submodules`; como o `PancakeTAS/dxbc` foi apagado (404),
  o submódulo aponta para `GameNative/dxbc` (mesmo commit fixado pelo
  lsfg-vk v1.0.0, `78ab59a8aaeb43cd1b0a5e91ba86722433a10b78`).

**O que NÃO muda:**
- Patch do jogo **720p** e **MSAA off** — iguais.
- `versionName`/`versionCode` do app — iguais, por imposição dos
  testes do repo (`test_gow3_dual_release.py` afirma
  `versionName = "3.0.0 - Bionic"`; `test_android_release_2_1_7.py`
  afirma `2.1.8-bionic`). O APK dev (`android-dev-apk`) exibe `2.1.8`;
  a rota nativa (Preview 5) exibe `3.0.0 Pixel Preview 5`. O APK beta
  se distingue pela branch `beta/lean-gpu-0.2` e pelo commit, não pela
  versão exibida nas informações do app.
- O jogo, o save e os arquivos do usuário não são tocados pelo
  instalador beta (a menos que você desinstale o app — ver "Voltar ao
  default").

## Como ativar

São **duas partes**, com ativações diferentes — não confunda:

### Parte 1 — cache por perfil (já vem na base 3.0.0)

A isolação do cache de pipelines por perfil de driver já vem no
código da base Preview 5. Instalou, está ativa. Nada a ligar e nenhum
patch de cache foi aplicado nesta beta.

### Parte 2 — perfil Beta Lean (ativação manual)

O launcher **não tem seletor de perfil** nesta beta, e o instalador do
app continua semeando o `gow3.ini` a partir do `gow3-default.ini`.
Para jogar com o perfil Lean, troque o arquivo manualmente **antes de
iniciar o jogo**:

1. Copie o conteúdo de `tools/android/config/gow3-lean-beta.ini` para
   o `gow3.ini` do app (ver "Onde fica o gow3.ini" abaixo), via
   `adb push` ou gerenciador de arquivos com acesso ao diretório do app.
2. **Não** abra `SettingsDialog` > "Apply & restart" depois: ele
   regrava `upscaler=off`.
3. No primeiro launch, o `launch_env.py` vai reescrever `upscaler`/
   `preset` para `off`/`0` no `gow3.ini` instalado — **isso é
   esperado**: confira no `gow3.ini` resultante que
   `render_resolution=360p`, `frames_queued=1` e
   `disable_dynamic_shadows=1` permaneceram. O Beta Lean efetivo no
   aparelho é render nativo 640×360 → saída 720p, sem upscale
   temporal, até que a trava do FSR seja removida.
4. Para voltar ao perfil default, restaure o conteúdo de
   `gow3-default.ini` no `gow3.ini` (o `run-gow3.sh` também o restaura
   sozinho se o `gow3.ini` não existir).

## Onde fica o gow3.ini (e por que a pasta não aparecia)

O `gow3.ini` **não fica na pasta do jogo** (o `CUSA01623` com
`eboot.bin`, `sce_sys` etc. é o dump do jogo, não as configurações).
Ele fica dentro da pasta privada do aplicativo, montada pelo launcher
como `getFilesDir()/gow3port/gow3.ini`
(`GameActivity.java`: `FILES=getFilesDir()`, `BASE=FILES+"/gow3port"`;
`run-gow3.sh`: `GOW3_CONFIG="$base/gow3.ini"`). O `applicationId`
muda conforme o APK instalado — e é isso que define a pasta:

| APK instalado | applicationId | caminho do `gow3.ini` |
|---|---|---|
| Preview 5 nativa (release `v3.0.0-pixel-preview.5`) | `com.gow3.android.bionic.ub2` | `/data/user/0/com.gow3.android.bionic.ub2/files/gow3port/gow3.ini` |
| APK dev (`android-dev-apk`, sem flags Bionic) | `com.gow3.android` | `/data/user/0/com.gow3.android/files/gow3port/gow3.ini` |

Se você tem a Preview 5 instalada, a pasta `com.gow3.android` **não
existe** no aparelho — é por isso que ela não apareceu. Dois detalhes
importantes:

- O arquivo só existe **depois da primeira abertura do jogo**: o
  instalador do runtime semeia `gow3.default.ini` e o `gow3.ini` é
  criado a partir dele no primeiro launch. Se o app nunca foi aberto,
  nem a pasta `gow3port` existe ainda.
- `/data/user/0/...` é pasta privada do app: gerenciadores de arquivos
  comuns não abrem esse caminho sem root. O caminho confiável é `adb`
  a partir de um PC; no celular, só com root ou gerenciador com
  acesso via Shizuku.

## Como baixar o APK beta

**A rota de build da beta nativa ainda não está decidida — não baixe
nenhum APK desta branch até a tag/release ser definida com o usuário.**

O motivo: existem duas rotas de build diferentes e elas produzem
APKs diferentes.

- `android-dev-apk` (a rota usada na 0.1) roda
  `tools/android/apk/build_release_apk.sh`, que chama
  `:app:assembleRelease` **sem** as flags Bionic — ou seja, constrói
  o APK **FEX** (`com.gow3.android`, `2.1.8`), mesmo a partir desta
  branch. Além disso ele só dispara em push para a branch `gow3`,
  tags `v*`, PRs e `workflow_dispatch`.
- A rota nativa é o `pixel-native-3.yml`: `assembleRelease
  -Pgow3Bionic=true -Pgow3BionicUboTest=true
  -Pgow3PixelPreview3=true` (`com.gow3.android.bionic.ub2`,
  `3.0.0 Pixel Preview 5`), mas ele só dispara em push para
  `research/edge30-native-3` e `workflow_dispatch`, e o job de
  publicação cria a release `v3.0.0-pixel-preview.5` — que já existe
  e ele se recusa a sobrescrever.

Construir um APK beta **nativo** desta branch exige uma decisão de
workflow (nova tag + ajuste de gatilho/nome de artefato), que será
feita junto com o usuário no passo de tag/release. Até lá, nenhum
artefato desta branch deve ser usado como "a beta".

## Como voltar ao default em 1 passo

**Reinstale o APK estável por cima do beta** (o mesmo arquivo que você
usava antes, ex.: o APK da tag `v3.0.0-pixel-preview.5` ou o último APK
estável arquivado). É só instalar o APK estável novamente — 1 passo,
sem apagar nada.

- Se o Android recusar a reinstalação por conflito de versão,
  desinstale o app e instale o estável. **Atenção:** desinstalar apaga
  os dados do app, incluindo saves locais — faça backup do save antes
  de qualquer teste beta.
- Depois de voltar, confirme na tela inicial / nas informações do app
  que a versão voltou a ser a estável.

## Teste A/B (como medir se o beta ajudou)

Faça **um teste por vez**, no **mesmo trecho/área**, com duração
parecida (**~10–15 min de gameplay**, não só menu).

**Ordem sugerida (mudou na 0.2):**

1. **B0 — Preview 5 pura, perfil default.** Esta é a **nova
   baseline**: mede a base nativa ARM sem nenhuma mudança Lean. Sem
   ela, não há contra o que comparar o B1 — os números FEX antigos
   (26,6 FPS / 37,27 ms / 446 stalls) não valem como baseline da base
   nativa.
2. **B1 — Preview 5 + perfil Lean** (troca manual do `gow3.ini`).
   Mede o efeito combinado: render 360p + sombras off + 1 frame em
   voo, sobre a base nativa.
3. **B2 — opcional, sombras de volta.** Com o perfil Lean, desligue
   só `disable_dynamic_shadows` (Mods > "Desativar sombras dinâmicas"
   OFF) para isolar o custo das sombras. Tire screenshot com e sem
   sombras.

**O que medir (mesmos arquivos de log da baseline):**
`android-game.log`, `android-present-pacing.log`, `arm64-compile.log`,
`patch_status.json` — exporte o zip de logs com os mesmos nomes e
devolva para comparação.

| Métrica | Baseline FEX (histórica) | Medir no B0 (nova baseline) | Medir no B1 |
|---|---|---|---|
| FPS médio / mediana ("Frame stats") | 26,6 / 26,7 | — | — |
| GPU ms/frame médio e % > 33,3 ms | 37,27 ms · 58% > 33,3 ms | — | — |
| Nº de stalls, mediana e p95 | 446 · 50,0 ms · p95 85,0 ms | — | — |
| Compile queue wait máx. | 81.157 ms acumulado | — | — |
| Pending draws máx. | 6.941 | — | — |
| Cache apagado no início? ("Pipeline cache cleared") | sim, 4.085 arquivos | — | — |
| Impressão subjetiva | — | travou? imagem piorou? input piorou? sombras sumiram? | — |

**Critério de sucesso (contra o B0, não contra os números FEX):**
GPU média **< 33,3 ms/frame** (ou queda ≥ 3 ms vs o B0) **e** nº de
stalls e p95 menores **e** zero crashes e nenhum artefato gráfico
grave. Variação de até ±1,5 FPS entre sessões é ruído — só considere
real o ganho acima disso.

**Aborte o teste imediatamente e volte ao default se:** qualquer
crash, freeze, tela preta persistente, artefato gráfico grave, som
estranho, FPS médio abaixo do B0, ou stalls p95 piores que o B0.
Salve o jogo antes de começar e envie o zip de logs do teste abortado
junto com a descrição do que aconteceu.

## Riscos

- **Regressão de performance:** o beta pode ficar pior que o B0
  (FPS menor, mais stalls). É o que o teste A/B existe para detectar.
- **Crashes / instabilidade:** código experimental pode travar ou
  fechar o jogo. Salve antes de jogar.
- **Artefatos gráficos:** mudanças de GPU/cache podem gerar texturas
  erradas, flicker ou geometria quebrada. Qualquer artefato grave =
  aborte.
- **Sem sombras dinâmicas no perfil Lean:** a iluminação estática
  permanece, mas cenas perdem sombra dinâmica — compare screenshots
  em B2.
- **Save:** o beta não mexe no save, mas uma desinstalação para voltar
  ao default apaga os dados do app. Backup antes.
- **Build de desenvolvimento:** o APK beta é assinado com chave local
  da CI, não com a chave de release oficial. Não é o build final.
- **Retenção do artefato:** o APK na CI expira em 14 dias — baixe e
  arquive.
- **Dois pacotes diferentes:** a Preview 5 (`com.gow3.android.
  bionic.ub2`) e o APK dev (`com.gow3.android`) são apps diferentes
  no Android, com dados separados (incluindo saves e `gow3.ini`).
  Confira qual está instalado antes de procurar o `gow3.ini` ou
  restaurar um save.
