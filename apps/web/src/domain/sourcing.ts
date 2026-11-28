import type { API } from "@ciclolocal/api-client";

export type Group = API["DemandBucket"];
export type Opportunity = API["Opportunity"];
export type SourceDraft = {
  production: string; quantity: string; budget: string;
  unit: API["SourcingRequest"]["unit"]; role: API["SourcingRequest"]["material_role"];
};

export const startDraft: SourceDraft = {
  production: "100", quantity: "5", budget: "", unit: "kg", role: "absorbent_core",
};

export const materialRoles = ["absorbent_core", "skin_contact", "barrier"] as const;
export const materialUnits = ["kg", "g", "m2", "cm2"] as const;

export function canSource(group: Group): group is Group & { category: Opportunity["category"] } {
  return group.status === "reported" && group.category !== "either" && group.category !== "unsure";
}

export function buildRequest(group: Group, draft: SourceDraft): API["SourcingRequest"] {
  const production = Number(draft.production);
  const quantity = draft.quantity.trim().replace(",", ".");
  const budget = draft.budget.trim() === "" ? null : Number(draft.budget);
  if (!canSource(group)
    || !/^\d+$/.test(draft.production) || production < 1 || production > 1000
    || !/^\d+(\.\d{1,4})?$/.test(quantity) || Number(quantity) <= 0 || Number(quantity) > 1_000_000
    || (budget !== null && (!/^\d+$/.test(draft.budget) || budget > 100_000_000))) {
    throw new Error("invalid_number");
  }
  return {
    opportunity: {
      region_id: group.region_id, category: group.category, period: group.period, production_quantity: production,
    },
    material_role: draft.role, quantity, unit: draft.unit, budget_crc: budget,
  };
}
