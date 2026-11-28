import type { API } from "@ciclolocal/api-client";
import { areaInput, budgetInput, defaultArea, defaultBudget, type AreaDraft, type BudgetDraft } from "./discovery";

export type Preferences = API["Preferences"];
export type Draft = Omit<Preferences, "region_id" | "budget_crc" | "access_area" | "budget_input"> & {
  area: AreaDraft; budget: BudgetDraft;
};
export type View = "search" | "catalogue" | "plan" | "guide";

export const initialDraft: Draft = {
  area: defaultArea,
  product_preference: "either",
  care_access: "unknown",
  budget: defaultBudget(defaultArea.country),
  display_currency: "CRC",
  cost_basis: "one_pack",
  pickup: "local",
  absorbency: null,
  size: null,
};

export function preferences({ area, budget, ...draft }: Draft): Preferences {
  return {
    ...draft, access_area: areaInput(area), budget_input: budgetInput(budget),
    categories: draft.categories?.length ? draft.categories : undefined,
    cost_basis: draft.quantity ? null : "one_pack",
    free_only: budget.mode === "free" ? true : undefined,
  };
}
