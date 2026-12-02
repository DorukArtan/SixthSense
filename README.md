# SixthSense · Rowsetta

**Rowsetta** answers sales questions written in Turkish. It maps the question to the database fields, has an LLM draft a SQL query, validates and runs it on a read-only SQLite snapshot, and shows the question, the executed SQL, the result table and a chart.

SWE015 Introduction to Large Language Models · Final project · Topic 6 (Text-to-SQL) · Team SixthSense

> Status (30 November 2026): working end to end; on the frozen 72-question test set the local pipeline answers 54/60 and the Gemini variant 59/60. See [`docs/progress.md`](docs/progress.md) for results and remaining work, and [`docs/architecture.md`](docs/architecture.md) for the design and owners.

[Architecture diagram (SVG)](docs/rowsetta-mimari.svg) · [Final team roles and task assignments (Word)](docs/SixthSense_Rowsetta_Gorev_Dagilimi_Final.docx)

## Setup and run

The local demo uses one model, **Qwen2.5-Coder 7B Instruct**, through Ollama. The first setup downloads the model (about 4.7 GB), the Python packages and the UCI workbook. After setup, the local demo runs offline without an API key. [Model on Ollama](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M)

1. Clone the project branch and enter the repository.

   ```bash
   git clone --branch claude/great-keller-9lz3qy https://github.com/DorukArtan/SixthSense.git
   cd SixthSense
   ```

2. Install Python 3.11+ (including `venv`), `curl`, `unzip` and Ollama. On macOS, open the Ollama app. On Linux, if the Ollama service is not already running, run `ollama serve` in a separate terminal and leave it open. Run `ollama list` in the project terminal to check the connection. An empty model list is fine on first use. [macOS installation](https://docs.ollama.com/macos) · [Linux installation](https://docs.ollama.com/linux)

3. Run the setup command. It builds the SQLite database, pulls `qwen2.5-coder:7b-instruct-q4_K_M` and starts Streamlit.

   ```bash
   python3 -m venv .venv && . .venv/bin/activate && ./scripts/setup.sh && streamlit run app.py
   ```

4. Open the local URL printed by Streamlit (usually `http://localhost:8501`). Enter **Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır** and click **Sor** to see the SQL, table and chart. On later runs, start Ollama and run `.venv/bin/streamlit run app.py` from the repository.

If the app reports that the model is missing, run `ollama pull qwen2.5-coder:7b-instruct-q4_K_M`. Check that the exact tag appears in `ollama list`, then submit the question again.

### Optional Gemini evaluation

Google hosts `gemini-3.5-flash-lite`. To run method E after setup, create a local `.env` from [the example](.env.example) if you do not already have one. Set `GEMINI_API_KEY` to your own key, then run `.venv/bin/python eval/run.py --method E`. To use Gemini in the Streamlit app as well, set `ROWSETTA_BACKEND=gemini` in the same file and restart Streamlit. [Get a Gemini API key](https://aistudio.google.com/apikey)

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
