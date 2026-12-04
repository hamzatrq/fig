// The one way the console talks to the board. Every request goes through boardRequest.

const TOKEN_KEY = "fig.token";

export function readToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function saveToken(token: string | null): void {
  try {
    if (token === null) localStorage.removeItem(TOKEN_KEY);
    else localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Storage can be unavailable (private windows); the session then lasts one page load.
  }
}

/** A refusal from the board: an HTTP status and the board's error code (EN-205). */
export class BoardError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = "BoardError";
  }
}

/** The board could not be reached at all. */
export class UnreachableError extends Error {
  constructor() {
    super("Cannot reach the board.");
    this.name = "UnreachableError";
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  /** The project the request acts on (R-203); omitted for board-wide endpoints. */
  project?: string;
  query?: Record<string, string | number | boolean | undefined>;
  token?: string | null;
}

export async function boardRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const params = new URLSearchParams();
  if (options.project !== undefined) params.set("project", options.project);
  for (const [key, value] of Object.entries(options.query ?? {})) {
    if (value !== undefined) params.set(key, String(value));
  }
  const query = params.size > 0 ? `?${params.toString()}` : "";
  const token = options.token === undefined ? readToken() : options.token;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(`${path}${query}`, {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? null : JSON.stringify(options.body),
    });
  } catch {
    throw new UnreachableError();
  }
  if (response.status >= 500) throw new UnreachableError();
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = (data ?? {}) as { error?: string; message?: string };
    throw new BoardError(response.status, error.error ?? "UNKNOWN", error.message ?? "");
  }
  return data as T;
}
