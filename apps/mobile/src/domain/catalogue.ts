import type { CatalogueQuery } from "@ciclolocal/api-client";
import { budgetInput, countryCurrency, defaultArea, defaultBudget, type AreaDraft, type BudgetDraft } from "./discovery";

export type ProductCategory = NonNullable<CatalogueQuery["category"]>;
export type Filters = Pick<CatalogueQuery, "categories" | "sort" | "display_currency" | "administrative_area_1" | "neighborhood"> & {
  q: string; budget: BudgetDraft; area: AreaDraft;
};

export const productCategories: readonly ProductCategory[] = [
  "disposable_pad", "tampon", "menstrual_cup", "menstrual_disc", "reusable_pad", "period_underwear", "pantyliner", "menstrual_kit", "other",
];

export const catalogueDefaults: Filters = {
  q: "", budget: defaultBudget(defaultArea.country), area: defaultArea, sort: "id",
};

export function toCatalogueQuery(filters: Filters): CatalogueQuery {
  const { area } = filters;
  const budget = budgetInput(filters.budget);
  return {
    q: filters.q.trim() || undefined,
    country: area.country,
    locality_id: area.locality?.id,
    radius_km: area.locality ? area.radius ?? undefined : undefined,
    budget_amount: budget?.amount,
    budget_currency: budget?.currency,
    categories: filters.categories?.length ? filters.categories : undefined,
    free_only: filters.budget.mode === "free" ? true : undefined,
    display_currency: filters.display_currency ?? countryCurrency(area.country),
    sort: filters.sort === "distance" && !area.locality ? "id" : filters.sort,
    administrative_area_1: filters.administrative_area_1?.trim() || undefined,
    neighborhood: filters.neighborhood?.trim() || undefined,
    group_by_product: true,
    limit: 8,
  };
}
