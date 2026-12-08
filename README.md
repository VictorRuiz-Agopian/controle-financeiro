# Controle Financeiro

Aplicativo full-stack de finanças pessoais para acompanhar receitas e
despesas: cadastro, edição e exclusão de transações, organização por
categorias, saldo atual, resumo mensal e gráfico.

## Stack

- **Front-end:** arquivo `index.html` estático único (JavaScript + CSS),
  na raiz do projeto.
- **Demo:** guarda os dados só no navegador de cada visitante
  (localStorage) e não faz nenhuma requisição de rede.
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

O demo não depende de nenhum servidor: os dados ficam salvos só no
navegador de cada visitante (localStorage) e nenhuma requisição é
feita a uma API. O backend em Python (FastAPI + SQLite) continua no
repositório, na pasta `server/`, como a parte full-stack do projeto —
para rodá-lo localmente, veja "Como rodar o backend local" acima.

## Dados de exemplo

Na primeira visita, quando ainda não há dados salvos no navegador, o
demo carrega as mesmas **7 transações de exemplo** — Salário mensal
(R$ 3.500,00), Projeto freelance (R$ 800,00), Aluguel (R$ 1.200,00),
Supermercado (R$ 456,70), Conta de luz (R$ 189,90), Transporte por
aplicativo (R$ 132,40) e Streaming de música (R$ 21,90) —, com saldo
inicial de **R$ 2.299,10**. (O backend usa os mesmos 7 exemplos para
popular o banco vazio, quando rodado localmente.)

> Os dados do demo ficam salvos só no navegador de cada visitante
> (localStorage): cada pessoa vê apenas as próprias transações. O
> botão "Restaurar exemplos" volta as 7 transações de exemplo.
