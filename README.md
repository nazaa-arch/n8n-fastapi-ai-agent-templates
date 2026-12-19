# n8n + FastAPI AI Agent Workflow Templates

[![CI](https://github.com/nazaa-arch/n8n-fastapi-ai-agent-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/n8n-fastapi-ai-agent-templates/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Koleksi template workflow **n8n** siap impor (`templates/`), layanan webhook & RAG agent berbasis **Python (stdlib-only)** yang kompatibel dengan pola FastAPI/n8n HTTP Request, serta klien **TypeScript** (`src/webhookClient.ts`) untuk otomasi administrasi Indonesia.

## Fitur Utama / Key Features

- **3 Template Workflow n8n Siap Impor**:
  - `templates/invoice_admin_triage.json` — Triage invoice vendor & surat dinas otomatis.
  - `templates/rag_qa_webhook.json` — Webhook tanya-jawab SOP berbasis RAG.
  - `templates/daily_digest.json` — Jadwal ringkasan operasional harian (08:00 WIB).
- **BM25 RAG Retriever (`agent_service/rag.py`)**: Pencarian dokumen SOP Bahasa Indonesia tanpa dependensi eksternal.
- **Template JSON Validator CLI (`agent_service/validator.py`)**: Memvalidasi struktur node dan koneksi JSON workflow n8n sebelum diimpor.
- **TypeScript Typed Webhook Client (`src/webhookClient.ts`)**: Interface TypeScript lengkap untuk integrasi frontend/backend.

## Penggunaan / Usage

### Validasi Template n8n
```bash
python -m agent_service.validator templates/
```

### Unit Tests
```bash
python -m unittest discover -s tests -v
```

## Lisensi
MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah
