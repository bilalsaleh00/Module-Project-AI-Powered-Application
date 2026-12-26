# 💰 AI Expense Tracker

**Module 9 — AI Software Engineering Capstone Project**

## Project Overview

AI Expense Tracker is a full-stack, AI-powered personal finance application that helps users track expenses, manage monthly budgets, visualize spending patterns, and ask financial education questions through an intelligent chatbot.

The application combines a secure FastAPI backend, SQLite database, Streamlit dashboard, ChromaDB semantic search, and Ollama language model. The entire system is containerized using Docker Compose.

## Key Features

- **User Authentication:** Secure registration and login using hashed passwords and JWT access tokens.
- **Expense Management:** Create, view, update, and delete expenses.
- **Budget Management:** Create and view monthly spending limits for different categories.
- **Monthly Dashboard:** Display budget limits, spending totals, remaining balances, and overspending alerts.
- **Data Visualization:** View expenses by category using interactive charts.
- **AI Financial Assistant:** Ask budgeting and saving questions and receive responses grounded in indexed educational documents.
- **Source Citations:** View source filenames used by the RAG system.
- **Persistent Storage:** Save financial records and vector embeddings using Docker volumes.
- **Automated Testing:** Five passing FastAPI tests using pytest.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Database | SQLite, SQLAlchemy |
| Authentication | JWT, Argon2 password hashing |
| AI / RAG | ChromaDB, Ollama, Llama 3.2 |
| Frontend | Streamlit, Pandas |
| Containerization | Docker, Docker Compose |
| Testing | pytest, HTTPX |
| Version Control | Git, GitHub |

## System Architecture

```text
                  USER
                   |
                   v
        +----------------------+
        |  Streamlit Frontend  |
        |      Port 8501       |
        +----------------------+
                   |
                   | HTTP + JWT
                   v
        +----------------------+
        |   FastAPI Backend    |
        |     Port 8000        |
        +----------------------+
           |        |       |
           v        v       v
       SQLAlchemy  ChromaDB  Ollama
           |        |       |
           v        v       v
         SQLite   Vector DB  Llama 3.2
         Storage  Embeddings Responses
```

The frontend communicates with the FastAPI backend through REST endpoints. The backend uses SQLite for authenticated user data and ChromaDB for retrieving relevant financial knowledge. Ollama generates responses using the retrieved context.

## Database Design

Three related tables are implemented:

- **users:** `id`, `email`, `password_hash`, `created_at`
- **expenses:** `id`, `user_id`, `amount`, `category`, `description`, `expense_date`
- **budgets:** `id`, `user_id`, `category`, `monthly_limit`

The `expenses.user_id` and `budgets.user_id` fields reference `users.id`, establishing one-to-many relationships.

Expense and budget queries are filtered by authenticated user ID.

## Project Structure

