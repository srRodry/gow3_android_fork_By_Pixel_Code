# Comparar testes do GOW III no Edge 30 Ultra

Extraia cada ZIP em uma pasta própria. Passe as pastas contendo `android-game.log`
ao comparador (Python 3, sem dependências):

```sh
python3 tools/perf/gow3_edge_report.py teste-antes/logs teste-depois/logs
```

O relatório usa o FPS real do jogo em janelas de cinco segundos. Com pelo menos
24 janelas, compara também o primeiro e o último minuto. Taxa de 29,5 FPS ou
mais é contada como perto de 30; não é uma garantia de cadência. Veja a proporção
de quadros acima de 34 ms e o pior quadro, separadamente da maior alocação Vulkan:
podem acontecer em momentos diferentes. O limite de frequência registrado não é
uma leitura de temperatura. A detecção de sessão no log de apresentação depende
do contador decrescente; FIFO sozinho não comprova geração de quadros.

Para um A/B, use o mesmo salvamento e rota por pelo menos quatro minutos,
720p, sombras ligadas, MSAA 1×, o mesmo driver, 60 Hz fixos e Bloodframe desligado.
Deixe o aparelho voltar a uma condição térmica semelhante antes de repetir.
Ative o diagnóstico nas duas execuções e mude só a opção ou versão sendo testada.
Se a meta for só jogar, desligue o diagnóstico após exportar o log.
