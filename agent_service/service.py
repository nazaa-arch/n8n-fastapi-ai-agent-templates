"""Zero-dependency HTTP webhook & RAG agent service compatible with n8n HTTP Request nodes."""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Optional, Tuple, Type

from .rag import BM25Retriever, DEFAULT_ID_ADMIN_DOCS


AMOUNT_RE = re.compile(r"(?:rp\.?\s*)([\d.,]+)", re.IGNORECASE)


def handle_triage(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Classify Indonesian administrative / invoice webhook payload into structured routing."""
    subject = str(payload.get("subject", ""))
    body = str(payload.get("body", ""))
    text = f"{subject} {body}".lower()

    amount = 0
    if "amount_idr" in payload:
        try:
            amount = int(payload["amount_idr"])
        except (TypeError, ValueError):
            amount = 0
    else:
        match = AMOUNT_RE.search(text)
        if match:
            digits = re.sub(r"[^\d]", "", match.group(1))
            if digits:
                amount = int(digits)

    if any(k in text for k in ("invoice", "faktur", "tagihan", "pembayaran")):
        category = "finance_invoice"
        approver = "direktur_keuangan" if amount > 10_000_000 else "manajer_operasional"
        priority = "high" if amount > 10_000_000 else "normal"
    elif any(k in text for k in ("cuti", "reimbursement", "lembur", "hr")):
        category = "hr_request"
        approver = "hr_manager"
        priority = "normal"
    elif any(k in text for k in ("instansi", "pemerintah", "pajak", "dinas", "resmi")):
        category = "official_correspondence"
        approver = "sekretaris_perusahaan"
        priority = "high"
    else:
        category = "general_admin"
        approver = "admin_ops"
        priority = "low"

    return {
        "status": "triaged",
        "category": category,
        "priority": priority,
        "approver": approver,
        "detected_amount_idr": amount,
        "requires_tax_invoice": category == "finance_invoice" and amount > 10_000_000,
    }


def handle_digest(payload: Dict[str, Any]) -> Dict[str, Any]:
    items = payload.get("items") or []
    channel = str(payload.get("channel", "ops-id"))
    high_count = sum(1 for item in items if isinstance(item, dict) and item.get("priority") == "high")
    return {
        "channel": channel,
        "total_items": len(items),
        "high_priority_count": high_count,
        "summary": f"Ringkasan Harian ({channel}): {len(items)} item, {high_count} prioritas tinggi.",
    }


def make_agent_handler(retriever: BM25Retriever) -> Type[BaseHTTPRequestHandler]:
    class AgentWebhookHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Dict[str, Any]) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send_json(200, {"status": "ok", "docs_indexed": len(retriever.documents)})
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return

            if self.path == "/webhook/triage":
                self._send_json(200, handle_triage(payload))
            elif self.path == "/webhook/rag":
                query = str(payload.get("query", ""))
                top_k = int(payload.get("top_k", 3))
                hits = retriever.search(query, top_k=top_k)
                self._send_json(
                    200,
                    {
                        "query": query,
                        "matches": [
                            {
                                "doc_id": doc.doc_id,
                                "title": doc.title,
                                "category": doc.category,
                                "score": score,
                                "excerpt": doc.content,
                            }
                            for doc, score in hits
                        ],
                    },
                )
            elif self.path == "/webhook/digest":
                self._send_json(200, handle_digest(payload))
            else:
                self._send_json(404, {"error": "unknown_webhook"})

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    return AgentWebhookHandler


def create_agent_server(
    host: str = "127.0.0.1",
    port: int = 8090,
    retriever: Optional[BM25Retriever] = None,
) -> Tuple[HTTPServer, BM25Retriever]:
    active_retriever = retriever or BM25Retriever(DEFAULT_ID_ADMIN_DOCS)
    server = HTTPServer((host, port), make_agent_handler(active_retriever))
    return server, active_retriever
