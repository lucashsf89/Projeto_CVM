from datetime import date

from sqlalchemy.orm import Session

from ..models import TaxRule


def suggest_operation_type(description: str) -> tuple[str, float]:
    text = description.lower()
    rules = [
        ("locacao", ["aluguel", "locacao", "locação"]),
        ("venda", ["venda", "alienacao", "alienação"]),
        ("administracao", ["administracao", "administração", "gestao"]),
        ("corretagem", ["corretagem", "intermediacao", "intermediação", "comissao"]),
        ("construcao", ["obra", "construcao", "construção"]),
        ("cessao", ["cessao", "cessão"]),
    ]
    for op_type, keywords in rules:
        if any(k in text for k in keywords):
            return op_type, 0.91
    return "locacao", 0.62


def find_rule(db: Session, operation_type: str, op_date: date, requested_version: str | None = None) -> TaxRule:
    query = db.query(TaxRule).filter(
        TaxRule.operation_type == operation_type,
        TaxRule.effective_from <= op_date,
        TaxRule.effective_to >= op_date,
        TaxRule.active.is_(True),
    )
    if requested_version:
        query = query.filter(TaxRule.version == requested_version)
    rule = query.order_by(TaxRule.version.desc()).first()
    if not rule:
        fallback = db.query(TaxRule).filter(TaxRule.operation_type == operation_type).order_by(TaxRule.version.desc()).first()
        if fallback:
            return fallback
        raise ValueError(f"Regra nao encontrada para operacao {operation_type}")
    return rule


def calc_tax(amount: float, base_pct: float, rate: float) -> tuple[float, float]:
    tax_base = round(amount * base_pct, 2)
    due = round(tax_base * rate, 2)
    return tax_base, due
