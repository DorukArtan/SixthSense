# SixthSense · Rowsetta

**Rowsetta** answers sales questions written in Turkish. It maps the question to the database fields, has an LLM draft a SQL query, validates and runs it on a read-only SQLite snapshot, and shows the question, the executed SQL, the result table and a chart.

SWE015 Introduction to Large Language Models · Final project · Topic 6 (Text-to-SQL) · Team SixthSense

> Status (30 November 2026): working end to end; on the frozen 72-question test set the local pipeline answers 54/60 and the Gemini variant 59/60. See [`docs/progress.md`](docs/progress.md) for results and remaining work, and [`docs/architecture.md`](docs/architecture.md) for the design and owners.

[Architecture diagram (SVG)](docs/rowsetta-mimari.svg)

## Setup and run

On macOS or Linux, install Python 3.11+ with `venv`, `curl`, and `unzip`. Start [Ollama](https://ollama.com) before running the following command from the repository root.

```bash
python3 -m venv .venv && . .venv/bin/activate && ./scripts/setup.sh && streamlit run app.py
```

For the optional Gemini evaluation (method E), copy `.env.example` to `.env` and set `GEMINI_API_KEY`.

`setup.sh` installs the Python packages, downloads the [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) workbook, builds `data/rowsetta.sqlite` and pulls the local model. Data files and model weights are not stored in this repository.

## Tests

```bash
.venv/bin/python -m pytest -q
```

## Repository layout

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit interface |
| `rowsetta/types.py` | Shared contracts between modules |
| `rowsetta/linking.py` · `prompts.py` · `model.py` · `sql.py` · `pipeline.py` · `present.py` | Pipeline steps 2–7 |
| `config/glossary_tr.json` | Turkish metric, country and month vocabulary |
| `db/schema.sql` | SQLite schema (money in integer units, 1 GBP = 10,000) |
| `scripts/import_uci.py` | Builds the snapshot from the UCI workbook |
| `eval/` | Test set, method A templates, evaluation runner |
| `tests/` | Data-design checks on a synthetic fixture |
| `docs/` | Architecture, roadmap, AI usage log |

## Data

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33 (CC BY 4.0).

## AI usage

AI tools were used in this project and every use is logged in [`docs/ai-usage.md`](docs/ai-usage.md).
