from collections import Counter
from datetime import datetime

from sqlalchemy.orm import Session

from ..models import Calculation, Operation, ValidationIssue
from .rules_engine import calc_tax, find_rule


def run_calculation(db: Session, taxpayer_id: int, period: str, scenario: str, rule_version: str | None = None) -> dict:
    year, month = period.split("-")
    period_start = f"{year}-{month}-01"
    ops = (
        db.query(Operation)
        .filter(
            Operation.taxpayer_id == taxpayer_id,
            Operation.operation_date >= period_start,
            Operation.operation_date < _next_period(period_start),
        )
        .all()
    )

    db.query(Calculation).filter(
        Calculation.taxpayer_id == taxpayer_id,
        Calculation.period == period,
        Calculation.scenario == scenario,
    ).delete()

    total_due = 0.0
    generated = []
    for op in ops:
        rule = find_rule(db, op.operation_type, op.operation_date, rule_version)
        tax_base, due = calc_tax(op.amount, rule.base_pct, rule.rate)
        total_due += due
        explanation = (
            f"op={op.operation_type}; valor={op.amount:.2f}; base_pct={rule.base_pct:.4f}; "
            f"aliquota={rule.rate:.4f}; doc={rule.doc_required}; versao={rule.version}"
        )
        calc = Calculation(
            taxpayer_id=taxpayer_id,
            period=period,
            operation_id=op.id,
            rule_version=rule.version,
            tax_base=tax_base,
            tax_rate=rule.rate,
            tax_due=due,
            scenario=scenario,
            explanation=explanation,
        )
        db.add(calc)
        generated.append(calc)

    _generate_validation_issues(db, taxpayer_id, period, ops)
    db.commit()

    return {
        "period": period,
        "taxpayer_id": taxpayer_id,
        "scenario": scenario,
        "operations": len(ops),
        "total_due": round(total_due, 2),
        "rules": dict(Counter([c.rule_version for c in generated])) if generated else {},
        "generated_at": datetime.utcnow().isoformat(),
    }


def _next_period(period_start: str) -> str:
    y, m, _ = map(int, period_start.split("-"))
    if m == 12:
        return f"{y + 1}-01-01"
    return f"{y}-{m + 1:02d}-01"


def _generate_validation_issues(db: Session, taxpayer_id: int, period: str, ops: list[Operation]) -> None:
    db.query(ValidationIssue).filter(
        ValidationIssue.taxpayer_id == taxpayer_id,
        ValidationIssue.period == period,
    ).delete()

    for op in ops:
        if op.amount <= 0:
            db.add(
                ValidationIssue(
                    taxpayer_id=taxpayer_id,
                    period=period,
                    severity="erro_critico",
                    code="VALOR_INVALIDO",
                    message=f"Operacao {op.id} com valor nao positivo.",
                )
            )
        if op.classification_confidence < 0.7:
            db.add(
                ValidationIssue(
                    taxpayer_id=taxpayer_id,
                    period=period,
                    severity="alerta",
                    code="CLASSIFICACAO_INCERTA",
                    message=f"Operacao {op.id} classificada com baixa confianca ({op.classification_confidence:.2f}).",
                )
            )
        if op.document_type == "pendente":
            db.add(
                ValidationIssue(
                    taxpayer_id=taxpayer_id,
                    period=period,
                    severity="informativo",
                    code="DOCUMENTO_PENDENTE",
                    message=f"Operacao {op.id} sem documento fiscal definido.",
                )
            )
