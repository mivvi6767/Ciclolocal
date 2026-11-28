import type { API } from "@ciclolocal/api-client";

export type Preferences = API["Preferences"];
export type Draft = Omit<Preferences, "budget_crc" | "quantity"> & { budget: string; units: string };
export type View = "search" | "catalogue" | "plan";

export const initialDraft: Draft = {
  region_id: "sample-santa-cruz",
  product_preference: "unsure",
  care_access: "unknown",
  budget: "",
  units: "8",
  pickup: "local",
  absorbency: null,
  size: null,
};

export function wholeNumber(value: string, minimum: number, maximum: number): number | null {
  if (!value.trim()) return null;
  if (!/^\d+$/.test(value.trim())) throw new Error("invalid_number");
  const numeric = Number(value);
  if (numeric < minimum || numeric > maximum) throw new Error("invalid_number");
  return numeric;
}

export function preferences({ budget, units, ...draft }: Draft): Preferences {
  return { ...draft, budget_crc: wholeNumber(budget, 0, 100_000_000), quantity: wholeNumber(units, 1, 1000) };
}

export function fillDraft(draft: Draft, details: API["Extraction"]): Draft {
  return {
    ...draft,
    product_preference: details.product_preference ?? draft.product_preference,
    category: details.product_preference ? null : draft.category,
    care_access: details.care_access ?? draft.care_access,
    region_id: details.region_id ?? draft.region_id,
    budget: details.budget_crc == null ? draft.budget : String(details.budget_crc),
    units: details.quantity == null ? draft.units : String(details.quantity),
  };
}
