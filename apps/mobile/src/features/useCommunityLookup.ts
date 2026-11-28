import { useEffect, useRef, useState } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";

export function useCommunityLookup(coverage: API["SearchCoverage"] | null | undefined, language: Language) {
  const [programs, setPrograms] = useState<API["Resource"][] | null>(null);
  const [suggestions, setSuggestions] = useState<API["SuggestedProgram"][]>([]);
  const [branches, setBranches] = useState<API["RetailerBranch"][] | null>(null);
  const [mapped, setMapped] = useState<API["BranchSearchResult"] | null>(null);
  const [retailers, setRetailers] = useState<API["NearbyRetailer"][] | null>(null);
  const [pending, setPending] = useState<"directory" | "retailers" | null>(null);
  const [error, setError] = useState(false);
  const generation = useRef(0);
  const country = coverage?.country;
  const locality = coverage?.locality?.id;
  const radius = coverage?.radius_km ?? 25;

  useEffect(() => {
    generation.current += 1;
    setPrograms(null);
    setSuggestions([]);
    setRetailers(null);
    setBranches(null);
    setMapped(null);
    setPending(null);
    setError(false);
    return () => { generation.current += 1; };
  }, [country, locality, radius, language]);

  async function load(kind: "directory" | "retailers") {
    if (!country || pending) return;
    const id = ++generation.current;
    setPending(kind);
    setError(false);
    try {
      const api = apiFor(language);
      if (kind === "retailers" && locality) {
        const query = { country, locality_id: locality, radius_km: radius };
        const [verified, suggestions] = await Promise.allSettled([
          api.retailerLocations({ ...query, limit: 25 }), radius <= 50 ? api.nearbyRetailers(query) : Promise.resolve(null),
        ]);
        if (id !== generation.current) return;
        if (verified.status === "fulfilled") {
          setBranches(verified.value.branches);
          setMapped(verified.value);
        }
        if (suggestions.status === "fulfilled") {
          const known = new Set(verified.status === "fulfilled" ? verified.value.branches.map((branch) => branch.id) : []);
          setRetailers(suggestions.value?.filter((store) =>
            !store.retailer_location_id || !known.has(store.retailer_location_id)) ?? null);
        }
        if (verified.status === "rejected" && (suggestions.status === "rejected" || !suggestions.value?.length)) setError(true);
      } else {
        const result = await api.community(country, locality, coverage?.radius_km ?? undefined);
        if (id === generation.current) {
          setPrograms(result.programs);
          setSuggestions(result.suggested_programs ?? []);
        }
      }
    } catch {
      if (id === generation.current) setError(true);
    } finally {
      if (id === generation.current) setPending(null);
    }
  }

  return { country, programs, suggestions, branches, mapped, retailers, pending, error, lookupNearby: !!locality, load };
}
