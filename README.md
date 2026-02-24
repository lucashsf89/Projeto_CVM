# FiscalAI MVP

Aplicacao MVP completa com landing page inspirada em plataformas fiscais e fluxo operacional imobiliario.

## Base tecnica aplicada
- Arquitetura modular com API stateless
- Motor de regras versionado e parametrizavel
- Simulacao e fechamento reproduciveis
- Trilhas de auditoria e tarefas internas
- UX orientada a pendencias e excecoes

## Stack
- FastAPI + Jinja2
- SQLAlchemy + SQLite (simulacao local)
- CSS/JS vanilla (sem lock-in de framework frontend)

## Empresa seed
- `NB - MVP Test`

## Como rodar local
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Endpoints principais
- Landing: `http://127.0.0.1:8000/`
- App MVP: `http://127.0.0.1:8000/app`
- Docs API: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`

## CSV para importacao
Cabecalho esperado:
```csv
descricao,valor,data
Aluguel unidade B,23000,2026-01-15
Comissao corretagem unidade C,8000,2026-01-28
```
