import React, { useState } from "react";
import { TraceDetail, TraceStep } from "../types";

interface Props {
  trace: TraceDetail;
}

export function TracePanel({ trace }: Props) {
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <span style={styles.title}>Execution Trace</span>
        <span style={styles.meta}>{trace.steps.length} steps · {trace.traceId}</span>
      </div>

      <div style={styles.timeline}>
        {trace.steps.map((step) => (
          <StepRow
            key={step.stepId}
            step={step}
            expanded={expanded === step.stepId}
            onToggle={() => setExpanded(expanded === step.stepId ? null : step.stepId)}
          />
        ))}
      </div>
    </div>
  );
}

function StepRow({ step, expanded, onToggle }: { step: TraceStep; expanded: boolean; onToggle: () => void }) {
  const isOk = step.status === "success";

  return (
    <div style={styles.stepWrapper}>
      {/* Connector line */}
      <div style={styles.lineCol}>
        <div style={{ ...styles.dot, background: isOk ? "#22c55e" : "#ef4444" }} />
        <div style={styles.line} />
      </div>

      <div style={styles.stepContent}>
        {/* Header row — always visible */}
        <button style={styles.stepHeader} onClick={onToggle}>
          <span style={styles.stepName}>{step.toolName}</span>
          <span style={styles.stepId}>{step.stepId}</span>
          <span style={{ ...styles.statusBadge, color: isOk ? "#16a34a" : "#dc2626", background: isOk ? "#f0fdf4" : "#fef2f2" }}>
            {isOk ? "success" : "error"}
          </span>
          <span style={styles.duration}>{step.durationMs}ms</span>
          <span style={styles.chevron}>{expanded ? "▲" : "▼"}</span>
        </button>

        {/* Expandable detail */}
        {expanded && (
          <div style={styles.detail}>
            {step.error && (
              <div style={styles.errorBanner}>{step.error}</div>
            )}
            <div style={styles.ioGrid}>
              <Block label="Input" data={step.input} />
              {step.output && <Block label="Output" data={step.output} />}
            </div>
            <div style={styles.timestamp}>
              Started: {new Date(step.startedAt).toLocaleTimeString()}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function Block({ label, data }: { label: string; data: unknown }) {
  return (
    <div style={{ flex: 1, minWidth: 0 }}>
      <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", marginBottom: 6 }}>{label}</div>
      <pre style={{ margin: 0, fontSize: 12, background: "#f4f4f8", padding: "8px 10px", borderRadius: 6, overflowX: "auto", whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  card: { background: "#fff", borderRadius: 12, padding: "20px 24px", boxShadow: "0 1px 4px rgba(0,0,0,0.1)" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 },
  title: { fontWeight: 700, fontSize: 15, color: "#1a1a2e" },
  meta: { fontSize: 12, color: "#aaa", fontFamily: "monospace" },
  timeline: { display: "flex", flexDirection: "column" },
  stepWrapper: { display: "flex", gap: 12, position: "relative" },
  lineCol: { display: "flex", flexDirection: "column", alignItems: "center", width: 16, flexShrink: 0 },
  dot: { width: 12, height: 12, borderRadius: "50%", marginTop: 12, flexShrink: 0 },
  line: { flex: 1, width: 2, background: "#e5e7eb", marginTop: 2 },
  stepContent: { flex: 1, marginBottom: 8 },
  stepHeader: {
    display: "flex", alignItems: "center", gap: 10, width: "100%",
    background: "#f9fafb", border: "1px solid #e5e7eb", borderRadius: 8,
    padding: "8px 12px", cursor: "pointer", textAlign: "left", fontSize: 13,
  },
  stepName: { fontWeight: 600, color: "#1a1a2e", flex: 1 },
  stepId: { color: "#aaa", fontSize: 11, fontFamily: "monospace" },
  statusBadge: { padding: "2px 8px", borderRadius: 20, fontSize: 11, fontWeight: 600 },
  duration: { color: "#888", fontSize: 12 },
  chevron: { color: "#888", fontSize: 10 },
  detail: { background: "#fafafa", border: "1px solid #e5e7eb", borderTop: "none", borderRadius: "0 0 8px 8px", padding: "12px 14px" },
  errorBanner: { background: "#fef2f2", color: "#dc2626", padding: "8px 12px", borderRadius: 6, marginBottom: 10, fontSize: 13 },
  ioGrid: { display: "flex", gap: 16, flexWrap: "wrap" },
  timestamp: { marginTop: 10, fontSize: 11, color: "#aaa" },
};
