# Beta Lean 0.1 — `3.0.1-beta-lean`

## O que é o beta

A **Beta Lean 0.1** (`3.0.1-beta-lean`) é um build experimental do
God of War III — Daedalus Fork (Android/Bionic) focado em **reduzir o custo de
GPU por frame**. É um beta: o objetivo é medir se as mudanças Lean melhoram o
jogo no aparelho real, não entregar uma versão final.

**Baseline medida no aparelho** (antes do beta):
FPS médio **26,6** · GPU **37,27 ms/frame** (58% das amostras acima do
orçamento de 33,3 ms de um frame a 30 FPS) · **446 stalls** (mediana 50,0 ms;
p95 85,0 ms).

**O que muda nesta beta:**

- **Perfil Beta Lean** (`tools/android/config/gow3-lean-beta.ini`, opt-in):
  render interno 640×360 com saída 720p (FSR 3 Performance como valor-alvo,
  `preset=3`, divisor 2.0), `frames_queued=1`, sombras dinâmicas desligadas.
  O perfil default (`gow3-default.ini`) está inalterado.
- **Cache de pipelines preservado**: quando o perfil do driver muda, o
  cache incompatível é renomeado para
  `<serial>.incompatible-<hash-do-perfil>` em vez de apagado (na baseline,
  a troca de driver apagou 4.085 arquivos e forçou recompilação sob demanda).
- **Nenhuma remoção de código morto**: a varredura não encontrou código
  morto comprovado e removível por deleção pura (0 arquivos, 0 linhas).
  O resíduo LSFG (709 linhas) é produto morto mas cadeia viva (build, CI e
  testes ainda o exigem) e só sai como pacote coordenado — fora desta beta.

**O que NÃO muda:**
- Patch do jogo **720p** e **MSAA off** — iguais.
- Política de **30 FPS** (engine 60, `videoout_limit` 30) — igual.
- `versionName`/`versionCode` do app (`2.1.6-daedalus.4` / `2010604`) —
  iguais. O APK beta se distingue pela tag `v3.0.1-beta-lean` e pelo
  commit, não pela versão exibida nas informações do app.
- O jogo, o save e os arquivos do usuário não são tocados pelo instalador
  beta (a menos que você desinstale o app — ver "Voltar ao default").

## Como ativar

São **duas partes**, com ativações diferentes — não confunda:

### Parte 1 — correção de cache (ativa ao instalar)

A preservação do cache de pipelines já vem no código do APK beta.
Instalou, está ativa. Nada a ligar.

### Parte 2 — perfil Beta Lean (ativação manual)

O launcher **não tem seletor de perfil** nesta beta, e o instalador do
app continua semeando o `gow3.ini` a partir do `gow3-default.ini`.
Para jogar com o perfil Lean, troque o arquivo manualmente **antes de
iniciar o jogo**:

1. Copie o conteúdo de `tools/android/config/gow3-lean-beta.ini` para o
   `gow3.ini` do app (`/data/user/0/com.gow3.android/files/gow3port/gow3.ini`),
   via `adb push` ou gerenciador de arquivos com acesso ao diretório do app.
2. **Não** abra `SettingsDialog` > "Apply & restart" depois: ele regrava
   `upscaler=off` + `preset=0`.
3. No primeiro launch, o `launch_env.py` vai reescrever `upscaler`/`preset`
   para `off`/`0` no `gow3.ini` instalado — **isso é esperado**: confira
   no `gow3.ini` resultante que `render_resolution=360p`,
   `frames_queued=1` e `disable_dynamic_shadows=1` permaneceram. O Beta
   Lean efetivo no aparelho é render nativo 640×360 → saída 720p, sem
   upscale temporal, até que a trava do FSR seja removida.
4. Para voltar ao perfil default, restaure o conteúdo de
   `gow3.default.ini` no `gow3.ini` (o `run-gow3.sh` também o restaura
   sozinho se o `gow3.ini` não existir).

## Como baixar o APK beta

Repo → **Actions** → run **`android-dev-apk`** da tag `v3.0.1-beta-lean`
→ **Artifacts** → `gow3-android-arm64-<sha>` → baixe o `.apk` e o
`.apk.sha256`, e confira o checksum (`sha256sum -c *.apk.sha256`).
O artefato expira em 14 dias — arquive o APK + `.sha256` após o download.

