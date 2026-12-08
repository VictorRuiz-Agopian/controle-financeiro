# Controle Financeiro — Backend

Backend do aplicativo **Controle Financeiro**: API REST em Python com
**FastAPI** e banco **SQLite** (módulo `sqlite3` da biblioteca padrão —
sem ORM, sem dependência extra de banco).

Com este backend o projeto passa a ser full-stack de verdade:
JavaScript + CSS no front-end (um único arquivo `index.html` estático),
FastAPI + SQLite no back-end. O repositório mostra o código do servidor
aqui em `server/`; o front-end fica na raiz do projeto
(`controle-financeiro/index.html`).

## Endpoints

| Método | Rota | O que faz |
| --- | --- | --- |
| `GET` | `/` | Saúde da API (`{"status": "ok"}`) |
| `GET` | `/api/transactions` | Lista todas as transações (data desc., id desc.) |
| `POST` | `/api/transactions` | Cria uma transação (201) |
| `PUT` | `/api/transactions/{id}` | Atualiza uma transação (404 se não existir) |
| `DELETE` | `/api/transactions/{id}` | Exclui uma transação (204; 404 se não existir) |
| `GET` | `/api/summary` | Totais: receitas, despesas e saldo (em centavos; opcional `?month=AAAA-MM`) |

Documentação interativa automática: `http://127.0.0.1:8000/docs`.

### Formato da transação

```json
{
  "id": 1,
  "description": "Salário mensal",
  "amount_cents": 350000,
  "kind": "receita",
  "category": "Salário",
  "date": "2026-12-05",
  "is_example": true
}
```

Valores em **centavos inteiros** (`amount_cents`, sempre positivo — o
sinal vem de `kind`: `"receita"` ou `"despesa"`), para evitar erros de
arredondamento. Validações: descrição obrigatória (até 120 caracteres),
valor maior que zero, categoria obrigatória (até 60 caracteres) e data
válida em `AAAA-MM-DD`.

## Como rodar

```bash
cd server
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

A API fica em `http://127.0.0.1:8000`.

Para testar, rode `python test_api.py` (sobe o servidor num banco
temporário e exercita todos os endpoints — CRUD completo e casos de
erro). Requer `fastapi`, `uvicorn` e `requests` instalados.

## Banco de dados

O arquivo `finance.db` (SQLite) é criado automaticamente na primeira
execução, ao lado de `main.py`. O caminho pode ser alterado com a
variável de ambiente `FINANCE_DB`. O banco **não** vai para o Git
(ver `.gitignore`).

Na primeira execução, quando a tabela está vazia, o banco é populado
com as mesmas **7 transações de exemplo** do aplicativo — Salário
mensal (R$ 3.500,00), Projeto freelance (R$ 800,00), Aluguel
(R$ 1.200,00), Supermercado (R$ 456,70), Conta de luz (R$ 189,90),
Transporte por aplicativo (R$ 132,40) e Streaming de música
(R$ 21,90) —, com datas no mês atual (dias limitados ao dia de hoje,
como no front-end). Saldo inicial: **R$ 2.299,10**. Depois disso, tudo
que for criado, editado ou excluído persiste no banco; os exemplos só
são inseridos uma vez.

## Front-end e o demo online

O front-end publicado é o arquivo `index.html` estático único na raiz
do projeto (`controle-financeiro/`), em JavaScript + CSS. O demo online
guarda os dados só no navegador de cada visitante (localStorage) e não
faz nenhuma requisição a este backend — cada visitante vê apenas as
próprias transações, e um botão "Restaurar exemplos" volta as 7
transações de exemplo.

Este backend continua no repositório como a parte full-stack do
projeto: rode-o localmente (veja "Como rodar" acima) para testar a API
— por exemplo, com `curl http://127.0.0.1:8000/api/transactions` ou
pela documentação interativa em `/docs`.
