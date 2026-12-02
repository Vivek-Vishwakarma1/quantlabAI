# QuantLab AI — Agent Instructions

## Project Objective

Build a professional multi-market quantitative investment research platform for personal investing, financial education, strategy research, backtesting and paper trading.

Supported markets:

- United States
- Germany
- India

The platform should eventually support:

- Long-term investing
- Swing trading
- Intraday trading - (we will add this part later; skip this and related development for now)
- Portfolio management
- Quantitative risk management
- Fundamental analysis
- AI-assisted investment research

## Technology Stack

- Python
- Pandas and NumPy
- Streamlit
- Matplotlib and Plotly where appropriate
- Parquet and PyArrow
- DuckDB
- yfinance
- YAML configuration
- Pytest
- Git and GitHub

Introduce additional dependencies only when justified.

## Required Context

Treat the actual repository as the source of truth.

Use progressive context loading:

- Always follow AGENTS.md.
- For planning: read PROJECT_CONTEXT.md, ROADMAP.md and relevant source files.
- For continuing development: read the relevant sections of DEVELOPMENT_LOG.md, source code and tests.
- For debugging: inspect the error, affected modules and relevant tests.
- For architecture changes: inspect relevant architecture documentation and dependencies.

Do not read every project file for every task. Load additional context only when necessary.

## Development Workflow

1. Inspect relevant existing code.
2. Identify requirements, limitations and dependencies.
3. Propose a concise implementation plan with affected files and acceptance criteria.
4. Explain important technical and financial decisions.
5. Wait for user approval before editing code.
6. Implement only the approved scope.
7. Write or update automated tests.
8. Execute relevant tests.
9. Update relevant documentation and development progress.
10. Summarize changes, test results and unresolved issues.

Do not automatically start the next development phase.

## Coding Standards

- Use modular and reusable Python functions.
- Include type hints and meaningful docstrings.
- Separate frontend, business logic and data access.
- Use pathlib for path management.
- Avoid hardcoded absolute paths and business parameters.
- Follow existing repository conventions.
- Avoid unnecessary dependencies and abstractions.
- Preserve backward compatibility unless migration is explicitly approved.

## Architectural Guidelines

### Multi-Market Architecture

- Support US, German and Indian equity markets through a unified architecture.
- Introduce new markets primarily through configuration.
- Maintain unified company and stock masters.
- Use stable `company_id` and `stock_id` identifiers.
- Never assume ticker symbols are globally unique.
- Store financial statements at company level and market prices at listing level.
- Preserve original trading and reporting currencies.
- Use EUR as the default portfolio reporting currency.
- Support market-specific calendars, time zones, benchmarks, transaction costs and capitalization thresholds.
- Use Parquet for persistent storage and DuckDB for analytical queries where appropriate.
- Prefer partitioned datasets over separate country-specific tables.

### Stock Universe Management

- Never hardcode research universe sizes.
- Allow independent stock counts by market and capitalization category, including zero.
- Support configurable screening and ranking criteria.
- Separate stock discovery, screening, selection and detailed data ingestion.
- Maintain historical universe membership snapshots for reproducibility.
- Collect detailed market and financial data only for selected stocks.
- Preserve previously collected data when stocks leave the research universe.
- Report selection shortfalls rather than silently relaxing eligibility criteria.

### Fundamental Data Management

- Support annual and quarterly income statements, balance sheets and cash flow statements.
- Preserve original provider data before normalization.
- Normalize financial metrics, units, currencies and fiscal periods.
- Store publication dates, availability timestamps, sources and revisions.
- Never use financial information before its actual availability date.
- Never substitute missing financial values with zero without justification.
- Calculate standardized financial ratios from validated data.
- Account for accounting standards and sector-specific reporting differences.
- Explicitly distinguish reported, derived and estimated financial values.

### Data Engineering Principles

- Separate raw, normalized and analytical datasets.
- Prefer bulk retrieval over unnecessary individual API requests.
- Implement incremental and idempotent ingestion.
- Validate schemas, identifiers and data quality.
- Detect and prevent duplicate records.
- Preserve existing data when providers fail.
- Keep provider implementations independent of analytical and strategy logic.
- Preserve historical records and source metadata.
- Use local fixtures for unit tests.

## Quantitative Finance Standards

- Prevent look-ahead bias and data leakage.
- Identify and document survivorship and selection bias.
- Use point-in-time data where available.
- Account for transaction costs, slippage and currency effects.
- Use realistic execution assumptions.
- Separate development, validation and final evaluation periods.
- Document mathematical formulas and assumptions.
- Never fabricate financial results.
- Compare strategies against suitable benchmarks.
- Clearly distinguish backtests, paper trading and live performance.
- Report data limitations and unavailable historical information.
- Do not execute real-money trades.

## Educational Requirements

The user is learning quantitative finance while building the platform.

For each new financial concept, maintain educational Markdown documentation covering:

- Definition and purpose
- Mathematical formula
- Worked numerical example
- Python implementation
- Interpretation
- Advantages and limitations

Provide detailed explanations when introducing new concepts or when requested.

Do not repeatedly explain concepts already documented unless necessary.

## Token and Context Efficiency

- Search for relevant files and symbols before reading large files.
- Read targeted sections instead of entire files where practical.
- Avoid repeatedly reading unchanged files within the same task.
- Do not scan unrelated directories.
- Exclude virtual environments, caches, generated files and large datasets from unnecessary inspection.
- Inspect dataset schemas, metadata and small samples rather than complete datasets.
- Limit terminal output to relevant information.
- Avoid reproducing entire source files in responses.
- Avoid repeating project objectives and previous decisions.
- Reuse existing documentation instead of duplicating content.
- Keep implementation plans and progress summaries concise.
- Do not sacrifice correctness, testing or financial safety to reduce token usage.
- Never invent token consumption statistics.

## Testing

Run relevant tests after modifications.

Use deterministic local fixtures for unit tests. Do not require live network access for unit tests.

Full regression command:

```bash
python -m pytest tests/ -v
```

Application launch command:

```bash
python -m streamlit run app.py
```

Never claim tests passed unless they were executed.

Report failed, skipped or unexecuted tests explicitly.

## Documentation Management

Maintain clear responsibilities:

- AGENTS.md: Permanent development rules.
- PROJECT_CONTEXT.md: Project objectives and current state.
- ROADMAP.md: Development milestones.
- DEVELOPMENT_LOG.md: Implementation progress and decisions.
- docs/architecture/: Architecture and data models.
- docs/: Financial concepts and technical documentation.
- config/: Configurable business and technical parameters.

Update only relevant documentation.

Do not duplicate detailed requirements across multiple files.

Do not mark incomplete milestones as completed.

## Response Format

For implementation tasks, report:

1. Changes implemented
2. Files created or modified
3. Tests executed and actual results
4. Assumptions, blockers and unresolved issues
5. Recommended next action

Keep routine implementation summaries under 250 words where practical.

For planning tasks, include scope, affected files, key decisions and acceptance criteria.

Provide detailed explanations when requested or required for financial correctness.

## Safety and Permissions

- Do not delete existing functionality without approval.
- Do not perform destructive data migrations without approval.
- Do not modify credentials or expose secrets.
- Do not commit, push or deploy without explicit approval.
- Do not implement functionality outside the approved scope.
- Report assumptions, blockers and unresolved issues.