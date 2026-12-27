# Reproduction notes

[English overview](../README.md) · [Resumo em português](../README.pt-BR.md)

## Environment

The full run used Debian 13 on Linux x86-64, glibc 2.41, CPython 3.12.16, Fairlearn 0.13.0 and SciPy 1.15.3. The [pinned Python packages](../requirements.txt) include the Neo4j Python driver 5.28.2 for Bolt. HydraDB runs the Cypher queries. A Neo4j server is unnecessary. The two HydraDB integration tests ran on Linux x86-64 only.

Use the commands in the overview in a fresh environment. Python installation and the first runtime download require network access. Inspect the [runtime helper](../tools/prepare_hydradb.py) before using it. The experiments use local files and the loopback interface. Do not supply production data or credentials.

### Windows

On December 27, 2026, Gabriel reproduced the [Fairlearn output](../experiments/recruitment/expected.txt) on Windows with Python 3.12.13 and Fairlearn 0.13.0. The output matched both lines exactly. The gap was 0 percentage points per application and 40 percentage points per person. The dependency check passed. Ten tests passed and the two HydraDB integration tests were skipped. The server did not run on Windows.

To repeat the check manually with Python 3.12 installed, open PowerShell in the project root and use a fresh virtual environment. These commands are the manual equivalent of the validation script used for that run.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m experiments.recruitment.run
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Native dependency for HydraDB on Linux

The two files come from [HydraDB v0.6.0](https://github.com/hydra-db/hydradb/releases/tag/v0.6.0), image `ghcr.io/hydra-db/hydradb:0.6.0`, Linux amd64 manifest `sha256:c83ed38c3d3ea1c21f29cbcc4d9849dcb91d970d9903db5d80f917e8dd2fc069`. The download is about 122 MiB. Allow at least 500 MiB for its temporary files and runtime, in addition to the Python environment.

| Local file | SHA-256 |
| --- | --- |
| `graph-node` | `547bb2104a917be94db218c5e5bebd4b6e00f965b19202e1d058a69794936156` |
| `libgraphblas.so.7` | `ec845172668f76e267d51401d313cba8bb99f06cf82e48ede37fa490f7ec820e` |

The highest GLIBC symbol versions observed with `readelf --version-info` on the pinned files were `GLIBC_2.38` for graph-node and `GLIBC_2.35` for libgraphblas. The tested host had glibc 2.41. An older host may lack required symbols. Library versions alone cannot establish compatibility. Both files also need the system OpenMP library (`libgomp.so.1`). Check the dependencies of the verified files on a trusted host.

```bash
LD_LIBRARY_PATH="$PWD/.hydra" ldd .hydra/graph-node
ldd .hydra/libgraphblas.so.7
```

Startup errors now include the last lines of temporary process output. Review diagnostics for local information before sharing them. The launcher removes the log with the temporary files.

The helper uses public read access to GHCR. It checks each layer before reading a single named file, then verifies the file itself. Re-running it verifies an existing `.hydra/` directory. If a digest differs, stop and check the source. No binary is distributed here.

The [launcher](../experiments/ownership/server.py) verifies the two files again, checks that ports 7687, 8443 and 9090 are free on 127.0.0.1, and runs `graph-node` with its experimental Cypher engine, local storage and usage reports disabled. It uses a random token and plaintext loopback on a trusted machine. Both HTTP `/readyz` and the Bolt port must respond before the driver opens the session. The script refuses a nonempty graph, terminates its own child and cleans up the temporary directory on normal exit or a handled error. If a port is occupied, use another isolated environment. Do not point the experiment at an existing database.

## What to inspect

### Recruitment

In [applications.csv](../experiments/recruitment/applications.csv), each row identifies an application, group, person and binary outcome. A value of 1 means the application advanced. Each person belongs to exactly one group. In person order, the counts of advances are `[2, 2, 2, 0, 0]` and `[2, 1, 1, 1, 1]`.

[selection_rate](https://fairlearn.org/v0.13/api_reference/generated/fairlearn.metrics.selection_rate.html) ignores `y_true`. The zero placeholders supply the required argument and carry no labels about qualification. `by_group` gives each rate and `difference()` gives the largest minus the smallest group rate. A gap of 0.40 is 40 percentage points. The script checks numeric values to an absolute tolerance of 1e-12 with relative tolerance set to zero, before formatting.

The example keeps the application count fixed at two per person. If each of k attempts were independent with the same probability p of advancing, the chance of at least one advancement would be `1 - (1 - p)^k`. Actual applications may be dependent. Review attempt counts and the observation window before comparing reach across groups.

### Ownership

In [changes.csv](../experiments/ownership/changes.csv), each row creates an `Ownership` event linked to a `Team` via `FOR_TEAM`. The script reads back each pair of endpoints and its edge note. The [query](../experiments/ownership/lookup.cypher) filters by both inclusive cutoffs and orders eligible events by descending effective date, recording date and event ID.

| Team | Check | Interpretation |
| --- | --- | --- |
| 38100 | Jan 9 vs Jan 10 at the Jan 12 cutoff | A before the start, B on the first effective day |
| 38100 | Jan 11 with two recording cutoffs | A through Jan 11 and B through Jan 12 |
| 38200 | Both dates tied | Y with descending IDs, X if the final sort is reversed |
| 38300 | Start moved from Jan 10 to Jan 15 | **Known failure.** The old event still wins for Jan 11 because the newer row is ineligible and contains no explicit retraction. |
| 38400 | C effective Jan 8, recorded Jan 12 to replace the Jan 10 entry | **Known failure.** Both rows qualify on Jan 11 with a Jan 12 cutoff. Ordering by effective date still selects B. |

A correction may leave the previous event eligible by falling outside the query date (38300) or ranking below it (38400). The business rule assumes replacement in both examples. The CSV does not explicitly encode that relationship, so the query cannot reliably infer it. Represent a cancellation or link a replacement to the original event, with its own recording time, before relying on this for an audit. A tie on the effective date is different. Later recording dates win that tie.

Dates are end-of-day cuts encoded as YYYYMMDD in January 2026. These records cannot recover intraday order from timestamps. IDs deliberately increase with entry order within each team. Arbitrary identifiers would make the tie-break meaningless. A lookup before the first assignment for team 38200 returns no eligible record. The script treats that as unknown. Conflicts between separate data sources are outside this fixture.

An owner is a string in this example. The graph connects each event to its team. This single-hop query could also be expressed in SQL and does not demonstrate a performance advantage. The two time dimensions are modeled in the example's data and query. This experiment makes no claim about native temporal features, fault tolerance, agent recall, or comparative database performance.

## Compare output

Run from the project root inside the activated environment, after preparing HydraDB. In Bash, no printed diff means each result matches the recorded text.

```bash
set -o pipefail
python -m experiments.recruitment.run | diff -u experiments/recruitment/expected.txt -
python -m experiments.ownership.run | diff -u experiments/ownership/expected.txt -
```

The [test suite](../tests/test_cases.py) also checks both transcripts, validates the source data and exercises the occupied-port guard. The tests check for the specific occupied-port error and skip integration if either file is missing. With all 12 checks passing, teams 38300 and 38400 still have incorrect business answers. The two controls preserve those known limitations.
