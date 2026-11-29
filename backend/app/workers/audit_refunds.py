from __future__ import annotations

from typing import Any

from app.models.audit import AuditTask
from app.models.wallet import TokenTransaction, TokenWallet
from app.services.audit_coverage import WEB_UNAVAILABLE_MARK


def _refund_audit_debit(db: Any, task: Any, note: str) -> None:
    if not task.user_id:
        return
    db.query(AuditTask).filter(AuditTask.id == task.id).with_for_update().first()
    wallet = db.query(TokenWallet).filter(TokenWallet.user_id == task.user_id).with_for_update().first()
    if not wallet:
        return
    debit = db.query(TokenTransaction).filter(
        TokenTransaction.reference_id == task.id, TokenTransaction.transaction_type == "DEBIT_AUDIT"
    ).first()
    already = db.query(TokenTransaction).filter(
        TokenTransaction.reference_id == task.id, TokenTransaction.transaction_type == "CREDIT_REFUND"
    ).first()
    if debit and not already:
        wallet.balance += abs(debit.amount)
        db.add(TokenTransaction(
            wallet_id=wallet.id, transaction_type="CREDIT_REFUND", amount=abs(debit.amount),
            balance_after=wallet.balance, reference_id=task.id, note=note,
        ))


def handle_web_scan_refund(db: Any, task: AuditTask, result: Any, logger: Any) -> None:
    """Pemindaian web gagal: kembalikan seluruh biaya audit dan tandai hasil sebagai tidak lengkap."""
    if task.audit_depth != "FULL" or getattr(result, "web_scan_available", True) or not task.user_id:
        return
    try:
        wallet = db.query(TokenWallet).filter(TokenWallet.user_id == task.user_id).with_for_update().first()
        if not wallet:
            return
        already = db.query(TokenTransaction).filter(
            TokenTransaction.reference_id == task.id,
            TokenTransaction.transaction_type.in_(["CREDIT_REFUND", "REFUND"]),
        ).first()
        if not already:
            debit = db.query(TokenTransaction).filter(
                TokenTransaction.reference_id == task.id, TokenTransaction.transaction_type == "DEBIT_AUDIT"
            ).first()
            if not debit:
                logger.warning("Task %s: DEBIT_AUDIT tidak ditemukan; refund web scan dilewati.", task.id)
            else:
                amount = abs(debit.amount)
                wallet.balance += amount
                db.add(TokenTransaction(
                    wallet_id=wallet.id, transaction_type="CREDIT_REFUND", amount=amount,
                    balance_after=wallet.balance, reference_id=task.id,
                    note=f"Pengembalian {amount} token: pemindaian web tidak tersedia",
                ))
                logger.info("Task %s: %s token refunded because web scan was unavailable.", task.id, amount)
        note = getattr(result, "web_scan_note", None) or "Pemindaian web tidak tersedia"
        task.error_message = f"{WEB_UNAVAILABLE_MARK} {note}"
    except Exception as ref_err:  # noqa: BLE001
        logger.warning("Gagal memproses refund pemindaian web: %s", ref_err)
