import { useEffect, useRef, useState } from "react";
import type { API, CatalogueQuery, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";
import { catalogueDefaults, toCatalogueQuery, type Filters } from "../domain/catalogue";
import { catalogueCopy } from "../i18n/catalogue";
import { groupOffers } from "../domain/productGroups";
import { inputError } from "../i18n/discovery";
import { CatalogueView } from "../ui/CatalogueView";

function useCatalogue(language: Language, live: boolean) {
  const [filters, setFilters] = useState<Filters>(catalogueDefaults);
  const [activeQuery, setActiveQuery] = useState<CatalogueQuery | null>(null);
  const [data, setData] = useState<API["Catalog"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [countryFallback, setCountryFallback] = useState(false);
  const [error, setError] = useState("");
  const generation = useRef(0);

  async function load(query: CatalogueQuery, append = false, submitted?: Filters["area"]) {
    const id = ++generation.current;
    setBusy(true);
    setError("");
    try {
      const api = apiFor(language);
      let osm = false;
      if (submitted && (live || data?.is_sample === false)) {
        const resolution = await api.submitLocality({ country: submitted.country, query: submitted.town.trim() })
          .catch(() => null);
        if (id !== generation.current) return;
        if (resolution?.locality) {
          osm = resolution.provider === "osm";
          query = { ...query, locality_id: resolution.locality.id, radius_km: submitted.radius ?? undefined };
        }
      }
      const response = await api.catalog(query);
      if (id !== generation.current) return;
      setData((previous) => {
        const coverage = response.coverage && (osm || (append && previous?.coverage?.location_provider === "osm"))
          ? { ...response.coverage, location_provider: "osm" as const } : response.coverage;
        const products = response.products ?? groupOffers(response.listings);
        return { ...response, coverage, listings: append && previous
          ? [...previous.listings, ...response.listings] : response.listings,
          products: append && previous ? [...(previous.products ?? groupOffers(previous.listings)), ...products] : products };
      });
      setActiveQuery(query);
      if (!append) setCountryFallback(!!submitted && !query.locality_id);
    } catch (failure) {
      if (id === generation.current && failure instanceof Error) setError(failure.message);
    } finally {
      if (id === generation.current) setBusy(false);
    }
  }

  useEffect(() => {
    void load(toCatalogueQuery(catalogueDefaults));
    return () => { generation.current += 1; };
  }, []);

  return {
    filters, setFilters, data, busy, error, countryFallback,
    search() {
      try {
        const { area } = filters;
        void load(toCatalogueQuery(filters), false, area.town.trim() && !area.locality ? area : undefined);
      } catch (failure) {
        setError(inputError(language, failure, catalogueCopy(language).badBudget));
      }
    },
    more() {
      if (activeQuery && data?.next_cursor) void load({ ...activeQuery, cursor: data.next_cursor }, true);
    },
  };
}

export type CatalogueModel = ReturnType<typeof useCatalogue>;

export function CatalogueFeature({ language, onPlan, onGuide, live }: {
  language: Language; onPlan: (item: API["Listing"]) => void; onGuide: () => void; live: boolean;
}) {
  const model = useCatalogue(language, live);
  return <CatalogueView language={language} model={model} live={live || model.data?.is_sample === false}
    onPlan={onPlan} onGuide={onGuide} />;
}
