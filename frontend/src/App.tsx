import React from "react";
import { useAgent } from "./hooks/useAgent";
import { RequestForm } from "./components/RequestForm";
import { AnswerPanel } from "./components/AnswerPanel";

export default function App() {
  const { loading, result, trace, networkError, submit } = useAgent();

  return (
    <div style={styles.root}>
      <header style={styles.header}>
        <div style={styles.logo}>⚡</div>
        <div>
          <h1 style={styles.title}>AI Agent Task Runner</h1>
          <p style={styles.subtitle}>Finance Operations · Invoice Investigation</p>
        </div>
      </header>

      <main style={styles.main}>
        <RequestForm onSubmit={submit} loading={loading} />

        {loading && (
          <div style={styles.loadingCard}>
            <span style={styles.spinner}>⟳</span> Agent is running…
          </div>
        )}

        {networkError && (
          <div style={styles.networkError}>
            <strong>Connection error:</strong> {networkError}
            <p style={{ margin: "4px 0 0", fontSize: 12 }}>
              Make sure the backend is running on port 8000.
            </p>
          </div>
        )}

        {result && !loading && (
          <AnswerPanel result={result} trace={trace} />
        )}

      </main>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  root: {
    minHeight: "100vh",
    background: "#f0f2f8",
    fontFamily: "'Segoe UI', system-ui, sans-serif",
  },
  header: {
    background: "#1a1a2e",
    color: "#fff",
    padding: "16px 32px",
    display: "flex",
    alignItems: "center",
    gap: 14,
  },
  logo: { fontSize: 28 },
  title: { margin: 0, fontSize: 20, fontWeight: 700 },
  subtitle: { margin: "2px 0 0", fontSize: 13, color: "#94a3b8" },
  main: {
    maxWidth: 820,
    margin: "0 auto",
    padding: "28px 20px",
    display: "flex",
    flexDirection: "column",
    gap: 20,
  },
  loadingCard: {
    background: "#fff",
    borderRadius: 12,
    padding: "18px 24px",
    boxShadow: "0 1px 4px rgba(0,0,0,0.1)",
    color: "#4f46e5",
    fontWeight: 500,
    display: "flex",
    alignItems: "center",
    gap: 10,
  },
  spinner: {
    display: "inline-block",
    animation: "spin 1s linear infinite",
    fontSize: 18,
  },
  networkError: {
    background: "#fef2f2",
    border: "1px solid #fecaca",
    borderRadius: 12,
    padding: "16px 20px",
    color: "#dc2626",
    fontSize: 14,
  },
};
