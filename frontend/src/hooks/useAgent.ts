import { useState, useCallback } from "react";
import { runAgent, getTrace } from "../api/agent";
import { AgentRunResult, TraceDetail } from "../types";

interface AgentState {
  loading: boolean;
  result: AgentRunResult | null;
  trace: TraceDetail | null;
  networkError: string | null;
}

export function useAgent() {
  const [state, setState] = useState<AgentState>({
    loading: false,
    result: null,
    trace: null,
    networkError: null,
  });

  const submit = useCallback(async (userRequest: string) => {
    setState({ loading: true, result: null, trace: null, networkError: null });
    try {
      const result = await runAgent(userRequest);
      const trace = await getTrace(result.traceId);
      setState({ loading: false, result, trace, networkError: null });
    } catch (err) {
      setState((s) => ({
        ...s,
        loading: false,
        networkError: err instanceof Error ? err.message : String(err),
      }));
    }
  }, []);

  return { ...state, submit };
}
