# HR Decision Audit Lab

[Português do Brasil](README.pt-BR.md) · [Gabriel Santa Rosa](https://github.com/gsasr) · v1.0.1 · Synthetic data

Before signing off on an HR decision, I ask two questions. **Who was counted? What was on record that day?** A 60% advancement rate can hide who was left out. An updated org chart can change who appears responsible for an earlier decision. These two tests show when to ask for more evidence.

## 01 · Who advanced at least once?

Each person submitted two applications. Each group had six positive outcomes out of ten applications. In group A, three people advanced twice. In group B, one advanced twice and four advanced once.

![Both groups advance on 6 of 10 applications. At least one application advances for 3 of 5 people in A and 5 of 5 in B.](docs/figures/reach-en.svg)

Fairlearn 0.13.0 calculates the group rates with [MetricFrame](https://fairlearn.org/v0.13/api_reference/generated/fairlearn.metrics.MetricFrame.html). The same 20 records answer two questions.

| Question | A | B | Largest group gap |
| --- | ---: | ---: | ---: |
| What share of applications advanced? | 60% | 60% | 0 pp |
| What share of people advanced at least once? | 60% | 100% | 40 pp |

**Before comparing groups**, check how many applications each person submitted. Here everyone had two attempts. In another funnel, more attempts can increase the chance of advancing at least once. The code uses the maximum binary outcome per person and stops if one person appears in two groups. These fictional records cannot establish discrimination or causality.

[Applications](experiments/recruitment/applications.csv) · [Python](experiments/recruitment/run.py) · [Recorded output](experiments/recruitment/expected.txt) · [Discussion on reporting results #1897](https://github.com/fairlearn/fairlearn/issues/1897#issuecomment-8118740633)

[Issue #1910](https://github.com/fairlearn/fairlearn/issues/1910) asks how to resample observations belonging to the same person when estimating uncertainty. This example changes the outcome being measured. It does not bootstrap observations or estimate intervals.

## 02 · Who was responsible on January 11?

Team 38100 started with A. A transfer to B took effect on January 10, 2026, but was recorded on January 12. A query over the ten synthetic events in HydraDB 0.6.0 gives two defensible answers to the same effective date.

![The transfer takes effect on January 10. Records still show A on January 11. B is entered retroactively on January 12.](docs/figures/timeline-en.svg)

| Effective day | Records available through | Owner | What the answer means |
| --- | --- | :---: | --- |
| Jan 11 | Jan 11 | A | Latest assignment the records could support that day |
| Jan 11 | Jan 12 | B | Corrected view after the late entry |

**For an audit**, preserve both dates. To establish what a specific person or agent actually saw and did, retain the input and decision logs as well.

**When to withhold a conclusion.** The query leaves incorrect records in play. Both cases ask about January 11 using records through January 12.

| Correction entered on January 12 | Query | Business rule |
| --- | :---: | :---: |
| Team 38300 · B’s start moves from January 10 to January 15 | B | A |
| Team 38400 · C took over on January 8, superseding B’s incorrect January 10 entry | B | C |

The tests reproduce both mismatches. Before assigning responsibility, identify which event the correction replaces. This limitation belongs to the example query.

[Events](experiments/ownership/changes.csv) · [Cypher](experiments/ownership/lookup.cypher) · [Python](experiments/ownership/run.py) · [Recorded output](experiments/ownership/expected.txt) · [Discussion #381](https://github.com/hydra-db/hydradb/discussions/381#discussioncomment-20796861)

## Reproduce the results

### Fairlearn · Python 3.12

Use a virtual environment in the project root. The Fairlearn example runs independently of the HydraDB server. The commands below use Bash on Linux. See the [Windows instructions](docs/reproduction.md#windows) for PowerShell.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m experiments.recruitment.run
```

### HydraDB · Linux x86-64

Use the same Python environment. The server was tested on Debian 13. Check the [runtime requirements](docs/reproduction.md) and the [helper](tools/prepare_hydradb.py). It downloads two public image layers, checks their SHA-256 digests and stores the files in `.hydra/`. The experiment then starts and stops a temporary local node.

```bash
python tools/prepare_hydradb.py
python -m experiments.ownership.run
python -m unittest discover -s tests -v
```

Expect 12 passing tests with the full runtime. If either native file is missing, the suite skips both integration tests. A run with skips leaves HydraDB unverified.

## Scope and authorship

An independent project by [Gabriel Santa Rosa](https://github.com/gsasr), an HR executive. Gabriel defined the business questions and evaluation criteria. He ran the Fairlearn example on Windows and reproduced the [recorded results](experiments/recruitment/expected.txt). ChatGPT assisted with implementation, tests, documentation and the Linux checks, including the HydraDB integration tests. Gemini reviewed two earlier drafts. All data is synthetic. Community links provide context and imply no endorsement.

## Licenses

[MIT](LICENSE-MIT.txt) covers the software, tests, queries, configuration and code examples. [CC BY 4.0](LICENSE-CC-BY-4.0.txt) covers the original documentation, synthetic datasets, figures and presentation of results where rights apply. See the [file-by-file scope](LICENSE).

For an adapted figure, a suggested credit is “Adapted from *HR Decision Audit Lab* by [Gabriel Santa Rosa](https://github.com/gsasr), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Labels translated.” Link to the original figure and describe the changes you actually made.
