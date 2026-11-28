import type { API } from "@ciclolocal/api-client";

export type AreaDraft = { country: API["AccessArea"]["country"]; town: string; locality?: API["PublicLocality"]; radius: string };
export type BudgetDraft = { amount: string; currency: API["BudgetEstimate"]["currency"] };

export const defaultArea: AreaDraft = { country: "CR", town: "", radius: "" };
export const defaultBudget: BudgetDraft = { amount: "", currency: "CRC" };
export const countries = ["BZ", "GT", "HN", "SV", "NI", "CR", "PA"] as const;
export const currencies = ["BZD", "GTQ", "HNL", "USD", "NIO", "CRC", "PAB", "MXN", "CAD", "EUR"] as const;

export function localityName(place: API["PublicLocality"]) {
  return [place.name, place.division].filter(Boolean).join(", ");
}

export function areaInput({ country, town, locality, radius }: AreaDraft): API["AccessArea"] {
  const enteredRadius = radius.trim();
  const range = Number(enteredRadius);
  if (enteredRadius && (!/^\d+$/.test(enteredRadius) || range < 1 || range > 500)) {
    throw new Error("radius");
  }
  if (enteredRadius && !town.trim() && !locality) throw new Error("radiusTown");
  return {
    country,
    locality_id: locality?.id,
    query: locality ? undefined : town.trim() || undefined,
    radius_km: enteredRadius ? range : undefined,
  };
}

export function budgetInput({ amount, currency }: BudgetDraft) {
  const value = amount.trim().replace(",", ".");
  if (!value) return undefined;
  if (!/^\d+(\.\d{1,2})?$/.test(value) || Number(value) > 100_000_000) throw new Error("budgetError");
  return { amount: value, currency };
}
