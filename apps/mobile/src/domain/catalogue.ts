import type { CatalogueQuery } from "@ciclolocal/api-client";
import { wholeNumber } from "./form";

export type ProductCategory = NonNullable<CatalogueQuery["category"]>;
export type Filters = Pick<CatalogueQuery, "region_id" | "category" | "sort"> & { q: string; budget: string };

export const productCategories: readonly ProductCategory[] = [
  "disposable_pad", "reusable_pad", "tampon", "menstrual_cup", "period_underwear", "other",
];

export const catalogueDefaults: Filters = { q: "", budget: "", sort: "id" };

export function toCatalogueQuery(filters: Filters): CatalogueQuery {
  return {
    q: filters.q.trim() || undefined,
    max_price_crc: wholeNumber(filters.budget, 0, 100_000_000) ?? undefined,
    category: filters.category,
    region_id: filters.region_id,
    sort: filters.sort,
    limit: 8,
  };
}
