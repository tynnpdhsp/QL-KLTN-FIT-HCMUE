const API = "/api/";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

let expire = () => {};
let change = () => {};

export function onExpired(action: () => void) {
  expire = action;
}

export function onChanged(action: () => void) {
  change = action;
}

export function fileUrl(path: string): string {
  return API + path;
}

async function explain(reply: Response): Promise<string> {
  try {
    const body = (await reply.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      return body.detail;
    }
  } catch {
    return "Máy chủ gặp lỗi khi xử lý yêu cầu. Hãy thử lại sau.";
  }
  return "Không thực hiện được thao tác này.";
}

async function send<T>(path: string, init: RequestInit = {}): Promise<T> {
  let reply: Response;
  try {
    reply = await fetch(API + path, init);
  } catch {
    throw new ApiError("Không kết nối được tới máy chủ. Hãy thử lại.", 0);
  }
  if (!reply.ok) {
    if (reply.status === 401 && path !== "auth/login") {
      expire();
    }
    throw new ApiError(await explain(reply), reply.status);
  }
  if (init.method && !path.startsWith("auth/")) {
    change();
  }
  const text = await reply.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body ?? {}) };
}

export function get<T>(path: string): Promise<T> {
  return send<T>(path);
}

export function post<T>(path: string, body?: unknown): Promise<T> {
  return send<T>(path, json("POST", body));
}

export function put<T>(path: string, body: unknown): Promise<T> {
  return send<T>(path, json("PUT", body));
}

export function remove(path: string): Promise<void> {
  return send<void>(path, { method: "DELETE" });
}

type Part = File | string | null;

export function upload<T>(
  path: string,
  parts: Record<string, Part | Part[]>,
  method: "POST" | "PUT" = "POST",
): Promise<T> {
  const body = new FormData();
  for (const [name, value] of Object.entries(parts)) {
    for (const part of [value].flat()) {
      if (part !== null) {
        body.append(name, part);
      }
    }
  }
  return send<T>(path, { method, body });
}
