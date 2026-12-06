export interface TriageRequest {
  subject: string;
  body: string;
  amount_idr?: number;
}

export interface TriageResponse {
  status: "triaged";
  category: "finance_invoice" | "hr_request" | "official_correspondence" | "general_admin";
  priority: "low" | "normal" | "high";
  approver: string;
  detected_amount_idr: number;
  requires_tax_invoice: boolean;
}

export interface RagQueryRequest {
  query: string;
  top_k?: number;
}

export interface RagMatch {
  doc_id: string;
  title: string;
  category: string;
  score: number;
  excerpt: string;
}

export interface RagQueryResponse {
  query: string;
  matches: RagMatch[];
}

export class N8nAgentWebhookClient {
  constructor(private readonly baseUrl: string = "http://localhost:8090") {}

  async triageAdminItem(payload: TriageRequest): Promise<TriageResponse> {
    const res = await fetch(`${this.baseUrl}/webhook/triage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Triage webhook failed: ${res.status}`);
    return (await res.json()) as TriageResponse;
  }

  async queryRagSop(payload: RagQueryRequest): Promise<RagQueryResponse> {
    const res = await fetch(`${this.baseUrl}/webhook/rag`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`RAG webhook failed: ${res.status}`);
    return (await res.json()) as RagQueryResponse;
  }
}
