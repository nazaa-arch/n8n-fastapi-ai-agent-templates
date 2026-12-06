"""Zero-dependency BM25-style retriever for Indonesian/English SOP RAG lookup."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple


TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    content: str
    category: str = "sop"


class BM25Retriever:
    """Lightweight BM25 lexical retriever over in-memory knowledge documents."""

    def __init__(self, documents: List[Document], k1: float = 1.5, b: float = 0.75) -> None:
        self.documents = list(documents)
        self.k1 = k1
        self.b = b
        self._doc_tokens: List[List[str]] = [tokenize(f"{d.title} {d.content}") for d in self.documents]
        self._doc_freqs: List[Counter[str]] = [Counter(toks) for toks in self._doc_tokens]
        self._avgdl = (
            sum(len(t) for t in self._doc_tokens) / len(self._doc_tokens)
            if self._doc_tokens
            else 1.0
        )
        self._df: Counter[str] = Counter()
        for freq in self._doc_freqs:
            for term in freq:
                self._df[term] += 1

    def search(self, query: str, top_k: int = 3) -> List[Tuple[Document, float]]:
        q_terms = tokenize(query)
        if not q_terms or not self.documents:
            return []

        n_docs = len(self.documents)
        scored: List[Tuple[Document, float]] = []
        for idx, doc in enumerate(self.documents):
            freq = self._doc_freqs[idx]
            dl = len(self._doc_tokens[idx])
            score = 0.0
            for term in q_terms:
                if term not in freq:
                    continue
                df = self._df[term]
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                tf = freq[term]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self._avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            if score > 0:
                scored.append((doc, round(score, 4)))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]


DEFAULT_ID_ADMIN_DOCS: List[Document] = [
    Document(
        doc_id="SOP-FIN-01",
        title="Prosedur Persetujuan Invoice Vendor",
        content=(
            "Invoice vendor di bawah Rp 10.000.000 disetujui oleh Manajer Operasional dalam 2 hari kerja. "
            "Invoice di atas Rp 10.000.000 memerlukan persetujuan Direktur Keuangan dan lampiran Faktur Pajak serta NPWP."
        ),
        category="finance",
    ),
    Document(
        doc_id="SOP-HR-02",
        title="Pengajuan Cuti Tahunan dan Reimbursement",
        content=(
            "Karyawan mengajukan cuti tahunan minimal 5 hari kerja sebelumnya melalui formulir HR. "
            "Klaim reimbursement wajib melampirkan struk asli dan diajukan maksimal tanggal 25 setiap bulan."
        ),
        category="hr",
    ),
    Document(
        doc_id="SOP-ADM-03",
        title="Penomoran Surat Resmi dan Disposisi",
        content=(
            "Surat keluar resmi menggunakan format Nomor/Divisi/Bulan-Romawi/Tahun. "
            "Surat masuk dari instansi pemerintah diberi prioritas tinggi dan didisposisikan dalam 24 jam."
        ),
        category="admin",
    ),
]
