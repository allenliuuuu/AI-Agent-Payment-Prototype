import React, { useState } from "react";
import { AgentRunResult, TraceDetail, TraceStep } from "../types";

interface Props {
  result: AgentRunResult;
  trace: TraceDetail | null;
}

const TOOL_META: Record<string, { icon: string; label: string; accent: string }> = {
  invoice_lookup: { icon: "🧾", label: "Invoice Lookup", accent: "#4f46e5" },
  po_lookup:      { icon: "📋", label: "PO Lookup",      accent: "#0891b2" },
  policy_lookup:  { icon: "📜", label: "Policy Lookup",  accent: "#d97706" },
  draft_email:    { icon: "✉️",  label: "Draft Email",    accent: "#16a34a" },
};

// ── Pill row summary inside each step node ────────────────────────────────
function extractKeyInfo(toolName: string, output: Record<string, unknown> | null): string[] {
  if (!output) return [];
  switch (toolName) {
    case "invoice_lookup":
      return [
        `${output.invoiceId} · ${output.vendor}`,
        `${output.amount} ${output.currency} · ${String(output.status).replace(/_/g, " ")}`,
        output.blockReason ? `Block: ${String(output.blockReason).replace(/_/g, " ")}` : "",
      ].filter(Boolean);
    case "po_lookup":
      return [
        `${output.poId} · ${output.status}`,
        `Approved: ${output.amount} ${output.currency}`,
        `Owner: ${output.owner}`,
      ].filter(Boolean);
    case "policy_lookup":
      return [output.recommendedAction ? String(output.recommendedAction) : ""].filter(Boolean);
    case "draft_email":
      return [`To: ${output.to}`, `Subject: ${output.subject}`];
    default:
      return [];
  }
}

// ── Step node in the flowchart ────────────────────────────────────────────
function StepNode({ step }: { step: TraceStep }) {
  const [open, setOpen] = useState(false);
  const meta = TOOL_META[step.toolName] ?? { icon: "🔧", label: step.toolName, accent: "#888" };
  const isOk = step.status === "success";
  const keyInfo = extractKeyInfo(step.toolName, step.output);

  return (
    <div style={styles.nodeWrapper}>
      <div style={{ ...styles.node, borderLeft: `4px solid ${meta.accent}` }} onClick={() => setOpen(!open)}>
        <div style={styles.nodeTop}>
          <span style={styles.nodeIcon}>{meta.icon}</span>
          <span style={{ ...styles.nodeLabel, color: meta.accent }}>{meta.label}</span>
          <span style={{ ...styles.badge, background: isOk ? "#f0fdf4" : "#fef2f2", color: isOk ? "#16a34a" : "#dc2626" }}>
            {isOk ? "✓" : "✗"} {isOk ? "success" : "error"}
          </span>
          <span style={styles.duration}>{step.durationMs}ms</span>
          <span style={styles.chevron}>{open ? "▲" : "▼"}</span>
        </div>
        {keyInfo.length > 0 && (
          <div style={styles.pillRow}>
            {keyInfo.map((info, i) => <span key={i} style={styles.pill}>{info}</span>)}
          </div>
        )}
        {step.error && <div style={styles.errorBanner}>{step.error}</div>}
        {open && (
          <div style={styles.ioGrid}>
            <IOBlock label="Input"  data={step.input} />
            {step.output && <IOBlock label="Output" data={step.output} />}
          </div>
        )}
      </div>
      <div style={styles.arrow}>↓</div>
    </div>
  );
}

