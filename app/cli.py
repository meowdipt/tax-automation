import argparse
from datetime import date
from decimal import Decimal
import logging
from sqlalchemy.orm import Session
from .db import engine, Base, get_db
from .models import Account, JournalEntry, JournalLine, VatInvoice, TaxRate, PayrollItem
from .tasks.tasks import generate_period_reports

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cli")

def init_db():
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized")

def seed_demo():
    with Session(engine) as session:
        accounts = [
            Account(code="50", name="Касса", type="asset"),
            Account(code="51", name="Расчетные счета", type="asset"),
            Account(code="60", name="Расчеты с поставщиками", type="liability"),
            Account(code="62", name="Расчеты с покупателями", type="asset"),
            Account(code="90", name="Продажи", type="income"),
            Account(code="20", name="Основное производство", type="expense"),
        ]
        for a in accounts:
            session.merge(a)

        session.add_all([
            TaxRate(tax="VAT", rate=Decimal("0.20"), valid_from=date(2020,1,1)),
            TaxRate(tax="PROFIT", rate=Decimal("0.20"), valid_from=date(2020,1,1)),
            TaxRate(tax="NDFL", rate=Decimal("0.13"), valid_from=date(2021,1,1)),
        ])

        je1 = JournalEntry(entry_date=date(2025,1,10), description="Продажа товаров")
        je1.lines = [
            JournalLine(account_code="62", debit=Decimal("120000"), credit=0),
            JournalLine(account_code="90", debit=0, credit=Decimal("100000")),
            JournalLine(account_code="68.2", debit=0, credit=Decimal("20000")),
        ]
        
        je2 = JournalEntry(entry_date=date(2025,1,15), description="Закупка материалов")
        je2.lines = [
            JournalLine(account_code="10", debit=Decimal("50000"), credit=0),
            JournalLine(account_code="19", debit=Decimal("10000"), credit=0),
            JournalLine(account_code="60", debit=0, credit=Decimal("60000")),
        ]
        
        session.add_all([je1, je2])
        session.add_all([
            VatInvoice(inv_date=date(2025,1,10), kind="sale",
                       base_amount=Decimal("100000"), vat_rate=Decimal("0.20"), vat_amount=Decimal("20000")),
            VatInvoice(inv_date=date(2025,1,12), kind="purchase",
                       base_amount=Decimal("50000"), vat_rate=Decimal("0.20"), vat_amount=Decimal("10000")),
        ])
        session.add_all([
            PayrollItem(pay_date=date(2025,1,25), employee_id=1, employee_name="Иванов И.И.",
                       gross_income=Decimal("100000"), ndfl_withheld=Decimal("13000"))
        ])
        session.commit()
        logger.info("Demo data seeded")

def close_period(start: str, end: str):
    result = generate_period_reports.delay(start, end)
    logger.info(f"Task started with ID: {result.id}")

def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("init-db")
    subparsers.add_parser("seed-demo")
    close_parser = subparsers.add_parser("close-period")
    close_parser.add_argument("--start", required=True)
    close_parser.add_argument("--end", required=True)
    
    args = parser.parse_args()
    
    if args.command == "init-db":
        init_db()
    elif args.command == "seed-demo":
        seed_demo()
    elif args.command == "close-period":
        close_period(args.start, args.end)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()