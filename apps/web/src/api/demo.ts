import { ApiError, client, type AccessKey, type Language } from "@ciclolocal/api-client";

export const websiteApi = (language: Language) =>
  client(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000", language);
export const marketMode = process.env.NEXT_PUBLIC_MARKET_MODE === "live" ? "live" : "demo";
const mobileUrl = process.env.NEXT_PUBLIC_MOBILE_URL ?? "http://localhost:8081";
export function demoMobileLink(language: Language) {
  const origin = process.env.NEXT_PUBLIC_DEMO_MOBILE_URL;
  return origin ? mobileLink(language, origin) : null;
}
export function mobileLink(language: Language, origin = mobileUrl) {
  const relative = origin.startsWith("/") && !origin.startsWith("//");
  const url = relative ? new URL(origin, "http://localhost") : new URL(origin || "http://localhost:8081");
  url.searchParams.set("lang", language);
  return relative ? url.pathname + url.search + url.hash : url.href;
}
const storage = marketMode === "live"
  ? { session: "ciclolocal:business:live:session", plan: "ciclolocal:business:live:plan" }
  : { session: "ciclolocal:business:session", plan: "ciclolocal:business:plan" };
let activeSession: string | null = null;
let creatingSession: Promise<string> | null = null;

export function load(key: keyof typeof storage): string | null {
  try {
    return window.localStorage.getItem(storage[key]);
  } catch {
    return null;
  }
}

export function store(key: keyof typeof storage, value: string): boolean {
  try {
    window.localStorage.setItem(storage[key], value);
    return true;
  } catch {
    return false;
  }
}

export function loadPlan(): AccessKey | null {
  try {
    const saved = load("plan");
    return saved ? JSON.parse(saved) as AccessKey : null;
  } catch {
    return null;
  }
}

export function resetBusiness() {
  activeSession = null;
  for (const key of Object.values(storage)) window.localStorage.removeItem(key);
}

export async function businessRequest<T>(
  api: ReturnType<typeof websiteApi>, action: (session: string) => Promise<T>,
) {
  async function session() {
    const existing = activeSession ?? load("session");
    if (existing) return existing;
    creatingSession ??= api.session("business").then(({ token }) => {
      activeSession = token;
      store("session", token);
      return token;
    }).finally(() => { creatingSession = null; });
    return creatingSession;
  }
  const first = await session();
  try {
    return await action(first);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    if ((activeSession ?? load("session")) === first) {
      activeSession = null;
      try { window.localStorage.removeItem(storage.session); } catch { /* Storage is optional. */ }
    }
    return action(await session());
  }
}
