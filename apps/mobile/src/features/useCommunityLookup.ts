import { useEffect, useRef, useState } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";

export function useCommunityLookup(coverage: API["SearchCoverage"] | null | undefined, language: Language) {
  const [programs, setPrograms] = useState<API["Resource"][] | null>(null);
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
    setRetailers(null);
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
        const result = await api.nearbyRetailers({ country, locality_id: locality, radius_km: radius });
        if (id === generation.current) setRetailers(result);
      } else {
        const result = await api.community(country, locality);
        if (id === generation.current) setPrograms(result.programs);
      }
    } catch {
      if (id === generation.current) setError(true);
    } finally {
      if (id === generation.current) setPending(null);
    }
  }

  return { country, programs, retailers, pending, error, lookupNearby: !!locality && radius <= 50, load };
}
