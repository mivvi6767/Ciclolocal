import { useEffect, useRef, useState } from "react";
import type { API, CatalogueQuery, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";
import { catalogueDefaults, toCatalogueQuery, type Filters } from "../domain/catalogue";
import { catalogueCopy } from "../i18n/catalogue";
import { inputError } from "../i18n/discovery";
import { CatalogueView } from "../ui/CatalogueView";

function useCatalogue(language: Language) {
  const [filters, setFilters] = useState<Filters>(catalogueDefaults);
  const [activeQuery, setActiveQuery] = useState<CatalogueQuery | null>(null);
  const [data, setData] = useState<API["Catalog"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [countryFallback, setCountryFallback] = useState(false);
  const [error, setError] = useState("");
  const generation = useRef(0);

  async function load(query: CatalogueQuery, append = false, fallback = false) {
    const id = ++generation.current;
    setBusy(true);
    setError("");
    try {
      const response = await apiFor(language).catalog(query);
      if (id !== generation.current) return;
      setData((previous) => append && previous
        ? { ...response, listings: [...previous.listings, ...response.listings] }
        : response);
      setActiveQuery(query);
      if (!append) setCountryFallback(fallback);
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
        void load(toCatalogueQuery(filters), false, !!filters.area.town.trim() && !filters.area.locality);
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
  const model = useCatalogue(language);
  return <CatalogueView language={language} model={model} live={live || model.data?.is_sample === false}
    onPlan={onPlan} onGuide={onGuide} />;
}
