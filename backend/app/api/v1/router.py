from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.admin_extra import router as admin_extra_router
from app.api.v1.audits import router as audits_router
from app.api.v1.auth import router as auth_router
from app.api.v1.auth_email_verify import router as auth_email_verify_router
from app.api.v1.billing import router as billing_router
from app.api.v1.chat import router as chat_router
from app.api.v1.chat_batch import router as chat_batch_router
from app.api.v1.chat_messages import router as chat_messages_router
from app.api.v1.chat_paraphrase import router as chat_paraphrase_router
from app.api.v1.chat_sessions import router as chat_sessions_router
from app.api.v1.documents import router as documents_router
from app.api.v1.reports import router as reports_router
from app.api.v1.source_preview import router as source_preview_router
from app.api.v1.verify_invoice import router as verify_invoice_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(auth_email_verify_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(audits_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(source_preview_router)
api_v1_router.include_router(billing_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(admin_extra_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(chat_paraphrase_router)
api_v1_router.include_router(chat_messages_router)
api_v1_router.include_router(chat_batch_router)
api_v1_router.include_router(chat_sessions_router)
api_v1_router.include_router(verify_invoice_router)
