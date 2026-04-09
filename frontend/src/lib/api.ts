const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export interface Game {
  id: number;
  name: string;
  slug: string;
  source_url: string | null;
  created_at: string;
  versions: GameVersion[];
}

export interface GameVersion {
  id: number;
  version_label: string;
  edition_year: number | null;
  language: string;
  created_at: string;
}

export interface SourceCitation {
  page: number | null;
  section: string | null;
  excerpt: string;
}

export interface QueryResponse {
  answer: string;
  confidence_level: number;
  confidence_label: string;
  citations: SourceCitation[];
  session_token: string;
  logic_chain: string | null;
  house_rule_suggestion: string | null;
}

export interface OCRResponse {
  extracted_text: string;
  query_response: QueryResponse;
}

export async function searchGames(query?: string): Promise<Game[]> {
  const params = query ? `?search=${encodeURIComponent(query)}` : "";
  const res = await fetch(`${API_BASE}/games/${params}`);
  if (!res.ok) throw new Error("Failed to fetch games");
  return res.json();
}

export async function askQuestion(
  question: string,
  sessionToken?: string,
  versionId?: number,
  gameId?: number
): Promise<QueryResponse> {
  const res = await fetch(`${API_BASE}/query/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      session_token: sessionToken,
      version_id: versionId,
      game_id: gameId,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Query failed");
  }
  return res.json();
}

export async function ocrCardLookup(
  imageFile: File,
  sessionToken?: string,
  versionId?: number,
  gameId?: number
): Promise<OCRResponse> {
  const formData = new FormData();
  formData.append("image", imageFile);
  if (sessionToken) formData.append("session_token", sessionToken);
  if (versionId) formData.append("version_id", String(versionId));
  if (gameId) formData.append("game_id", String(gameId));

  const res = await fetch(`${API_BASE}/ocr/card`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "OCR failed");
  }
  return res.json();
}
