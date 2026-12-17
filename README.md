# NL→SQL Analytics Copilot

An AI-powered analytics application that converts natural-language questions into SQL queries, validates them, executes them safely against a PostgreSQL database, and presents the results with automatically selected visualizations.

## Features

- **Natural Language to SQL:** Convert plain-English questions into PostgreSQL queries using a local Ollama LLM.
- **Schema-Aware Generation:** Inspect the database schema and use it as context for SQL generation.
- **SQL Validation:** Validate generated queries using SQLGlot before execution.
- **Read-Only Execution:** Execute queries inside read-only database transactions.
- **Query Safeguards:** Apply statement timeouts and estimated query-cost checks.
- **REST API:** Expose query and schema endpoints using FastAPI.
- **Interactive Dashboard:** Display query results and automatically selected visualizations using Streamlit and Plotly.
- **Evaluation Harness:** Measure SQL validity, execution accuracy, and processing time.
- **Code Quality:** Maintain code quality using Ruff, Black, and mypy.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.12+ |
| Database | PostgreSQL |
| LLM | Ollama (`qwen2.5:3b`) |
| API | FastAPI |
| Database Toolkit | SQLAlchemy |
| PostgreSQL Driver | psycopg 3 |
| SQL Parsing and Validation | SQLGlot |
| Frontend | Streamlit |
| Visualization | Plotly |
| Data Processing | Pandas |
| Testing | pytest |
| Linting | Ruff |
| Formatting | Black |
| Type Checking | mypy |
| Dependency Management | uv |
| Database Containerization | Docker Compose |

## Architecture
## Architecture Overview

![NL-to-SQL Analytics Copilot Architecture](docs/architecture.png)
The application follows a pipeline that transforms a natural-language question into a validated SQL query and returns analytical results.

```text
                   User
                    |
                    v
          Natural Language Question
                    |
                    v
             FastAPI Backend
                    |
                    v
          Database Schema Inspector
                    |
                    v
              LLM Generator
             (Ollama Model)
                    |
                    v
              SQL Validator
               (SQLGlot)
                    |
                    v
             Query Executor
                    |
          +---------+---------+
          |                   |
          v                   v
     Read-Only DB       Query Safeguards
      Transaction       Timeout and Cost
          |                   |
          +---------+---------+
                    |
                    v
             PostgreSQL
                    |
                    v
             Query Results
                    |
                    v
          Streamlit Dashboard
                    |
          +---------+---------+
          |                   |
          v                   v
       Results Table    Plotly Charts
```

## Project Structure

```text
nl2sql-copilot/
│
├── app/
│   ├── api/
│   │   ├── routes.py
│   │   └── schemas.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── generator.py
│   │   └── llm.py
│   │
│   ├── db/
│   │   ├── executor.py
│   │   ├── import_data.py
│   │   ├── models.py
│   │   ├── prepare_data.py
│   │   ├── schema.py
│   │   └── session.py
│   │
│   ├── eval/
│   │   ├── check_expected_queries.py
│   │   ├── evaluator.py
│   │   ├── run_evaluation.py
│   │   └── test_cases.py
│   │
│   ├── observability/
│   │   └── tracing.py
│   │
│   ├── safety/
│   │   └── validator.py
│   │
│   ├── main.py
│   └── ui.py
│
├── tests/
│
├── docker/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
└── README.md
```

## Dataset

