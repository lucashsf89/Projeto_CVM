import json
from datetime import date

from sqlalchemy.orm import Session

from ..models import Contract, Operation, TaxRule, Taxpayer, User
from .rules_engine import suggest_operation_type


def seed_data(db: Session) -> None:
    if db.query(User).first():
        return

    user = User(name="Equipe Fiscal", email="fiscal@demo.com", role="admin")
    db.add(user)

    taxpayer = Taxpayer(
        name="NB - MVP Test",
        doc_type="CNPJ",
        doc_number="12.345.678/0001-90",
        regime="lucro_presumido",
        segment="locacao",
        uf="SP",
        city="Sao Paulo",
        status="ativo",
    )
    db.add(taxpayer)
    db.flush()

    rules = [
        TaxRule(version="2026.01", operation_type="locacao", effective_from=date(2026, 1, 1), effective_to=date(2026, 12, 31), doc_required="NFS-e", rate=0.0500, base_pct=1.0, active=True),
        TaxRule(version="2026.01", operation_type="corretagem", effective_from=date(2026, 1, 1), effective_to=date(2026, 12, 31), doc_required="NFS-e", rate=0.0650, base_pct=1.0, active=True),
        TaxRule(version="2026.01", operation_type="administracao", effective_from=date(2026, 1, 1), effective_to=date(2026, 12, 31), doc_required="NFS-e", rate=0.0450, base_pct=1.0, active=True),
        TaxRule(version="2026.02", operation_type="locacao", effective_from=date(2026, 7, 1), effective_to=date(2026, 12, 31), doc_required="NFS-e", rate=0.0580, base_pct=1.0, active=True),
    ]
    db.add_all(rules)

    contract = Contract(
        taxpayer_id=taxpayer.id,
        operation_type="locacao",
        party_a="NB - MVP Test",
        party_b="Locatario Alpha SA",
        value=18000.00,
        periodicity="mensal",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        commission_pct=5.0,
        withholding_pct=0.0,
        city="Sao Paulo",
        status="ativo",
    )
    db.add(contract)

    seed_ops = [
        ("Aluguel loja centro janeiro", 18000.00, date(2026, 1, 15)),
        ("Comissao corretagem venda unidade A", 9500.00, date(2026, 1, 20)),
        ("Taxa administracao condominio", 3100.00, date(2026, 1, 25)),
    ]

    for desc, amount, dt in seed_ops:
        op_type, conf = suggest_operation_type(desc)
        db.add(
            Operation(
                taxpayer_id=taxpayer.id,
                operation_type=op_type,
                description=desc,
                amount=amount,
                operation_date=dt,
                classification_confidence=conf,
                document_type="pendente",
                status="novo",
            )
        )

    db.commit()


def parse_csv_content(content: str) -> tuple[list[dict], list[dict]]:
    rows = []
    errors = []
    for idx, line in enumerate(content.splitlines(), start=1):
        if idx == 1:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            errors.append({"line": idx, "error": "colunas insuficientes"})
            continue
        try:
            desc = parts[0]
            amount = float(parts[1])
            dt = date.fromisoformat(parts[2])
            rows.append({"description": desc, "amount": amount, "operation_date": dt})
        except Exception as exc:
            errors.append({"line": idx, "error": str(exc)})
    return rows, errors


def json_dumps(payload: dict | list) -> str:
    return json.dumps(payload, ensure_ascii=True)
