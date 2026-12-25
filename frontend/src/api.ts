const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export type Person = {
  id: string;
  name: string;
  dob: string;
  birth_time: string | null;
  birth_time_exact: boolean;
  birthplace: string;
  created_at: string;
};

export type Conversation = {
  id: string;
  profile_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type ChatMessage = {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  created_at: string;
};

export type ChartPosition = {
  longitude: number;
  longitude_exact?: number;
  sign: string;
  degrees_in_sign: number;
  nakshatra: string;
  pada: number;
  retrograde?: boolean;
  whole_sign_house?: number;
};

export type ChartContext = {
  chart_status: "calculated" | "incomplete_birth_time";
  person_name?: string;
  note?: string;
  birth_details?: {
    date: string;
    time: string | null;
    birthplace: string;
    timezone: string;
    latitude: number;
    longitude: number;
  };
  birth_chart?: {
    calculation_settings: {
      zodiac: string;
      ayanamsha: string;
      ayanamsha_degrees: number;
      house_system: string;
      timezone_input: string;
    };
    ascendant: ChartPosition;
    midheaven: ChartPosition;
    planets: Record<string, ChartPosition>;
    house_signs: Record<string, string>;
  };
  birth_mahadasha?: {
    lord: string;
    start: string;
    end: string;
  };
  birth_antardasha?: {
    mahadasha_lord: string;
    antardasha_lord: string;
    start: string;
    end: string;
  } | null;
  current_mahadasha?: { lord: string; start: string; end: string } | null;
  current_antardasha?: {
    antardasha_lord: string;
    start: string;
    end: string;
  } | null;
  current_pratyantardasha?: {
    pratyantardasha_lord: string;
    start: string;
    end: string;
  } | null;
};

export type GenerationMetadata = {
  status?: string;
  mode?: string;
  attempts?: number;
  validation_status?: string;
  fallback_reason?: string;
};

export type SendMessageResponse = {
  user_message: ChatMessage;
  assistant_message: ChatMessage;
  generation?: GenerationMetadata;
};

async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
  } catch {
    throw new Error(
      `Cannot connect to AstroAgent API at ${API_BASE}. Start the backend and refresh this page.`
    );
  }

  if (!response.ok) {
    let detail = "";
    try {
      const payload = await response.json() as { detail?: unknown };
      if (typeof payload.detail === "string") detail = payload.detail;
      else if (Array.isArray(payload.detail)) {
        // FastAPI validation entries may contain personal input. Show only messages.
        detail = payload.detail.map((item: { msg?: string }) => item?.msg)
          .filter(Boolean).join("; ");
      }
    } catch {
      // Non-JSON gateway errors must not expose raw HTML or credentials.
    }
    if (response.status === 429) {
      throw new Error((detail || "Groq's request or token limit has been reached. Wait before asking again.") + " Calculated chart tools still work.");
    }
    if (response.status === 503) {
      throw new Error(detail || "AI service unavailable. Check the backend's Groq configuration or try later.");
    }
    if (response.status === 504) {
      throw new Error("The AI request timed out. Please try again later.");
    }
    if (response.status === 502) {
      throw new Error(detail || "The AI provider could not complete this reading. Please try later.");
    }
    throw new Error(detail || `Request failed (HTTP ${response.status}).`);
  }

  return response.json() as Promise<T>;
}

export function getProfiles() {
  return apiRequest<Person[]>("/api/profiles");
}

export function createProfile(data: {
  name: string;
  dob: string;
  birth_time: string | null;
  birth_time_exact: boolean;
  birthplace: string;
}) {
  return apiRequest<Person>("/api/profiles", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function getConversations(profileId: string) {
  return apiRequest<Conversation[]>(`/api/profiles/${profileId}/conversations`);
}

export function createConversation(profileId: string, title: string) {
  return apiRequest<Conversation>(`/api/profiles/${profileId}/conversations`, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export function getMessages(conversationId: string) {
  return apiRequest<ChatMessage[]>(`/api/conversations/${conversationId}/messages`);
}

export function sendMessage(conversationId: string, content: string) {
  return apiRequest<SendMessageResponse>(`/api/conversations/${conversationId}/messages`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

export function getProfileChart(profileId: string) {
  return apiRequest<ChartContext>(`/api/profiles/${profileId}/chart`);
}


export function getProfileVargas(profileId: string) {
  return apiRequest<Record<string, unknown>>(`/api/profiles/${profileId}/vargas`);
}
export function getProfileKP(profileId: string) {
  return apiRequest<Record<string, unknown>>(`/api/profiles/${profileId}/kp`);
}
export function getProfileNumerology(profileId: string) {
  return apiRequest<Record<string, unknown>>(`/api/profiles/${profileId}/numerology`);
}
export function getProfileTarot(profileId: string, spread: string) {
  return apiRequest<Record<string, unknown>>(`/api/profiles/${profileId}/tarot`, { method: "POST", body: JSON.stringify({ spread }) });
}

// BEGIN ASTROAGENT TAROT WORKSPACE API
export type TarotWorkspaceCard = { card: string; orientation: "Upright" | "Reversed" };
export type TarotWorkspaceResult = {
  status: string; question: string; spread: string;
  cards: (TarotWorkspaceCard & { index: number; position: string })[];
  interpretations: { index: number; reflection: string }[];
  summary: string; limitations: string;
};
export function getTarotWorkspaceDeck() {
  return apiRequest<{cards:string[];deck_size:number}>("/api/readings/tarot/workspace/deck");
}
export function drawTarotWorkspace(count:number,exclude:string[],allowReversed:boolean) {
  return apiRequest<{cards:TarotWorkspaceCard[]}>("/api/readings/tarot/workspace/draw",{
    method:"POST",body:JSON.stringify({count,exclude,allow_reversed:allowReversed}),
  });
}
export function interpretTarotWorkspace(question:string,spread:string,cards:TarotWorkspaceCard[]) {
  return apiRequest<TarotWorkspaceResult>("/api/readings/tarot/workspace/interpret",{
    method:"POST",body:JSON.stringify({question,spread,cards}),
  });
}
// END ASTROAGENT TAROT WORKSPACE API
