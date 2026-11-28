# Graph Report - SixthSense  (2026-11-28)

## Corpus Check
- Corpus is ~13,931 words - fits in a single context window. You may not need a graph.

## Summary
- 315 nodes · 680 edges · 13 communities (10 shown, 3 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 108 edges (avg confidence: 0.91)
- Token cost: 162,715 input · 0 output

## Community Hubs (Navigation)
- SQL Execution and Presentation
- Project Docs and Literature
- Data Import and Evaluation Plan
- Evaluation Runner
- Import Script and Read-only DB
- UI and Model Backends
- Method A Tests
- Linking and Prompts
- Method A Templates
- SQLite Schema
- Setup Script

## God Nodes (most connected - your core abstractions)
1. `Settings` - 21 edges
2. `SqlError` - 19 edges
3. `run_query()` - 18 edges
4. `Answer` - 17 edges
5. `evaluate()` - 15 edges
6. `answer()` - 15 edges
7. `connect_readonly()` - 13 edges
8. `ModelCall` - 12 edges
9. `QueryResult` - 12 edges
10. `ModelResponse` - 11 edges

## Surprising Connections (you probably didn't know these)
- `Scoring rules (correct, first_attempt_correct)` --implements--> `Execution accuracy`  [INFERRED]
  eval/README.md → docs/architecture.md
- `_reference_results()` --uses--> `Settings`  [INFERRED]
  eval/run.py → rowsetta/settings.py
- `_reference_results()` --uses--> `SqlError`  [INFERRED]
  eval/run.py → rowsetta/types.py
- `evaluate()` --uses--> `Settings`  [INFERRED]
  eval/run.py → rowsetta/settings.py
- `evaluate()` --uses--> `SqlError`  [INFERRED]
  eval/run.py → rowsetta/types.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Question to SQL to table to chart pipeline (steps 1-8)** — docs_architecture_streamlit_ui, docs_architecture_pipeline_controller, docs_architecture_glossary_linking, docs_architecture_prompt_builder, docs_architecture_model_client, docs_architecture_sql_validation_execution, docs_architecture_result_presentation [EXTRACTED 1.00]
- **Compared methods A-E (R5)** — docs_architecture_method_a_template, docs_architecture_method_b_direct_llm, docs_architecture_method_c_llm_glossary, docs_architecture_method_d_rowsetta_local, docs_architecture_method_e_rowsetta_api, docs_architecture_evaluation_component [EXTRACTED 1.00]
- **Read-only SQL safety guardrails** — docs_architecture_model_writes_sql_only, docs_architecture_select_only_validation, docs_architecture_read_only_execution, docs_architecture_sqlite_snapshot, docs_architecture_one_repair_attempt [INFERRED 0.85]

## Communities (13 total, 3 thin omitted)

### Community 0 - "SQL Execution and Presentation"
Cohesion: 0.06
Nodes (18): choose_chart(), to_display_rows(), units_to_gbp(), _ParameterBindings, _references_cte(), run_query(), _sqlite_error(), validate() (+10 more)

### Community 1 - "Project Docs and Literature"
Cohesion: 0.07
Nodes (48): AI Usage Log (R10), ChatGPT (AI tool), Claude (AI tool), Answer statuses (ok, empty, clarify, unsupported, error), BIRD (Li et al., NeurIPS 2023), BIRDTurk (Aktaş et al., SIGTURK 2026), Chart selection rule (bar / line / value card via Altair), DIN-SQL (Pourreza and Rafiei, NeurIPS 2023) (+40 more)

### Community 2 - "Data Import and Evaluation Plan"
Cohesion: 0.07
Nodes (42): Codex (AI tool), May 2011 France/Germany totals verification, SQLGlot 25.0.0 / 30.35.0 compatibility testing, Data import component (scripts/import_uci.py, db/schema.sql), Data layer (two-table schema + is_product), Evaluation component (eval/run.py, eval/templates.py, questions.jsonl), Gemini API (Gemini Flash), UCI import rules (+34 more)

### Community 3 - "Evaluation Runner"
Cohesion: 0.12
Nodes (24): evaluate(), EvaluationError, _failure_reason(), load_questions(), main(), Question, _reference_results(), _snapshot_hash() (+16 more)

### Community 4 - "Import Script and Read-only DB"
Cohesion: 0.10
Nodes (13): _authorize_reads(), connect_readonly(), build_snapshot(), cell_text(), load_non_product_codes(), main(), normalize_line(), publish_snapshot() (+5 more)

### Community 5 - "UI and Model Backends"
Cohesion: 0.11
Nodes (9): GeminiBackend, make_backend(), ModelBackend, OllamaBackend, answer(), Settings, ModelResponse, test_repairable_errors() (+1 more)

### Community 6 - "Method A Tests"
Cohesion: 0.17
Nodes (8): answer(), build_sample(), settings(), template_settings(), test_method_a_binds_dates_and_countries_and_obeys_row_cap(), test_method_a_preserves_sql_and_headers_for_an_empty_result(), test_method_a_returns_an_error_for_questions_outside_its_templates(), test_method_a_templates()

### Community 7 - "Linking and Prompts"
Cohesion: 0.16
Nodes (5): link(), load_glossary(), build_messages(), build_repair_messages(), LinkedQuestion

### Community 8 - "Method A Templates"
Cohesion: 0.25
Nodes (6): _compile_question(), _consume_terms(), _month_range(), _normalize(), _period_params(), _pick_template()

### Community 9 - "SQLite Schema"
Cohesion: 0.70
Nodes (4): products, sales, sales_date_country, sales_product

## Knowledge Gaps
- **12 isolated node(s):** `Team SixthSense`, `SWE015 Final Project (Topic 6 Text-to-SQL)`, `Out-of-scope questions (stock, cost, margin, customer)`, `Method B: direct LLM (question + schema)`, `Atomic versioned snapshot replacement` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 94 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Settings` connect `UI and Model Backends` to `Method A Templates`, `Evaluation Runner`, `Method A Tests`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `Settings` (e.g. with `evaluate()` and `main()`) actually correct?**
  _`Settings` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Team SixthSense`, `SWE015 Final Project (Topic 6 Text-to-SQL)`, `Out-of-scope questions (stock, cost, margin, customer)` to the rest of the system?**
  _12 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SQL Execution and Presentation` be split into smaller, more focused modules?**
  _Cohesion score 0.055904961565338925 - nodes in this community are weakly interconnected._
- **Why does `SqlError` connect `SQL Execution and Presentation` to `Method A Templates`, `Evaluation Runner`, `UI and Model Backends`, `Method A Tests`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `SqlError` (e.g. with `evaluate()` and `_reference_results()`) actually correct?**
  _`SqlError` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `Project Docs and Literature` be split into smaller, more focused modules?**
  _Cohesion score 0.06711915535444947 - nodes in this community are weakly interconnected._