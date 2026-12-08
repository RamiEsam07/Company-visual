from __future__ import annotations
import json
from typing import Any
from sqlalchemy.orm import Session
from fastapi import HTTPException

from modules.ai.providers import NemotronProvider, AIProviderError
from modules.ai.tools import issue_invoice_from_purchase_order, transition_purchase_order
from modules.erp.services import purchase_order_service
from modules.rbac import AgentContext


SYSTEM_PROMPT = """أنت وكيل ERP داخل ZEROONE. لا تنفذ إلا أداة واحدة من الأدوات المعروضة.
لا تخمن أرقاماً أو شركات. استخدم purchase_order_id الذي يذكره المستخدم فقط.
إصدار الفاتورة مسموح فقط لأمر شراء بحالة received. لا تنفذ أي SQL ولا تطلب أسراراً.
إذا كان الطلب غير واضح استخدم get_purchase_order أولاً. أعد سبباً مختصراً بالعربية."""


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_purchase_order",
            "description": "قراءة حالة أمر شراء داخل شركة المستخدم فقط",
            "parameters": {"type": "object", "properties": {"purchase_order_id": {"type": "integer"}}, "required": ["purchase_order_id"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transition_purchase_order",
            "description": "نقل أمر شراء إلى حالة مسموحة مثل confirmed أو received أو cancelled",
            "parameters": {"type": "object", "properties": {"purchase_order_id": {"type": "integer"}, "new_status": {"type": "string", "enum": ["confirmed", "received", "cancelled"]}}, "required": ["purchase_order_id", "new_status"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_invoice_from_purchase_order",
            "description": "إنشاء فاتورة من أمر شراء مستلم داخل شركة المستخدم",
            "parameters": {"type": "object", "properties": {"purchase_order_id": {"type": "integer"}}, "required": ["purchase_order_id"]},
        },
    },
]


class ERPOrchestrator:
    def __init__(self, provider: Any | None = None):
        self.provider = provider or NemotronProvider()

    def _read_po(self, db: Session, po_id: int, context: AgentContext) -> dict[str, Any]:
        po = purchase_order_service.get_purchase_order(db, po_id, context.company_id)
        if not po:
            raise HTTPException(status_code=404, detail="purchase_order_not_found")
        return {"id": po.id, "order_number": po.order_number, "status": po.status.value,
                "supplier_id": po.supplier_id, "total_amount": po.total_amount}

    def _execute_tool(self, db: Session, name: str, args: dict[str, Any], context: AgentContext):
        if name == "get_purchase_order":
            return self._read_po(db, int(args["purchase_order_id"]), context)
        if name == "transition_purchase_order":
            result = transition_purchase_order(db, po_id=int(args["purchase_order_id"]),
                                               new_status=str(args["new_status"]), context=context)
            return {"id": result.id, "status": result.status.value, "action": "transitioned"}
        if name == "create_invoice_from_purchase_order":
            invoice = issue_invoice_from_purchase_order(db, po_id=int(args["purchase_order_id"]), context=context)
            return {"id": invoice.id, "invoice_number": invoice.invoice_number,
                    "status": invoice.status.value, "amount": str(invoice.amount), "action": "created"}
        raise HTTPException(status_code=400, detail="tool_not_allowed")

    def run(self, db: Session, *, user_prompt: str, context: AgentContext) -> dict[str, Any]:
        try:
            response = self.provider.decide(system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt, tools=TOOL_DEFINITIONS)
        except AIProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        message = response.choices[0].message
        calls = getattr(message, "tool_calls", None) or []
        if len(calls) != 1:
            raise HTTPException(status_code=422, detail="nemotron_must_select_exactly_one_tool")
        call = calls[0]
        name = call.function.name
        try:
            args = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=422, detail="nemotron_returned_invalid_tool_arguments") from exc
        result = self._execute_tool(db, name, args, context)
        summary = None
        if name != "get_purchase_order":
            try:
                final = self.provider.summarize_tool_result(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    tool_name=name,
                    result=result,
                )
                summary = final.choices[0].message.content
            except AIProviderError:
                summary = None
        return {"provider": "nemotron", "model": getattr(self.provider.config, "model", "mock"),
                "tool": name, "arguments": args, "result": result, "summary": summary}


orchestrator = ERPOrchestrator()
