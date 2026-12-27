# HR Decision Audit Lab

[English](README.md) · [Gabriel Santa Rosa](https://github.com/gsasr) · v1.0.1 · Dados sintéticos

Antes de aprovar uma decisão de RH, faço duas perguntas. **Quem foi contado? O que já estava registrado naquele dia?** Uma taxa de avanço de 60% pode esconder quem ficou de fora. Uma correção no organograma pode mudar a resposta sobre quem tinha alçada. Estes dois testes mostram quando pedir mais evidências.

## 01 · Quem avançou pelo menos uma vez?

Cada pessoa fez duas candidaturas. Em cada grupo, seis das dez candidaturas avançaram. No grupo A, três pessoas avançaram duas vezes. No B, uma avançou duas vezes e quatro avançaram uma vez.

![Seis das dez candidaturas avançaram em cada grupo. Três de cinco pessoas avançaram no grupo A e cinco de cinco no B.](docs/figures/reach-pt-BR.svg)

O [MetricFrame](https://fairlearn.org/v0.13/api_reference/generated/fairlearn.metrics.MetricFrame.html) do Fairlearn 0.13.0 calcula as taxas por grupo. As mesmas 20 linhas respondem a duas perguntas.

| Pergunta | A | B | Diferença entre grupos |
| --- | ---: | ---: | ---: |
| Qual parcela das candidaturas avançou? | 60% | 60% | 0 p.p. |
| Qual parcela das pessoas avançou ao menos uma vez? | 60% | 100% | 40 p.p. |

**Antes de comparar grupos**, confira quantas vezes cada pessoa se candidatou. Aqui todos tiveram duas tentativas. Em outro funil, quem se candidata mais vezes pode ter mais chances de avançar ao menos uma vez. O código mede isso pelo maior valor entre os resultados binários de cada pessoa e interrompe o cálculo se uma pessoa aparecer em dois grupos. Os dados fictícios não demonstram discriminação nem identificam causas.

[Candidaturas](experiments/recruitment/applications.csv) · [Python](experiments/recruitment/run.py) · [Saída registrada](experiments/recruitment/expected.txt) · [Discussão sobre a apresentação de métricas #1897](https://github.com/fairlearn/fairlearn/issues/1897#issuecomment-8118740633)

A [issue #1910](https://github.com/fairlearn/fairlearn/issues/1910) discute como reamostrar observações da mesma pessoa para estimar a incerteza. Aqui, mudamos a medida de interesse. Não executamos bootstrap nem estimamos intervalos de confiança.

## 02 · Quem respondia pela equipe no dia 11 de janeiro?

A equipe 38100 começou sob responsabilidade de A. A transferência para B passou a valer em 10 de janeiro de 2026, mas só foi registrada no dia 12. Uma consulta sobre os dez eventos sintéticos na HydraDB 0.6.0 mostra por que a data de corte importa.

![A transferência vale desde 10 de janeiro. No dia 11 o registro ainda mostra A. No dia 12 entra B com efeito retroativo.](docs/figures/timeline-pt-BR.svg)

| Dia de referência | Registros disponíveis até | Responsável | Interpretação |
| --- | --- | :---: | --- |
| 11/jan | 11/jan | A | O que os registros daquele dia permitiam afirmar |
| 11/jan | 12/jan | B | Histórico corrigido após o registro tardio |

**Para uma auditoria**, preserve as duas datas. Para demonstrar o que uma pessoa ou agente de IA de fato consultou e decidiu, guarde também os registros das entradas e da decisão.

**Quando suspender a conclusão.** A consulta não invalida um registro errado. Nos dois casos abaixo, consultamos o dia 11 com as informações disponíveis até o dia 12.

| Retificação registrada no dia 12 | Consulta | Regra de negócio |
| --- | :---: | :---: |
| Equipe 38300 · início de B adiado do dia 10 para o dia 15 | B | A |
| Equipe 38400 · C assumiu no dia 8 e substitui o registro incorreto de B no dia 10 | B | C |

Os testes reproduzem as duas divergências. Antes de atribuir responsabilidade, identifique qual evento a correção substitui. Essa limitação pertence à consulta do exemplo.

[Eventos](experiments/ownership/changes.csv) · [Cypher](experiments/ownership/lookup.cypher) · [Python](experiments/ownership/run.py) · [Saída registrada](experiments/ownership/expected.txt) · [Discussão #381](https://github.com/hydra-db/hydradb/discussions/381#discussioncomment-20796861)

## Como reproduzir

### Fairlearn · Python 3.12

Na raiz do projeto, use um ambiente virtual. O Fairlearn dispensa o servidor da HydraDB. Os comandos abaixo usam Bash no Linux. Para o Windows, veja as [instruções para PowerShell](docs/reproduction.md#windows).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m experiments.recruitment.run
```

### HydraDB · Linux x86-64

Use o mesmo ambiente Python. Testamos o servidor no Debian 13. Confira as [dependências nativas](docs/reproduction.md) e o [preparador](tools/prepare_hydradb.py). O preparador baixa duas camadas públicas, verifica os hashes SHA-256 e guarda os arquivos em `.hydra/`. A seguir, o experimento inicia e encerra um nó local temporário.

```bash
python tools/prepare_hydradb.py
python -m experiments.ownership.run
python -m unittest discover -s tests -v
```

Com a HydraDB preparada, os 12 testes devem passar. Se faltar algum arquivo nativo, a suíte pula os dois testes de integração. Um resultado com testes pulados não valida a HydraDB.

## Escopo e autoria

Projeto pessoal de [Gabriel Santa Rosa](https://github.com/gsasr), executivo de RH. Gabriel definiu as perguntas de negócio e os critérios de avaliação. Ele executou o exemplo do Fairlearn no Windows e reproduziu os [resultados registrados](experiments/recruitment/expected.txt). O ChatGPT auxiliou na programação, nos testes, na documentação e nas verificações em Linux, incluindo os testes de integração da HydraDB. O Gemini revisou duas versões anteriores. Os dados são sintéticos. Os links contextualizam os casos e não indicam endosso das comunidades.

## Licenças

A [MIT](LICENSE-MIT.txt) cobre software, testes, consultas, configuração e exemplos de código. A [CC BY 4.0](LICENSE-CC-BY-4.0.txt) cobre a documentação autoral, os dados sintéticos, as figuras e a apresentação dos resultados na medida em que houver direitos aplicáveis. Consulte a [divisão por tipo de arquivo](LICENSE).

Para uma figura adaptada, uma sugestão de crédito é “Adaptado de *HR Decision Audit Lab*, de [Gabriel Santa Rosa](https://github.com/gsasr), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br). Legendas traduzidas.” Inclua o link da figura original e descreva as mudanças que você efetivamente fez.