```text
AI-Expense-Tracker/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── rag.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── docs/
│   │   └── budgeting_basics.txt
│   └── tests/
│       └── test_api.py
├── frontend/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Setup and Installation

### Prerequisites

- Git
- Docker Desktop with Linux containers enabled
- Docker Compose
- Internet access for downloading dependencies and the Ollama model

Python does not need to be installed locally when running the application with Docker.

### 1. Clone the Repository

```bash
git clone https://github.com/bilalsaleh00/Module-Project-AI-Powered-Application.git
cd Module-Project-AI-Powered-Application
```

### 2. Configure Environment Variables

Create a `.env` file in the project root.

Generate a strong random `SECRET_KEY` and configure the following values:

```dotenv
SECRET_KEY=REPLACE_WITH_A_RANDOM_SECRET
ACCESS_TOKEN_EXPIRE_MINUTES=30
MODEL_NAME=llama3.2:1b
MAX_RESULTS=3
CONFIDENCE_THRESHOLD=0.6
```

Never commit `.env`, real passwords, tokens, or local databases to GitHub.

### 3. Start the Application

```bash
docker compose up --build -d
```

Check the containers:

```bash
docker compose ps
```

The Docker Compose stack contains three services:

- `backend` — FastAPI
- `frontend` — Streamlit
- `ollama` — Local language model server

### 4. Download the AI Model

On the first setup, download the Ollama model inside its container:

```bash
docker compose exec ollama ollama pull llama3.2:1b
```

Verify that it is installed:

```bash
docker compose exec ollama ollama list
```

### 5. Index Financial Knowledge Documents

```bash
docker compose exec backend python -c "from backend.rag import ingest_documents; print(ingest_documents())"
```

The command reads the documents from `backend/docs`, creates embeddings, and saves them in ChromaDB.

### 6. Open the Application

**Streamlit Dashboard:**

http://localhost:8501

**FastAPI Swagger Documentation:**

http://localhost:8002/docs

The backend listens internally on port `8000`, which is mapped to port `8002` on the development computer.

### 7. Stop the Application

```bash
docker compose down
```

Docker named volumes preserve the SQLite database, ChromaDB data, and downloaded Ollama model across normal container restarts.

**Warning:** `docker compose down -v` removes named volumes and can delete saved application data.

## Usage Guide

### Register and Log In

Open the Streamlit application, select **Register**, and create an account using an email address and password.

Log in to access the protected dashboard.

### Add an Expense

Choose **Add Expense**, enter the amount, category, description, and date, and save the expense.

### View Expenses

Choose **Expenses** to view expense records, category spending charts, and total spending.

### Manage Budgets

Choose **Budgets** to create a monthly category spending limit.

### Monitor Monthly Spending

Choose **Dashboard** and select a year and month. The application calculates spending totals and the remaining balance for each budget.

For example:

| Metric | Amount |
|---|---:|
| Food budget | $500.00 |
| Spending | $75.00 |
| Remaining | $425.00 |

### Ask the AI Assistant

Choose **AI Assistant** and type a question such as:

> How can I reduce grocery expenses?

The RAG pipeline searches the indexed financial education documents, retrieves relevant passages, and asks Ollama to generate a response.

The interface displays the answer, source filenames, and retrieval confidence.

## RAG Pipeline

The Retrieval-Augmented Generation process includes:

1. **Document Loading:** Read `.txt` and `.md` files from the knowledge folder.
2. **Chunking:** Split content into paragraphs and smaller word-based sections.
3. **Embedding:** Convert document chunks into vector representations.
4. **Storage:** Save embeddings and source metadata in ChromaDB.
5. **Retrieval:** Search for the most relevant chunks for a question.
6. **Guardrail:** Reject questions when no relevant context passes the configured distance threshold.
7. **Generation:** Send the retrieved context to Ollama for answer generation.
8. **Response:** Return an answer, source filenames, and retrieval confidence.

The AI assistant provides educational information. Generated responses may contain mistakes and are not guaranteed to be fully supported by the retrieved documents.

Financial totals and budget calculations are performed using SQLAlchemy and Python rather than generated by the LLM.


## API Endpoints

| Method | Endpoint | Description | Authentication Required |
|---|---|---|---|
| GET | `/` | API welcome message | No |
| POST | `/register` | Register a new user | No |
| POST | `/login` | Login and receive JWT token | No |
| GET | `/me` | Get current user information | Yes |
| POST | `/expenses` | Create an expense | Yes |
| GET | `/expenses` | List user expenses | Yes |
| PUT | `/expenses/{expense_id}` | Update an expense | Yes |
| DELETE | `/expenses/{expense_id}` | Delete an expense | Yes |
| POST | `/budgets` | Create a budget | Yes |
| GET | `/budgets` | List user budgets | Yes |
| GET | `/budgets/summary` | View monthly budget summary | Yes |
| POST | `/ask` | Ask AI financial assistant | Yes |

Protected endpoints require a valid JWT access token.

## Automated Testing

Install the backend dependencies and testing tools if running tests locally:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install pytest httpx
```

Run the tests from the project root:

```bash
python -m pytest backend/tests/test_api.py -v
```

The project includes five tests:

1. `test_register_user`
2. `test_login_user`
3. `test_unauthorized_user`
4. `test_create_expense`
5. `test_budget_summary`

**Latest local test result: 5 passed, 1 warning.**

Tests use a separate in-memory SQLite database to avoid modifying real application records.

## Security Considerations

- Passwords are hashed with Argon2.
- JWT protects private endpoints.
- User-owned expense and budget records are filtered by user ID.
- Secret keys are provided through environment variables.
- The `.env` file and SQLite database files are excluded from Git.
- Educational RAG documents are separate from private transaction records.

This is an educational prototype. Additional security hardening, monitoring, deployment configuration, and end-to-end testing would be required before handling real financial data in production.

## Known Limitations and Future Improvements

- Improve AI answer grounding and citation accuracy.
- Add editing and deleting budgets through the frontend.
- Add monthly and category-based analytics.
- Support CSV transaction imports and exports.
- Add more financial education documents from verified sources.
- Add automated model initialization and document ingestion during startup.
- Improve expired-token handling and account management.
- Add CI/CD with GitHub Actions.
- Add deployment monitoring, rate limits, and HTTPS.

## Capstone Demonstration

The five-minute presentation covers:

1. Starting the application with Docker Compose.
2. Registering or logging in and showing the dashboard.
3. Adding an expense and reviewing the updated budget summary.
4. Asking an AI question and displaying source citations.
5. Explaining the architecture, guardrails, and future improvements.

## Project Status

The core application has been demonstrated locally and within Docker Compose, with five passing API tests.

**Course:** AI Software Engineering — Module 9 Capstone  
**Project:** AI Expense Tracker