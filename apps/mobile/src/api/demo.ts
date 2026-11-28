import AsyncStorage from "@react-native-async-storage/async-storage";
import { client, type AccessKey, type Language } from "@ciclolocal/api-client";
import { Platform } from "react-native";

export const liveBuild = process.env.EXPO_PUBLIC_DATASET_SCOPE === "live";
const prefix = liveBuild ? "ciclolocal:consumer:live:" : "ciclolocal:consumer:";
const keys = { session: prefix + "session", plan: prefix + "plan", language: prefix + "language" };
const origin = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export const apiFor = (language: Language) => client(origin, language);
const site = process.env.EXPO_PUBLIC_SITE_URL ?? "http://localhost:3000";

export function siteLink(language: Language) {
  return site.replace(/\/$/, "") + (language === "en" ? "/en/" : "/");
}

export async function read<T>(key: keyof typeof keys): Promise<T | null> {
  try {
    const item = await AsyncStorage.getItem(keys[key]);
    return item ? JSON.parse(item) as T : null;
  } catch {
    return null;
  }
}

export async function store(key: keyof typeof keys, value: unknown) {
  try {
    await AsyncStorage.setItem(keys[key], JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

export async function initialLanguage(): Promise<Language> {
  if (Platform.OS === "web") {
    const url = new URL(window.location.href);
    const requested = url.searchParams.get("lang");
    if (requested === "es" || requested === "en") {
      if (await store("language", requested)) {
        url.searchParams.delete("lang");
        window.history.replaceState(window.history.state, "", url);
      }
      return requested;
    }
  }
  return await read<Language>("language") ?? "es";
}

export async function forgetDemo() {
  await AsyncStorage.multiRemove([keys.plan, keys.session]);
}

export async function consumerSession(api: ReturnType<typeof apiFor>) {
  const saved = await read<string>("session");
  if (saved) return saved;
  const created = await api.session("consumer");
  await store("session", created.token);
  return created.token;
}

export function pinPlan(key: AccessKey) {
  return store("plan", key);
}
