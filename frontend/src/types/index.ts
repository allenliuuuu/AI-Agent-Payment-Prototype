export interface AgentAction {
  type: string;
  status: "success" | "error" | "running";
}

export interface AgentError {
  errorCode: string;
  message: string;
  recoverable: boolean;
}

export interface AgentRunResult {
  status: "completed" | "error";
  finalAnswer: string;
  actions: AgentAction[];
  traceId: string;
  error?: AgentError;
}

export interface TraceStep {
  stepId: string;
  stepName: string;
  toolName: string;
  input: Record<string, unknown>;
  output: Record<string, unknown> | null;
  status: "success" | "error" | "running";
  error: string | null;
  startedAt: string;
  durationMs: number;
}

export interface TraceDetail {
  traceId: string;
  userRequest: string;
  createdAt: string;
  status: string;
  finalAnswer: string | null;
  error: AgentError | null;
  steps: TraceStep[];
}
