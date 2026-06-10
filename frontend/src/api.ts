const TOKEN_KEY = "wanar_token";

function authHeaders(token?: string | null): HeadersInit {
  const t = token ?? localStorage.getItem(TOKEN_KEY);
  return t ? { Authorization: `Bearer ${t}` } : {};
}

async function apiFetch(path: string, init: RequestInit = {}, token?: string | null) {
  const res = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
      ...(init.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export type Learner = {
  id: number;
  phone: string;
  phone_display: string;
  display_name: string;
  onboarding_completed: boolean;
  active_module_id: number | null;
  date_joined: string;
};

export type QuizBest = {
  score: number;
  total: number;
  percent: number;
  passed: boolean;
};

export type LearningModule = {
  id: number;
  order: number;
  title: string;
  summary: string;
  source_type: string;
  source_type_label: string;
  objectives: string[];
  suggested_questions: string[];
  quiz_count: number;
  quiz_best: QuizBest | null;
  status: "not_started" | "in_progress" | "completed";
  started_at: string | null;
  completed_at: string | null;
  is_active: boolean;
};

export type QuizQuestion = {
  id: string;
  question: string;
  options: string[];
};

export type QuizResultItem = {
  id: string;
  correct: boolean;
  selected_index: number;
  correct_index: number;
  explanation: string;
};

export type QuizResult = {
  score: number;
  total: number;
  percent: number;
  passed: boolean;
  results: QuizResultItem[];
  learning_path?: LearningPath;
};

export type ChatSessionSummary = {
  id: number;
  title: string;
  message_count: number;
  preview: string;
  updated_at: string;
  created_at: string;
};

export type ChatSessionDetail = ChatSessionSummary & {
  messages: Array<{
    role: "user" | "assistant";
    content: string;
    sources: Source[];
    created_at: string;
  }>;
};

export type LearningPath = {
  total_modules: number;
  completed_modules: number;
  percent_complete: number;
  active_module_id: number | null;
  next_module_id: number | null;
  modules: LearningModule[];
};

export type DocumentInfo = {
  id: number;
  title: string;
  filename: string;
  source_type: string;
  source_type_label?: string;
  page_count: number;
  ingested_at: string | null;
  chunk_count: number;
  sample_questions?: string[];
  download_url?: string;
  downloadable?: boolean;
  file_size_bytes?: number | null;
  file_size_label?: string | null;
};

export type KnowledgeBase = {
  name: string;
  description: string;
  ready: boolean;
  document_count: number;
  chunk_count: number;
  vector_count: number;
  documents: DocumentInfo[];
  filters: Array<{ value: string; label: string }>;
  topics: string[];
  capabilities: string[];
};

export type HealthResponse = {
  status: string;
  storage?: string;
  llm_provider?: string;
  openai_configured?: boolean;
  embedding_dimensions: number;
  chat_model?: string;
  embedding_model?: string;
  vector_count?: number;
  min_score?: number;
};

export type Source = {
  document: string;
  source_type?: string;
  page?: number;
  page_label?: string;
  section_title?: string;
  score?: number;
  excerpt?: string;
};

export type ChatIntent = "greeting" | "help" | "thanks" | "goodbye" | "study";

export type ChatResponse = {
  answer: string;
  sources: Source[];
  grounded?: boolean;
  intent?: ChatIntent;
  retrieved_count?: number;
  message?: string;
  session_id?: number;
};

export async function register(
  phone: string,
  password: string,
  displayName: string,
): Promise<{ token: string; learner: Learner }> {
  return apiFetch("/api/auth/register/", {
    method: "POST",
    body: JSON.stringify({
      phone,
      password,
      display_name: displayName,
    }),
  });
}

export async function login(
  phone: string,
  password: string,
): Promise<{ token: string; learner: Learner }> {
  return apiFetch("/api/auth/login/", {
    method: "POST",
    body: JSON.stringify({ phone, password }),
  });
}

export async function fetchMe(token?: string): Promise<{ learner: Learner }> {
  return apiFetch("/api/auth/me/", {}, token);
}

export async function completeOnboarding(
  token?: string,
): Promise<{ learner: Learner; learning_path: LearningPath }> {
  return apiFetch(
    "/api/auth/onboarding/complete/",
    { method: "POST" },
    token,
  );
}

export async function fetchLearningPath(token?: string): Promise<LearningPath> {
  return apiFetch("/api/learning/path/", {}, token);
}

export async function startModule(
  moduleId: number,
  token?: string,
): Promise<LearningPath> {
  return apiFetch(
    `/api/learning/modules/${moduleId}/start/`,
    { method: "POST" },
    token,
  );
}

export async function completeModule(
  moduleId: number,
  token?: string,
): Promise<LearningPath> {
  return apiFetch(
    `/api/learning/modules/${moduleId}/complete/`,
    { method: "POST" },
    token,
  );
}

export async function fetchKnowledgeBase(): Promise<KnowledgeBase> {
  return apiFetch("/api/knowledge-base/");
}

export async function downloadDocument(documentId: number, filename: string): Promise<void> {
  const token = localStorage.getItem("wanar_token");
  const res = await fetch(`/api/documents/${documentId}/download/`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || "Download failed");
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch("/api/health/");
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchModuleQuiz(
  moduleId: number,
): Promise<{ module_id: number; module_title: string; questions: QuizQuestion[] }> {
  return apiFetch(`/api/learning/modules/${moduleId}/quiz/`);
}

export async function submitModuleQuiz(
  moduleId: number,
  answers: number[],
): Promise<QuizResult> {
  return apiFetch(`/api/learning/modules/${moduleId}/quiz/submit/`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export async function fetchChatSessions(): Promise<ChatSessionSummary[]> {
  return apiFetch("/api/chat/sessions/");
}

export async function fetchChatSession(sessionId: number): Promise<ChatSessionDetail> {
  return apiFetch(`/api/chat/sessions/${sessionId}/`);
}

export async function createChatSession(): Promise<ChatSessionSummary> {
  return apiFetch("/api/chat/sessions/new/", { method: "POST" });
}

export async function sendChat(
  message: string,
  sourceType: string = "all",
  sessionId?: number | null,
  newSession?: boolean,
): Promise<ChatResponse> {
  return apiFetch("/api/chat/", {
    method: "POST",
    body: JSON.stringify({
      message,
      source_type: sourceType === "all" ? "all" : sourceType,
      session_id: newSession ? undefined : (sessionId ?? undefined),
      new_session: newSession ?? false,
    }),
  });
}
