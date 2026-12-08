"""
Backend do Controle Financeiro — FastAPI + SQLite.

Stack: FastAPI + Python stdlib (sqlite3). Nenhum ORM, nenhuma
dependência de banco além do sqlite3 da biblioteca padrão.

Banco de dados: ``finance.db`` (SQLite), criado na primeira execução,
ao lado deste arquivo. O caminho pode ser alterado com a variável de
ambiente ``FINANCE_DB``.

Na primeira execução, quando a tabela está vazia, o banco é populado
com as mesmas 7 transações de exemplo do aplicativo (mês atual, dias
limitados ao dia de hoje, como no front-end).

Para rodar:
    python -m venv .venv
    source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
    pip install -r requirements.txt
    uvicorn main:app --reload

A API fica em http://127.0.0.1:8000 (docs interativas em /docs).
"""

import os
import sqlite3
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("FINANCE_DB", BASE_DIR / "finance.db"))

# As 7 transações de exemplo do aplicativo (mesmo conteúdo do
# front-end). "day" é o dia do mês atual; na hora de popular, o dia
# é limitado ao dia de hoje, para nunca criar data futura.
SEED_TRANSACTIONS = [
    {"description": "Salário mensal", "amount_cents": 350000,
     "kind": "receita", "category": "Salário", "day": 5},
    {"description": "Projeto freelance", "amount_cents": 80000,
     "kind": "receita", "category": "Trabalho extra", "day": 12},
    {"description": "Aluguel", "amount_cents": 120000,
     "kind": "despesa", "category": "Moradia", "day": 10},
    {"description": "Supermercado", "amount_cents": 45670,
     "kind": "despesa", "category": "Alimentação", "day": 8},
    {"description": "Conta de luz", "amount_cents": 18990,
     "kind": "despesa", "category": "Contas e serviços", "day": 15},
    {"description": "Transporte por aplicativo", "amount_cents": 13240,
     "kind": "despesa", "category": "Transporte", "day": 6},
    {"description": "Streaming de música", "amount_cents": 2190,
     "kind": "despesa", "category": "Lazer", "day": 3},
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    description   TEXT    NOT NULL,
    amount_cents  INTEGER NOT NULL CHECK (amount_cents > 0),
    kind          TEXT    NOT NULL CHECK (kind IN ('receita', 'despesa')),
    category      TEXT    NOT NULL,
    date          TEXT    NOT NULL,
    is_example    INTEGER NOT NULL DEFAULT 0
);
"""


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão nova (thread-safe) já com o schema aplicado."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    return conn


def seed_if_empty() -> None:
    """Popula as 7 transações de exemplo, só quando o banco está vazio."""
    conn = get_connection()
    try:
        count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        if count > 0:
            return
        today = date.today()
        for item in SEED_TRANSACTIONS:
            day = min(item["day"], today.day)
            conn.execute(
                "INSERT INTO transactions "
                "(description, amount_cents, kind, category, date, is_example) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                (item["description"], item["amount_cents"], item["kind"],
                 item["category"], today.replace(day=day).isoformat()),
            )
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "description": row["description"],
        "amount_cents": row["amount_cents"],
        "kind": row["kind"],
        "category": row["category"],
        "date": row["date"],
        "is_example": bool(row["is_example"]),
    }


class TransactionIn(BaseModel):
    """Corpo de criação/edição de uma transação."""

    description: str = Field(..., min_length=1, max_length=120)
    amount_cents: int = Field(..., gt=0)
    kind: str = Field(...)
    category: str = Field(..., min_length=1, max_length=60)
    date: str = Field(...)
    is_example: bool = False

    @field_validator("description", "category")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("não pode ficar em branco")
        return value

    @field_validator("kind")
    @classmethod
    def _kind(cls, value: str) -> str:
        if value not in ("receita", "despesa"):
            raise ValueError("kind deve ser 'receita' ou 'despesa'")
        return value

    @field_validator("date")
    @classmethod
    def _date(cls, value: str) -> str:
        try:
            y, m, d = (int(part) for part in value.split("-"))
            date(y, m, d)
        except (ValueError, TypeError):
            raise ValueError("date deve ser uma data válida em AAAA-MM-DD")
        return value


app = FastAPI(title="Controle Financeiro API",
              description="Backend do app Controle Financeiro: FastAPI + SQLite.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo de portfólio; restrinja em produção
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    seed_if_empty()


@app.get("/")
def health() -> dict:
    return {"status": "ok", "app": "controle-financeiro"}


@app.get("/api/transactions")
def list_transactions() -> list[dict]:
    """Lista todas as transações (data decrescente, id decrescente)."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM transactions ORDER BY date DESC, id DESC"
        ).fetchall()
        return [row_to_dict(row) for row in rows]
    finally:
        conn.close()


@app.post("/api/transactions", status_code=201)
def create_transaction(payload: TransactionIn) -> dict:
    """Cria uma transação."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO transactions "
            "(description, amount_cents, kind, category, date, is_example) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (payload.description, payload.amount_cents, payload.kind,
             payload.category, payload.date, int(payload.is_example)),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return row_to_dict(row)
    finally:
        conn.close()


@app.put("/api/transactions/{transaction_id}")
def update_transaction(transaction_id: int, payload: TransactionIn) -> dict:
    """Atualiza uma transação existente (404 se não existir)."""
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=404,
                                detail="Transação não encontrada.")
        conn.execute(
            "UPDATE transactions SET description = ?, amount_cents = ?, "
            "kind = ?, category = ?, date = ?, is_example = ? WHERE id = ?",
            (payload.description, payload.amount_cents, payload.kind,
             payload.category, payload.date, int(payload.is_example),
             transaction_id),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()
        return row_to_dict(row)
    finally:
        conn.close()


@app.delete("/api/transactions/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int) -> None:
    """Exclui uma transação (404 se não existir)."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM transactions WHERE id = ?", (transaction_id,)
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404,
                                detail="Transação não encontrada.")
    finally:
        conn.close()


@app.get("/api/summary")
def get_summary(month: str | None = None) -> dict:
    """Totais: receitas, despesas e saldo (em centavos).

    Sem parâmetro, soma todas as transações. Com ``?month=AAAA-MM``,
    soma só as transações daquele mês (mesmo comportamento do resumo
    mensal do aplicativo).
    """
    conn = get_connection()
    try:
        query = ("SELECT kind, COALESCE(SUM(amount_cents), 0) AS total "
                 "FROM transactions")
        params: list[str] = []
        if month is not None:
            try:
                y, m = (int(part) for part in month.split("-"))
                date(y, m, 1)
            except (ValueError, TypeError):
                raise HTTPException(
                    status_code=400,
                    detail="month deve ser AAAA-MM, ex.: 2026-12.")
            query += " WHERE substr(date, 1, 7) = ?"
            params.append(month)
        query += " GROUP BY kind"
        totals = {"receita": 0, "despesa": 0}
        for row in conn.execute(query, params).fetchall():
            totals[row["kind"]] = row["total"]
        income = totals["receita"]
        expenses = totals["despesa"]
        return {
            "month": month,
            "income_cents": income,
            "expenses_cents": expenses,
            "balance_cents": income - expenses,
            "income": income / 100,
            "expenses": expenses / 100,
            "balance": (income - expenses) / 100,
        }
    finally:
        conn.close()
