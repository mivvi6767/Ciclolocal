import { client, type AccessKey, type Language } from "@ciclolocal/api-client";

export const websiteApi = (language: Language) =>
  client(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000", language);
const mobileUrl = process.env.NEXT_PUBLIC_MOBILE_URL ?? "http://localhost:8081";
export function mobileLink(language: Language) {
  const url = new URL(mobileUrl);
  url.searchParams.set("lang", language);
  return url.href;
}
const storage = { session: "ciclolocal:business:session", plan: "ciclolocal:business:plan" };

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
  for (const key of Object.values(storage)) window.localStorage.removeItem(key);
}
