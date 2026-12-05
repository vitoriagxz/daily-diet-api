# Daily Diet API

API REST em Flask para controle de dieta diária.

## Rodar
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py        # http://127.0.0.1:5000
```
Testes: `pip install pytest && pytest -q`

## Rotas
| Método | Rota | Descrição |
|---|---|---|
| POST | /register | `{username, password}` |
| POST | /login | `{username, password}` (sessão por cookie) |
| GET | /logout | encerra sessão |
| POST | /meals | `{name, description, eaten_at, on_diet}` |
| GET | /meals | lista suas refeições |
| GET | /meals/<id> | detalhe |
| PUT | /meals/<id> | atualização (campos parciais) |
| DELETE | /meals/<id> | remove |
| GET | /meals/metrics | total, dentro/fora da dieta, melhor sequência |

`eaten_at` em ISO 8601, ex: `2026-12-05T12:30:00`. Cada usuário só acessa as próprias refeições.