function IOBlock({ label, data }: { label: string; data: unknown }) {
  return (
    <div style={{ flex: 1, minWidth: 0 }}>
      <div style={{ fontSize: 10, fontWeight: 700, color: "#888", textTransform: "uppercase", marginBottom: 4 }}>{label}</div>
      <pre style={{ margin: 0, fontSize: 11, background: "#f4f4f8", padding: "6px 8px", borderRadius: 6, overflowX: "auto", whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </div>
  );
}

// ── Structured final answer ───────────────────────────────────────────────
function field(label: string, value: React.ReactNode, highlight?: boolean) {
  return (
    <div style={styles.field} key={label}>
      <span style={styles.fieldLabel}>{label}</span>
      <span style={{ ...styles.fieldValue, ...(highlight ? styles.fieldHighlight : {}) }}>{value}</span>
    </div>
  );
}

function statusColor(status: string): string {
  if (status === "paid") return "#16a34a";
  if (status === "blocked") return "#dc2626";
  if (status.includes("pending")) return "#d97706";
  return "#475569";
}

function StructuredAnswer({ steps, isError, errorMsg }: {
  steps: TraceStep[];
  isError: boolean;
  errorMsg?: string;
}) {
  if (isError) {
    return (
      <div style={{ ...styles.section, borderLeft: "4px solid #ef4444" }}>
        <div style={styles.sectionTitle}>🚫 Error</div>
        <p style={{ margin: 0, fontSize: 13, color: "#dc2626" }}>{errorMsg}</p>
      </div>
    );
  }

  const byTool = Object.fromEntries(
    steps.filter(s => s.status === "success" && s.output).map(s => [s.toolName, s.output!])
  );

  const inv    = byTool["invoice_lookup"];
  const po     = byTool["po_lookup"];
  const policy = byTool["policy_lookup"];
  const email  = byTool["draft_email"];

  const status  = inv ? String(inv.status).replace(/_/g, " ") : "";
  const isPaid  = inv?.status === "paid";

  return (
    <div style={styles.answerGrid}>

      {/* Invoice */}
      {inv && (
        <div style={{ ...styles.section, borderLeft: "4px solid #4f46e5" }}>
          <div style={styles.sectionTitle}>🧾 Invoice</div>
          {field("ID",       String(inv.invoiceId))}
          {field("Vendor",   String(inv.vendor))}
          {field("Amount",   `${inv.amount} ${inv.currency}`)}
          {field("Status",   <span style={{ color: statusColor(String(inv.status)), fontWeight: 600 }}>{status}</span>)}
          {!!inv.blockReason && field("Block reason", String(inv.blockReason).replace(/_/g, " "), true)}
        </div>
      )}

      {/* PO */}
      {po && (
        <div style={{ ...styles.section, borderLeft: "4px solid #0891b2" }}>
          <div style={styles.sectionTitle}>📋 Purchase Order</div>
          {field("PO ID",    String(po.poId))}
          {field("Approved", `${po.amount} ${po.currency}`)}
          {field("Owner",    String(po.owner))}
          {field("Status",   String(po.status))}
          {inv && Number(inv.amount) > Number(po.amount) && field(
            "Overage",
            <span style={{ color: "#dc2626", fontWeight: 600 }}>
              {`+${Number(inv.amount) - Number(po.amount)} ${String(inv.currency)}`}
            </span>,
            true
          )}
        </div>
      )}

      {/* Policy */}
      {policy && (
        <div style={{ ...styles.section, borderLeft: "4px solid #d97706" }}>
          <div style={styles.sectionTitle}>📜 Policy</div>
          <p style={{ margin: "0 0 8px", fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
            {String(policy.policy)}
          </p>
          <div style={styles.recommended}>
            <span style={styles.recommendedLabel}>Recommended action</span>
            {String(policy.recommendedAction)}
          </div>
        </div>
      )}

      {/* Email draft */}
      {email && (
        <div style={{ ...styles.section, borderLeft: "4px solid #16a34a" }}>
          <div style={styles.sectionTitle}>✉️ Draft Email</div>
          {field("To",      String(email.to))}
          {field("Subject", String(email.subject))}
          <details style={{ marginTop: 8 }}>
            <summary style={{ fontSize: 12, color: "#6b7280", cursor: "pointer" }}>View body</summary>
            <pre style={{ margin: "8px 0 0", fontSize: 12, whiteSpace: "pre-wrap", color: "#374151", background: "#f9fafb", padding: "8px 10px", borderRadius: 6 }}>
              {String(email.body)}
            </pre>
          </details>
        </div>
      )}

      {/* Paid short-circuit */}
      {isPaid && !po && (
        <div style={{ ...styles.section, borderLeft: "4px solid #22c55e" }}>
          <div style={styles.sectionTitle}>✅ No Action Required</div>
          <p style={{ margin: 0, fontSize: 13, color: "#15803d" }}>
            This invoice has already been paid.
          </p>
        </div>
      )}

    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────
export function AnswerPanel({ result, trace }: Props) {
  const isError = result.status === "error";
  const steps   = trace?.steps ?? [];

  return (
    <div style={styles.card}>
      {/* Header */}
      <div style={styles.header}>
        <div style={styles.headerLeft}>
          <span style={{ ...styles.statusBadge, background: isError ? "#fef2f2" : "#f0fdf4", color: isError ? "#ef4444" : "#16a34a" }}>
            {isError ? "Error" : "Completed"}
          </span>
          {steps.length > 0 && <span style={styles.stepCount}>{steps.length} steps</span>}
        </div>
        <span style={styles.traceId}>Trace: {result.traceId}</span>
      </div>

      {/* Flowchart */}
      {steps.length > 0 && (
        <div style={styles.flow}>
          {/* Start */}
          <div style={styles.startNode}>
            <span style={styles.startIcon}>💬</span>
            <span style={styles.startText}>{trace?.userRequest}</span>
          </div>
          <div style={styles.arrow}>↓</div>

          {steps.map(step => <StepNode key={step.stepId} step={step} />)}

          {/* Structured result */}
          <div style={styles.finalWrapper}>
            <div style={styles.finalHeader}>✅ Result</div>
            <StructuredAnswer
              steps={steps}
              isError={isError}
              errorMsg={result.error?.message}
            />
          </div>
        </div>
      )}

      {/* Fallback when no trace */}
      {steps.length === 0 && (
        <p style={{ margin: 0, fontSize: 14, color: "#374151", lineHeight: 1.7 }}>
          {result.finalAnswer}
        </p>
      )}
    </div>
  );
}

// ── Styles ────────────────────────────────────────────────────────────────
const styles: Record<string, React.CSSProperties> = {
  card: { background: "#fff", borderRadius: 12, padding: "20px 24px", boxShadow: "0 1px 4px rgba(0,0,0,0.1)" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 },
  headerLeft: { display: "flex", alignItems: "center", gap: 10 },
  statusBadge: { padding: "3px 10px", borderRadius: 20, fontSize: 12, fontWeight: 600 },
  stepCount: { fontSize: 12, color: "#888" },
  traceId: { fontSize: 12, color: "#aaa", fontFamily: "monospace" },

  flow: { display: "flex", flexDirection: "column" },
  startNode: { display: "flex", alignItems: "flex-start", gap: 10, background: "#f8faff", border: "1px solid #c7d2fe", borderRadius: 10, padding: "10px 14px" },
  startIcon: { fontSize: 16, flexShrink: 0, marginTop: 1 },
  startText: { fontSize: 13, color: "#3730a3", fontStyle: "italic", lineHeight: 1.5 },
  arrow: { textAlign: "center", fontSize: 18, color: "#d1d5db", margin: "4px 0", userSelect: "none" },

  nodeWrapper: { display: "flex", flexDirection: "column" },
  node: { background: "#fafafa", border: "1px solid #e5e7eb", borderRadius: 10, padding: "12px 14px", cursor: "pointer" },
  nodeTop: { display: "flex", alignItems: "center", gap: 8 },
  nodeIcon: { fontSize: 16, flexShrink: 0 },
  nodeLabel: { fontWeight: 700, fontSize: 13, flex: 1 },
  badge: { padding: "2px 8px", borderRadius: 20, fontSize: 11, fontWeight: 600, flexShrink: 0 },
  duration: { color: "#aaa", fontSize: 11, flexShrink: 0 },
  chevron: { color: "#bbb", fontSize: 10 },
  pillRow: { display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 },
  pill: { fontSize: 11, padding: "2px 9px", background: "#f1f5f9", color: "#475569", borderRadius: 20, border: "1px solid #e2e8f0" },
  errorBanner: { marginTop: 8, background: "#fef2f2", color: "#dc2626", padding: "6px 10px", borderRadius: 6, fontSize: 12 },
  ioGrid: { display: "flex", gap: 12, flexWrap: "wrap", marginTop: 12 },

  finalWrapper: { background: "#f8faff", border: "1px solid #e5e7eb", borderRadius: 10, padding: "14px 16px" },
  finalHeader: { fontWeight: 700, fontSize: 12, color: "#888", textTransform: "uppercase", letterSpacing: 0.8, marginBottom: 12 },

  answerGrid: { display: "flex", flexDirection: "column", gap: 10 },
  section: { background: "#fff", border: "1px solid #e5e7eb", borderRadius: 8, padding: "12px 14px" },
  sectionTitle: { fontWeight: 700, fontSize: 13, color: "#1a1a2e", marginBottom: 10 },

  field: { display: "flex", alignItems: "baseline", gap: 8, padding: "3px 0", borderBottom: "1px solid #f3f4f6" },
  fieldLabel: { fontSize: 11, color: "#9ca3af", width: 110, flexShrink: 0, textTransform: "uppercase", letterSpacing: 0.5 },
  fieldValue: { fontSize: 13, color: "#1a1a2e" },
  fieldHighlight: { background: "#fef3c7", padding: "1px 6px", borderRadius: 4, color: "#92400e" },

  recommended: { fontSize: 13, color: "#374151", background: "#fffbeb", border: "1px solid #fde68a", borderRadius: 6, padding: "8px 10px", lineHeight: 1.5 },
  recommendedLabel: { display: "block", fontSize: 10, fontWeight: 700, color: "#d97706", textTransform: "uppercase", marginBottom: 3 },
};
