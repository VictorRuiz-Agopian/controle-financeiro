# Controle Financeiro

Aplicativo full-stack de finanças pessoais para acompanhar receitas e
despesas: cadastro, edição e exclusão de transações, organização por
categorias, saldo atual, resumo mensal e gráfico.

## Stack

- **Front-end:** arquivo `index.html` estático único (JavaScript + CSS),
  na raiz do projeto.
- **Back-end:** Python com FastAPI + SQLite, em `server/`
  (sem ORM — usa o módulo `sqlite3` da biblioteca padrão).

## Como rodar o backend local

```bash
cd server
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

A API fica em `http://127.0.0.1:8000`, com documentação interativa
automática em `http://127.0.0.1:8000/docs`.

Para testar os endpoints, rode `python test_api.py` (sobe o servidor
num banco temporário e exercita o CRUD completo e os casos de erro).

## Endpoints

| Método | Rota | O que faz |
| --- | --- | --- |
| `GET` | `/` | Saúde da API (`{"status": "ok"}`) |
| `GET` | `/api/transactions` | Lista todas as transações |
| `POST` | `/api/transactions` | Cria uma transação (201) |
| `PUT` | `/api/transactions/{id}` | Atualiza uma transação (404 se não existir) |
| `DELETE` | `/api/transactions/{id}` | Exclui uma transação (204; 404 se não existir) |
| `GET` | `/api/summary` | Totais: receitas, despesas e saldo (em centavos; opcional `?month=AAAA-MM`) |

Valores em centavos inteiros (`amount_cents`, sempre positivo — o
sinal vem de `kind`: `"receita"` ou `"despesa"`).

## Como abrir o demo

Basta abrir o arquivo `index.html` no navegador, ou servir a pasta
com um servidor estático:

```bash
python -m http.server
```

Por padrão o front-end usa a API pública hospedada no Render (plano
gratuito). Para apontar para o backend local, troque a linha no topo
do `index.html`:

```js
var API_BASE = "http://127.0.0.1:8000";
```

## Dados de exemplo

Na primeira execução, quando o banco está vazio, ele é populado com as
mesmas **7 transações de exemplo** do aplicativo — Salário mensal
(R$ 3.500,00), Projeto freelance (R$ 800,00), Aluguel (R$ 1.200,00),
Supermercado (R$ 456,70), Conta de luz (R$ 189,90), Transporte por
aplicativo (R$ 132,40) e Streaming de música (R$ 21,90) —, com saldo
inicial de **R$ 2.299,10**.

> **Atenção:** no demo público, os dados são **compartilhados entre
> os visitantes** — se alguém apagar um exemplo, ele some para todos
> até o serviço reiniciar e os 7 exemplos voltarem. No plano gratuito
> do Render o serviço hiberna após inatividade, e a primeira
> requisição pode levar ~50s ou mais.