The project uses a fintech-style transactional dataset derived from the [Credit Card Transactions Fraud Detection Dataset](https://www.kaggle.com/datasets/kartik2112/fraud-detection).

The data is organized into four PostgreSQL tables:

| Table | Description |
|---|---|
| `accounts` | Account information and account types |
| `merchants` | Merchant information and countries |
| `categories` | Transaction categories |
| `transactions` | Transaction amounts, dates, statuses, and relationships |

### Dataset Statistics

| Metric | Count |
|---|---:|
| Transactions | 1,296,675 |
| Accounts | 983 |
| Merchants | 693 |
| Categories | 14 |
| Fraudulent Transactions | 7,506 |

The local dataset files are not included in this repository.

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Ollama](https://ollama.com/)
- Git

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd nl2sql-copilot
```

### 2. Install Dependencies

```bash
uv sync
```

### 3. Configure Environment Variables

Create a local `.env` file using the example configuration:

```bash
cp .env.example .env
```

Configure your database connection and Ollama model:

```env
DATABASE_URL=postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@localhost:15432/nl2sql
OLLAMA_MODEL=qwen2.5:3b
```

Use credentials for a PostgreSQL user with read-only access to the analytics database.

Never commit your `.env` file or database credentials.

### 4. Start PostgreSQL

Start the PostgreSQL container:

```bash
docker compose up -d
```

Verify that the container is running:

```bash
docker compose ps
```

### 5. Download the Ollama Model

```bash
ollama pull qwen2.5:3b
```

Make sure the Ollama service is running before sending queries.

### 6. Prepare and Import the Dataset

Prepare the source dataset and import the processed data into PostgreSQL using the project's database preparation and import scripts.

The source dataset must be downloaded separately and placed in the expected local data directory.

### 7. Start the FastAPI Backend

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

Health endpoint:

`http://127.0.0.1:8000/health`

### 8. Start the Streamlit Dashboard

Open another terminal and run:

```bash
uv run streamlit run app/ui.py
```

The dashboard will be available at:

`http://localhost:8501`

## Example Questions

You can ask natural-language questions such as:

- Show the total transaction amount by category.
- Show the number of transactions by status.
- Find the top 5 merchants by transaction count.
- Calculate the average transaction amount by account type.
- Show me the 10 largest transactions.
- Show the 10 most recent transactions.
- Count transactions by merchant country.
- How many distinct accounts are present in the database?
- Show the distribution of transaction amounts.

The application generates SQL, validates it, executes it, and displays the results.

## SQL Safety and Validation

The application uses multiple safeguards to reduce the risk of unsafe SQL execution.

- Only a single `SELECT` statement is accepted.
- Tables are restricted to the permitted analytics tables.
- SQL functions are checked against validation rules.
- Queries must include a valid `LIMIT` clause.
- Query execution occurs inside a read-only transaction.
- A statement timeout limits query execution time.
- An estimated query-cost check helps reject expensive queries.
- The PostgreSQL database user is configured with read-only permissions.

These safeguards provide layered protection but do not guarantee complete security against every possible SQL attack or database failure.

## Running Tests

Run the complete test suite:

```bash
uv run python -m pytest -v
```

## Code Quality Checks

Run Ruff:

```bash
uv run ruff check .
```

Check Black formatting:

```bash
uv run black --check .
```

Run mypy:

```bash
uv run mypy app
```

## Evaluation

Run the evaluation harness:

```bash
uv run python -m app.eval.run_evaluation
```

The evaluation framework measures:

- **Valid SQL Rate:** Percentage of generated queries accepted by the SQL validator.
- **Execution Accuracy:** Percentage of generated queries that return results matching the expected queries.
- **Average Processing Time:** Average time taken to process a natural-language question.

### Current Benchmark Results

The current 10-case evaluation benchmark achieved:

| Metric | Result |
|---|---:|
| Valid SQL Rate | 100% |
| Execution Accuracy | 100% |
| Average Processing Time | 1.76 seconds |

These results reflect the current benchmark and do not guarantee equivalent accuracy on unseen questions or different database schemas.

## Current Project Scope

The first version focuses on a single PostgreSQL analytics database containing fintech-style transactional data.

### Included

- Natural-language SQL generation.
- Database schema inspection.
- SQL validation.
- Read-only query execution.
- Query timeout and estimated-cost safeguards.
- FastAPI backend.
- Streamlit dashboard.
- Automatic chart selection.
- Evaluation harness.

### Outside Current Scope

- INSERT, UPDATE, DELETE, and DDL operations.
- Cross-database querying.
- Fine-tuning custom language models.
- Authentication and multi-tenancy.
- Production deployment.

## Future Improvements

Potential future improvements include:

- Expand the evaluation benchmark with more complex natural-language questions.
- Improve SQL generation for ambiguous and multi-table questions.
- Add richer query observability and tracing.
- Improve error handling and user feedback.
- Add automated CI checks through GitHub Actions.
- Deploy the application for public demonstration.

## Disclaimer

This is an educational and portfolio project exploring natural-language interfaces for analytical databases. It is not intended to be used as a production financial decision-making system.

## Author

**NL→SQL Analytics Copilot** — A project exploring the intersection of Large Language Models, SQL, database safety, and interactive analytics.
