"""Teste de ponta a ponta da API do Controle Financeiro.

Sobe o servidor (uvicorn) num banco SQLite temporário e exercita
todos os endpoints: seed das 7 transações de exemplo, resumo inicial,
CRUD completo e casos de erro. Não toca no finance.db de verdade.

Uso:
    python test_api.py
Requer: fastapi, uvicorn e requests instalados.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
PORT = 8123
BASE_URL = f"http://127.0.0.1:{PORT}"

# Valores esperados do seed (dossiê do projeto): receitas R$ 4.300,00,
# despesas R$ 2.000,90, saldo R$ 2.299,10 — tudo em centavos.
SEED_INCOME = 430000
SEED_EXPENSES = 200090
SEED_BALANCE = 229910

passed = []
failed = []


def check(name, condition, detail=""):
    if condition:
        passed.append(name)
        print(f"  PASS  {name}")
    else:
        failed.append(name)
        print(f"  FAIL  {name}  {detail}")


def wait_ready(timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE_URL}/", timeout=1)
            if r.status_code == 200:
                return True
        except requests.RequestException:
            time.sleep(0.3)
    return False


def main():
    tmpdir = tempfile.mkdtemp(prefix="finance-test-")
    env = dict(os.environ)
    env["FINANCE_DB"] = str(Path(tmpdir) / "test.db")
    env["PYTHONUNBUFFERED"] = "1"

    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app",
         "--port", str(PORT), "--host", "127.0.0.1"],
        cwd=BASE_DIR, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        print(f"Servidor de teste na porta {PORT} (banco temporário).")
        if not wait_ready():
            print("FALHA: o servidor não respondeu a tempo.")
            print(server.stdout.read() if server.stdout else "")
            return 1

        print("\n[seed] 7 transações de exemplo + resumo inicial")
        r = requests.get(f"{BASE_URL}/api/transactions")
        items = r.json()
        check("GET /api/transactions -> 200", r.status_code == 200)
        check("seed criou 7 transações", len(items) == 7, f"veio {len(items)}")
        check("todas marcadas como exemplo",
              all(t["is_example"] for t in items))
        check("descrições do seed conferem",
              {t["description"] for t in items} == {
                  "Salário mensal", "Projeto freelance", "Aluguel",
                  "Supermercado", "Conta de luz",
                  "Transporte por aplicativo", "Streaming de música"})

        r = requests.get(f"{BASE_URL}/api/summary")
        s = r.json()
        check("GET /api/summary -> 200", r.status_code == 200)
        check("receitas do seed = R$ 4.300,00",
              s["income_cents"] == SEED_INCOME, str(s))
        check("despesas do seed = R$ 2.000,90",
              s["expenses_cents"] == SEED_EXPENSES, str(s))
        check("saldo do seed = R$ 2.299,10",
              s["balance_cents"] == SEED_BALANCE, str(s))

        print("\n[create] POST /api/transactions")
        new = {"description": "Teste — lanche", "amount_cents": 2500,
               "kind": "despesa", "category": "Alimentação",
               "date": "2026-12-07"}
        r = requests.post(f"{BASE_URL}/api/transactions", json=new)
        check("POST válido -> 201", r.status_code == 201, str(r.status_code))
        created = r.json()
        new_id = created.get("id")
        check("POST devolve id", isinstance(new_id, int))
        check("POST devolve os dados enviados",
              created.get("description") == new["description"]
              and created.get("amount_cents") == 2500)

        r = requests.get(f"{BASE_URL}/api/transactions")
        check("lista passa a ter 8 itens", len(r.json()) == 8)
        r = requests.get(f"{BASE_URL}/api/summary")
        check("despesas sobem R$ 25,00 após o POST",
              r.json()["expenses_cents"] == SEED_EXPENSES + 2500)
        check("saldo cai R$ 25,00 após o POST",
              r.json()["balance_cents"] == SEED_BALANCE - 2500)

        print("\n[update] PUT /api/transactions/{id}")
        upd = dict(new, description="Teste — lanche editado",
                   amount_cents=3000)
        r = requests.put(f"{BASE_URL}/api/transactions/{new_id}", json=upd)
        check("PUT válido -> 200", r.status_code == 200)
        check("PUT altera descrição e valor",
              r.json()["description"] == "Teste — lanche editado"
              and r.json()["amount_cents"] == 3000)
        r = requests.get(f"{BASE_URL}/api/summary")
        check("despesas refletem a edição (R$ 30,00)",
              r.json()["expenses_cents"] == SEED_EXPENSES + 3000)

        print("\n[delete] DELETE /api/transactions/{id}")
        r = requests.delete(f"{BASE_URL}/api/transactions/{new_id}")
        check("DELETE válido -> 204", r.status_code == 204,
              str(r.status_code))
        r = requests.get(f"{BASE_URL}/api/transactions")
        check("lista volta a ter 7 itens", len(r.json()) == 7)
        r = requests.get(f"{BASE_URL}/api/summary")
        check("resumo volta ao inicial após o DELETE",
              r.json()["balance_cents"] == SEED_BALANCE)

        print("\n[erros] validações e 404")
        r = requests.post(f"{BASE_URL}/api/transactions",
                          json=dict(new, kind="outro"))
        check("POST com kind inválido -> 422", r.status_code == 422)
        r = requests.post(f"{BASE_URL}/api/transactions",
                          json=dict(new, amount_cents=0))
        check("POST com valor zero -> 422", r.status_code == 422)
        r = requests.post(f"{BASE_URL}/api/transactions",
                          json=dict(new, description=""))
        check("POST sem descrição -> 422", r.status_code == 422)
        r = requests.put(f"{BASE_URL}/api/transactions/99999", json=new)
        check("PUT de id inexistente -> 404", r.status_code == 404)
        r = requests.delete(f"{BASE_URL}/api/transactions/99999")
        check("DELETE de id inexistente -> 404", r.status_code == 404)
        r = requests.get(f"{BASE_URL}/api/summary?month=13-99")
        check("GET /api/summary com mês inválido -> 400",
              r.status_code == 400)

        print("\n[resumo mensal] GET /api/summary?month=AAAA-MM")
        r = requests.get(f"{BASE_URL}/api/summary?month=2026-12")
        check("resumo de 2026-12 = resumo total do seed",
              r.json()["balance_cents"] == SEED_BALANCE, str(r.json()))
        r = requests.get(f"{BASE_URL}/api/summary?month=2020-01")
        check("mês sem transações -> zeros",
              r.json()["balance_cents"] == 0
              and r.json()["income_cents"] == 0)

        print(f"\nResultado: {len(passed)} passou, {len(failed)} falhou.")
        if failed:
            print("Falhas:", ", ".join(failed))
            return 1
        print("Tudo certo — CRUD completo e resumo conferem com o dossiê.")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    sys.exit(main())
