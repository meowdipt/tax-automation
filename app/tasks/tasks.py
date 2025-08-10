from datetime import date
from celery import shared_task
import logging
from app.db import get_db
from app.config import settings
from app.calculations import compute_balance, compute_p_and_l, compute_vat, compute_profit_tax, compute_ndfl
from app.reports import save_excel_report, save_pdf_summary
from app.signer import sign_file_pycrypto

logger = logging.getLogger("celery_tasks")

@shared_task
def generate_period_reports(start: str, end: str) -> dict:
    logger.info(f"Starting report generation for {start} to {end}")
    start_d = date.fromisoformat(start)
    end_d = date.fromisoformat(end)
    
    db = next(get_db())
    try:
        balance_df = compute_balance(db, end_d)
        pnl_df = compute_p_and_l(db, start_d, end_d)
        vat = compute_vat(db, start_d, end_d)
        profit_tax = compute_profit_tax(db, start_d, end_d)
        ndfl = compute_ndfl(db, start_d, end_d)

        xlsx_path = save_excel_report((start_d, end_d), balance_df, pnl_df, vat, profit_tax, ndfl)
        pdf_path = save_pdf_summary((start_d, end_d), vat, profit_tax, ndfl)

        sig_paths = []
        if settings.SIGN_WITH == "pycryptodome":
            try:
                sig_paths.append(sign_file_pycrypto(xlsx_path))
                sig_paths.append(sign_file_pycrypto(pdf_path))
            except Exception as e:
                logger.error(f"Signing failed: {e}")
                sig_paths.append(f"sign_error: {e}")

        return {
            "excel": xlsx_path,
            "pdf": pdf_path,
            "signatures": sig_paths
        }
    finally:
        db.close()