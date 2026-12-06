import json
import threading
import unittest
from pathlib import Path
from urllib import request

from agent_service import (
    BM25Retriever,
    create_agent_server,
    handle_digest,
    handle_triage,
    validate_n8n_template,
)
from agent_service.rag import DEFAULT_ID_ADMIN_DOCS


TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


class TestN8nAgentTemplates(unittest.TestCase):
    def test_all_n8n_templates_are_valid(self) -> None:
        files = sorted(TEMPLATES_DIR.glob("*.json"))
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            errors = validate_n8n_template(data)
            self.assertEqual(errors, [], f"Template {path.name} failed validation: {errors}")

    def test_validator_catches_broken_connection(self) -> None:
        broken = {
            "name": "Broken Flow",
            "nodes": [{"id": "1", "name": "Start", "type": "n8n-nodes-base.webhook", "position": [0, 0]}],
            "connections": {"Start": {"main": [[{"node": "MissingNode", "type": "main", "index": 0}]]}},
        }
        errs = validate_n8n_template(broken)
        self.assertTrue(any("MissingNode" in e for e in errs))

    def test_bm25_rag_lookup_indonesian_sop(self) -> None:
        retriever = BM25Retriever(DEFAULT_ID_ADMIN_DOCS)
        hits = retriever.search("persetujuan invoice vendor faktur pajak", top_k=2)
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0][0].doc_id, "SOP-FIN-01")

    def test_triage_high_value_invoice(self) -> None:
        res = handle_triage({
            "subject": "Tagihan Invoice Vendor Cloud",
            "body": "Mohon proses pembayaran sebesar Rp 25.000.000",
        })
        self.assertEqual(res["category"], "finance_invoice")
        self.assertEqual(res["approver"], "direktur_keuangan")
        self.assertTrue(res["requires_tax_invoice"])
        self.assertEqual(res["detected_amount_idr"], 25000000)

    def test_digest_summary(self) -> None:
        res = handle_digest({"channel": "ops-id", "items": [{"priority": "high"}, {"priority": "normal"}]})
        self.assertEqual(res["total_items"], 2)
        self.assertEqual(res["high_priority_count"], 1)

    def test_http_webhook_service_end_to_end(self) -> None:
        server, _ = create_agent_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            rag_req = request.Request(
                f"http://127.0.0.1:{port}/webhook/rag",
                data=json.dumps({"query": "cuti tahunan reimbursement", "top_k": 1}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(rag_req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["matches"][0]["doc_id"], "SOP-HR-02")

            triage_req = request.Request(
                f"http://127.0.0.1:{port}/webhook/triage",
                data=json.dumps({"subject": "Surat Resmi Dinas Pajak", "body": "Undangan klarifikasi"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(triage_req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["category"], "official_correspondence")
                self.assertEqual(data["priority"], "high")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
