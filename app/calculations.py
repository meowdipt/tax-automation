from datetime import date
from decimal import Decimal, getcontext, ROUND_HALF_UP
import logging
import pandas as pd
from sqlalchemy import select, and_, func, or_
from sqlalchemy.orm import Session
from .models import JournalEntry, JournalLine, Account, VatInvoice, TaxRate, PayrollItem

getcontext().prec = 28
getcontext().rounding = ROUND_HALF_UP
logger = logging.getLogger("tax_calculations")

def _period_filter(start: date, end: date):
    return and_(JournalEntry.entry_date >= start, JournalEntry.entry_date <= end)

def _get_tax_rate(session: Session, tax: str, on_date: date) -> Decimal:
    q = select(TaxRate.rate).where(
        TaxRate.tax == tax,
        TaxRate.valid_from <= on_date,
        or_(TaxRate.valid_to.is_(None), TaxRate.valid_to >= on_date),
    ).order_by(TaxRate.valid_from.desc()).limit(1)
    r = session.execute(q).scalar_one_or_none()
    if r is None:
        logger.error(f"Tax rate for {tax} not found on {on_date}")
        raise ValueError(f"Tax rate for {tax} not found on {on_date}")
    return Decimal(r)

def compute_p_and_l(session: Session, start: date, end: date) -> pd.DataFrame:
    q = select(JournalLine.debit, JournalLine.credit, Account.code, Account.name, Account.type
        ).join(JournalLine.account).join(JournalLine.entry
        ).where(_period_filter(start, end), Account.type.in_(["income", "expense"]))
    rows = session.execute(q).all()
    
    if not rows:
        return pd.DataFrame(columns=["account_code","account_name","type","amount"])
    
    df = pd.DataFrame(rows, columns=["debit","credit","account_code","account_name","type"])
    
    def signed_amount(row):
        if row["type"] == "income":
            return Decimal(row["credit"]) - Decimal(row["debit"])
        return Decimal(row["debit"]) - Decimal(row["credit"])
    
    df["amount"] = df.apply(signed_amount, axis=1)
    return df.groupby(["account_code","account_name","type"], as_index=False)["amount"].sum()

def compute_balance(session: Session, end: date) -> pd.DataFrame:
    q = select(Account.code, Account.name, Account.type, 
               func.sum(JournalLine.debit).label("debit"), 
               func.sum(JournalLine.credit).label("credit")
        ).join(JournalLine.account).join(JournalLine.entry
        ).where(JournalEntry.entry_date <= end
        ).group_by(Account.code, Account.name, Account.type)
    rows = session.execute(q).all()
    
    if not rows:
        return pd.DataFrame(columns=["account_code","account_name","type","balance"])
    
    df = pd.DataFrame(rows, columns=["account_code","account_name","type","debit","credit"])
    
    def balance_row(row):
        t = row["type"]
        debit = Decimal(row["debit"] or 0)
        credit = Decimal(row["credit"] or 0)
        if t in ("asset","expense","vat_input"):
            return debit - credit
        return credit - debit
    
    df["balance"] = df.apply(balance_row, axis=1)
    return df[["account_code","account_name","type","balance"]]

def compute_vat(session: Session, start: date, end: date) -> dict:
    q = select(VatInvoice.kind, VatInvoice.vat_rate, func.sum(VatInvoice.vat_amount)
        ).where(VatInvoice.inv_date >= start, VatInvoice.inv_date <= end
        ).group_by(VatInvoice.kind, VatInvoice.vat_rate)
    rows = session.execute(q).all()
    
    res = {"by_rate": [], "output_vat": Decimal("0.00"), "input_vat": Decimal("0.00")}
    for kind, rate, sum_vat in rows:
        amt = Decimal(sum_vat or 0)
        res["by_rate"].append({"kind": kind, "rate": Decimal(rate), "vat": amt})
        if kind == "sale":
            res["output_vat"] += amt
        else:
            res["input_vat"] += amt
    
    res["vat_payable"] = (res["output_vat"] - res["input_vat"]).quantize(Decimal("0.01"))
    return res

def compute_profit_tax(session: Session, start: date, end: date) -> dict:
    pnl = compute_p_and_l(session, start, end)
    total_income = pnl.loc[pnl["type"]=="income", "amount"].sum() if not pnl.empty else Decimal("0.00")
    total_expense = pnl.loc[pnl["type"]=="expense", "amount"].sum() if not pnl.empty else Decimal("0.00")
    
    profit = (Decimal(total_income) - Decimal(total_expense))
    rate = _get_tax_rate(session, "PROFIT", end)
    tax = (profit * rate).quantize(Decimal("0.01")) if profit > 0 else Decimal("0.00")
    
    return {
        "profit_before_tax": profit.quantize(Decimal("0.01")),
        "rate": rate,
        "tax_accrued": tax
    }

def compute_ndfl(session: Session, start: date, end: date) -> dict:
    rate = _get_tax_rate(session, "NDFL", end)
    q = select(func.sum(PayrollItem.gross_income), func.sum(PayrollItem.ndfl_withheld)
        ).where(PayrollItem.pay_date >= start, PayrollItem.pay_date <= end)
    gross, withheld = session.execute(q).one()
    gross = Decimal(gross or 0)
    withheld = Decimal(withheld or 0)
    
    accrued = (gross * rate).quantize(Decimal("0.01"))
    payable = (accrued - withheld).quantize(Decimal("0.01"))
    
    return {
        "gross_income": gross,
        "rate": rate,
        "ndfl_accrued": accrued,
        "ndfl_withheld": withheld,
        "ndfl_payable": max(payable, Decimal("0.00"))
    }