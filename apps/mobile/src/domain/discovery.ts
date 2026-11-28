import type { API, Language } from "@ciclolocal/api-client";

export type Country = API["AccessArea"]["country"];
export type Currency = API["BudgetEstimate"]["currency"];
export type Locality = API["PublicLocality"];
export type LocationSuggestion = Locality | (API["GoogleSuggestion"] & { provider: "google" });
export type AreaDraft = { country: Country; town: string; locality?: Locality; radius: number | null };
export type BudgetDraft = { amount: string; currency: Currency; mode: "amount" | "free" | "open" };

const configuredRadius = Number(process.env.EXPO_PUBLIC_DEFAULT_SEARCH_RADIUS_KM || "25");
const defaultRadius = Number.isInteger(configuredRadius) && configuredRadius >= 0 && configuredRadius <= 500
  ? configuredRadius || null : 25;
export const defaultArea: AreaDraft = { country: "CR", town: "", radius: defaultRadius };
export const radii = [...new Set([5, 10, 25, 50, ...(defaultRadius ? [defaultRadius] : [])])].sort((a, b) => a - b);

export const countryData = {
  BZ: { name: { en: "Belize", es: "Belice" }, currency: "BZD" },
  GT: { name: { en: "Guatemala", es: "Guatemala" }, currency: "GTQ" },
  HN: { name: { en: "Honduras", es: "Honduras" }, currency: "HNL" },
  SV: { name: { en: "El Salvador", es: "El Salvador" }, currency: "USD" },
  NI: { name: { en: "Nicaragua", es: "Nicaragua" }, currency: "NIO" },
  CR: { name: { en: "Costa Rica", es: "Costa Rica" }, currency: "CRC" },
  PA: { name: { en: "Panama", es: "Panamá" }, currency: "PAB" },
} as const satisfies Record<Country, { name: Record<Language, string>; currency: Currency }>;

const presets: Partial<Record<Currency, readonly number[]>> = {
  BZD: [5, 10, 20, 40], GTQ: [10, 25, 50, 100], HNL: [25, 50, 100, 200],
  USD: [3, 5, 10, 20], NIO: [50, 100, 200, 400], CRC: [1000, 2500, 5000, 10000], PAB: [3, 5, 10, 20],
};

export const countries = Object.keys(countryData) as Country[];
export const countryName = (country: Country, language: Language) => countryData[country].name[language];
export const countryCurrency = (country: Country): Currency => countryData[country].currency;
export const budgetPresets = (currency: Currency) => presets[currency] ?? [];
const budgetSteps: Partial<Record<Currency, number>> = {
  BZD: 1, GTQ: 5, HNL: 5, USD: 1, NIO: 10, CRC: 250, PAB: 1,
};
export function budgetRange(currency: Currency) {
  return { max: (budgetPresets(currency).at(-1) ?? 20) * 2, step: budgetSteps[currency] ?? 1 };
}
export const defaultBudget = (country: Country): BudgetDraft => ({
  amount: "", currency: countryCurrency(country), mode: "amount",
});

export function countryCurrencies(country: Country): Currency[] {
  return [...new Set<Currency>([countryCurrency(country), "USD"])];
}

export function localityName(place: Locality) {
  return [place.name, place.division].filter(Boolean).join(", ");
}

export function suggestionName(place: LocationSuggestion) {
  return "provider" in place ? place.label : localityName(place);
}

export function areaInput({ country, town, locality, radius }: AreaDraft): API["AccessArea"] {
  return {
    country,
    locality_id: locality?.id,
    query: locality ? undefined : town.trim() || undefined,
    radius_km: locality || town.trim() ? radius : undefined,
  };
}

export function budgetInput({ amount, currency, mode }: BudgetDraft) {
  if (mode === "free") return { amount: "0", currency };
  if (mode === "open") return undefined;
  const value = amount.trim().replace(",", ".").replace(/^\./, "0.");
  if (!value) return undefined;
  if (!/^\d+(\.\d{1,2})?$/.test(value) || Number(value) > 100_000_000) throw new Error("budgetError");
  return { amount: value, currency };
}

export function formatDistance(km: number, language: Language) {
  const distance = new Intl.NumberFormat(language, { maximumFractionDigits: km < 1 ? 2 : 1 }).format(km);
  return language === "en" ? `${distance} km straight-line distance` : `${distance} km en línea recta`;
}

export function formatMoney(value: string | number, currency: Currency, language: Language, code = false) {
  return new Intl.NumberFormat(language + "-CR", {
    style: "currency", currency, currencyDisplay: code ? "code" : "symbol",
    minimumFractionDigits: code ? undefined : 0, maximumFractionDigits: code ? 4 : 2,
  }).format(Number(value));
}