Comandos exatos (não executados aqui): ver o plano de CI entregue com
esta beta. Resumo: `git push origin beta/lean-gpu-0.1` (sozinho, não
dispara build) e depois `git tag -a v3.0.1-beta-lean -m "Beta Lean 0.1 -
3.0.1-beta-lean"` + `git push origin v3.0.1-beta-lean` (dispara
`android-dev-apk` e `android`; o APK beta é o da run `android-dev-apk`).
Atenção: a run `android` pode criar uma GitHub Release pública se os
secrets de keystore existirem no fork; sem eles, esse job falha sem
afetar o APK dev.

## Como voltar ao default em 1 passo

**Reinstale o APK estável por cima do beta** (o mesmo arquivo que você
usava antes, ex.: o APK da tag `v3.0.0-pixel-preview.4` ou o último APK
estável arquivado). É só instalar o APK estável novamente — 1 passo, sem
apagar nada.

- Se o Android recusar a reinstalação por conflito de versão, desinstale
  o app e instale o estável. **Atenção:** desinstalar apaga os dados do
  app, incluindo saves locais — faça backup do save antes de qualquer
  teste beta.
- Depois de voltar, confirme na tela inicial / nas informações do app que
  a versão voltou a ser a estável.

## Teste A/B (como medir se o beta ajudou)

Faça **um teste por vez**, no **mesmo trecho/área** da baseline (de
preferência o trecho que gerou os stalls de 163–267 ms), com duração
parecida (**~10–15 min de gameplay**, não só menu).

**Ordem sugerida:**

1. **B0 — só o APK beta, perfil default.** Mede o efeito isolado da
   correção de cache (sem o perfil Lean). Se o cache parar de ser
   apagado a cada troca de driver, o número de compilações sob demanda
   deve cair.
2. **B1 — APK beta + perfil Lean** (troca manual do `gow3.ini`).
   Mede o efeito combinado: render 360p + sombras off + 1 frame em voo.
3. **B2 — opcional, sombras de volta.** Com o perfil Lean, desligue só
   `disable_dynamic_shadows` (Mods > "Desativar sombras dinâmicas" OFF)
   para isolar o custo das sombras. Tire screenshot com e sem sombras.

**O que medir (mesmos arquivos de log da baseline):**
`android-game.log`, `android-present-pacing.log`, `arm64-compile.log`,
`patch_status.json` — exporte o zip de logs com os mesmos nomes e
devolva para comparação.

| Métrica | Baseline | Medir no beta |
|---|---|---|
| FPS médio / mediana ("Frame stats") | 26,6 / 26,7 | — |
| GPU ms/frame médio e % > 33,3 ms | 37,27 ms · 58% > 33,3 ms | — |
| Nº de stalls, mediana e p95 | 446 · 50,0 ms · p95 85,0 ms | — |
| Compile queue wait máx. | 81.157 ms acumulado | — |
| Pending draws máx. | 6.941 | — |
| Cache apagado no início? ("Pipeline cache cleared") | sim, 4.085 arquivos | — |
| Impressão subjetiva | — | travou? imagem piorou? input piorou? sombras sumiram? |

**Critério de sucesso:** GPU média **< 33,3 ms/frame** (ou queda ≥ 3 ms
vs 37,27 ms) **e** nº de stalls e p95 menores **e** zero crashes e nenhum
artefato gráfico grave. Variação de até ±1,5 FPS entre sessões é ruído —
só considere real o ganho acima disso.

**Aborte o teste imediatamente e volte ao default se:** qualquer crash,
freeze, tela preta persistente, artefato gráfico grave, som estranho, FPS
médio abaixo da baseline, ou stalls p95 piores que a baseline. Salve o
jogo antes de começar e envie o zip de logs do teste abortado junto com
a descrição do que aconteceu.

## Riscos

- **Regressão de performance:** o beta pode ficar pior que a baseline
  (FPS menor, mais stalls). É o que o teste A/B existe para detectar.
- **Crashes / instabilidade:** código experimental pode travar ou fechar o
  jogo. Salve antes de jogar.
- **Artefatos gráficos:** mudanças de GPU/cache podem gerar texturas
  erradas, flicker ou geometria quebrada. Qualquer artefato grave = aborte.
- **Sem sombras dinâmicas no perfil Lean:** a iluminação estática
  permanece, mas cenas perdem sombra dinâmica — compare screenshots em B2.
- **Save:** o beta não mexe no save, mas uma desinstalação para voltar ao
  default apaga os dados do app. Backup antes.
- **Build de desenvolvimento:** o APK beta é assinado com chave local da CI,
  não com a chave de release oficial. Não é o build final.
- **Retenção do artefato:** o APK na CI expira em 14 dias — baixe e arquive.
