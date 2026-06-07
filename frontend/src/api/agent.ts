import { AgentRunResult, TraceDetail } from "../types";

const BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export async function runAgent(userRequest: string): Promise<AgentRunResult> {
  const res = await fetch(`${BASE}/agent/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ userRequest }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json();
}

export async function getTrace(traceId: string): Promise<TraceDetail> {
  const res = await fetch(`${BASE}/agent/traces/${traceId}`);
  if (!res.ok) throw new Error(`Trace not found: ${traceId}`);
  return res.json();
}
