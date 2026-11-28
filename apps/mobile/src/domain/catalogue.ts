import type { CatalogueQuery } from "@ciclolocal/api-client";
import { areaInput, budgetInput, defaultArea, defaultBudget, type AreaDraft, type BudgetDraft } from "./discovery";

export type ProductCategory = NonNullable<CatalogueQuery["category"]>;
export type Filters = Pick<CatalogueQuery, "category" | "sort"> & { q: string; budget: BudgetDraft; area: AreaDraft };

export const productCategories: readonly ProductCategory[] = [
  "disposable_pad", "tampon", "menstrual_cup", "menstrual_disc", "reusable_pad", "period_underwear", "pantyliner", "other",
];

export const catalogueDefaults: Filters = { q: "", budget: defaultBudget, area: defaultArea, sort: "id" };

export function toCatalogueQuery(filters: Filters): CatalogueQuery {
  const area = areaInput(filters.area);
  if (area.query) throw new Error("localityRequired");
  const budget = budgetInput(filters.budget);
  return {
    q: filters.q.trim() || undefined,
    country: area.country,
    locality_id: area.locality_id ?? undefined,
    radius_km: area.radius_km ?? undefined,
    budget_amount: budget?.amount,
    budget_currency: budget?.currency,
    category: filters.category,
    sort: filters.sort,
    limit: 8,
  };
}
