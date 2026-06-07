import React, { useState } from "react";

const EXAMPLES = [
  "Please check invoice INV-1001. Why is it not paid yet?",
  "Check invoice INV-1002",
  "What is the status of invoice INV-1003?",
  "Check invoice INV-9999",
];

interface Props {
  onSubmit: (request: string) => void;
  loading: boolean;
}

export function RequestForm({ onSubmit, loading }: Props) {
  const [value, setValue] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (value.trim()) onSubmit(value.trim());
  };

  return (
    <div style={styles.card}>
      <h2 style={styles.title}>Invoice Investigation</h2>
      <p style={styles.subtitle}>
        Ask the agent to investigate an invoice payment status.
      </p>

      <form onSubmit={handleSubmit}>
        <textarea
          style={styles.textarea}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="e.g. Please check invoice INV-1001. Why is it not paid yet?"
          rows={3}
          disabled={loading}
        />
        <button type="submit" style={styles.button} disabled={loading || !value.trim()}>
          {loading ? "Running agent…" : "Run Agent"}
        </button>
      </form>

      <div style={styles.examplesRow}>
        <span style={styles.examplesLabel}>Try: </span>
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            style={styles.chip}
            onClick={() => setValue(ex)}
            disabled={loading}
          >
            {ex.length > 40 ? ex.slice(0, 38) + "…" : ex}
          </button>
        ))}
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  card: {
    background: "#fff",
    borderRadius: 12,
    padding: "24px 28px",
    boxShadow: "0 1px 4px rgba(0,0,0,0.1)",
  },
  title: { margin: "0 0 4px", fontSize: 20, fontWeight: 700, color: "#1a1a2e" },
  subtitle: { margin: "0 0 16px", color: "#666", fontSize: 14 },
  textarea: {
    width: "100%",
    boxSizing: "border-box",
    padding: "10px 12px",
    fontSize: 14,
    border: "1.5px solid #d0d5dd",
    borderRadius: 8,
    resize: "vertical",
    fontFamily: "inherit",
    outline: "none",
  },
  button: {
    marginTop: 12,
    padding: "10px 24px",
    background: "#4f46e5",
    color: "#fff",
    border: "none",
    borderRadius: 8,
    fontSize: 14,
    fontWeight: 600,
    cursor: "pointer",
  },
  examplesRow: { marginTop: 16, display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" },
  examplesLabel: { fontSize: 12, color: "#888", marginRight: 4 },
  chip: {
    fontSize: 12,
    padding: "4px 10px",
    border: "1px solid #d0d5dd",
    borderRadius: 20,
    background: "#f9fafb",
    cursor: "pointer",
    color: "#444",
  },
};
