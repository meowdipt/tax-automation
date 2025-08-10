from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Literal
from sqlalchemy import String, Integer, Date, DateTime, Numeric, ForeignKey, Enum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

class Account(Base):
    __tablename__ = "accounts"
    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    type: Mapped[Literal["asset","liability","equity","income","expense","vat_output","vat_input"]] = \
        mapped_column(String(20), index=True)

class JournalEntry(Base):
    __tablename__ = "journal_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    lines: Mapped[list["JournalLine"]] = relationship(back_populates="entry", cascade="all, delete-orphan")

class JournalLine(Base):
    __tablename__ = "journal_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("journal_entries.id", ondelete="CASCADE"), index=True)
    account_code: Mapped[str] = mapped_column(ForeignKey("accounts.code", ondelete="RESTRICT"), index=True)
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    entry: Mapped[JournalEntry] = relationship(back_populates="lines")
    account: Mapped[Account] = relationship()

Index("idx_jl_account_date", JournalLine.account_code, JournalLine.entry_id)

class TaxRate(Base):
    __tablename__ = "tax_rates"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tax: Mapped[Literal["VAT","PROFIT","NDFL"]] = mapped_column(String(10), index=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(6, 3))
    valid_from: Mapped[date] = mapped_column(Date, index=True)
    valid_to: Mapped[Optional[date]] = mapped_column(Date, index=True)

    __table_args__ = (Index("idx_tax_rates_tax_valid", "tax", "valid_from", "valid_to"),)

class VatInvoice(Base):
    __tablename__ = "vat_invoices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    inv_date: Mapped[date] = mapped_column(Date, index=True)
    kind: Mapped[Literal["sale","purchase"]] = mapped_column(String(10), index=True)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    vat_rate: Mapped[Decimal] = mapped_column(Numeric(6, 3))
    vat_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class PayrollItem(Base):
    __tablename__ = "payroll_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pay_date: Mapped[date] = mapped_column(Date, index=True)
    employee_id: Mapped[int] = mapped_column(Integer, index=True)
    employee_name: Mapped[str] = mapped_column(String(100))
    gross_income: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    ndfl_withheld: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)