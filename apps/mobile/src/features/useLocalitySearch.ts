import { useEffect, useRef, useState } from "react";
import type { Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";
import { currentCoordinates } from "../api/deviceLocation";
import type { AreaDraft, Locality } from "../domain/discovery";

type Lookup = {
  places?: Locality[];
  error?: "lookupError" | "locationFallback";
  pending?: "searching" | "locating";
  approximate?: boolean;
};

export function useLocalitySearch(language: Language, area: AreaDraft) {
  const [lookup, setLookup] = useState<Lookup>({});
  const generation = useRef(0);
  const query = area.locality ? "" : area.town.trim();
  const { country } = area;

  useEffect(() => {
    const id = ++generation.current;
    setLookup({});
    if (query.length < 2) return;
    const timer = setTimeout(async () => {
      if (id !== generation.current) return;
      setLookup({ pending: "searching" });
      try {
        const places = await apiFor(language).localities({ country, query });
        if (id === generation.current) setLookup({ places });
      } catch {
        if (id === generation.current) setLookup({ error: "lookupError" });
      }
    }, 280);
    return () => {
      clearTimeout(timer);
      generation.current += 1;
    };
  }, [country, language, query]);

  function reset() {
    generation.current += 1;
    setLookup({});
  }

  async function locate() {
    const id = ++generation.current;
    setLookup({ pending: "locating" });
    try {
      const coords = await currentCoordinates();
      if (id !== generation.current) return;
      const place = await apiFor(language).reverseLocality({ country, ...coords });
      if (id !== generation.current) return;
      setLookup(place ? { places: [place], approximate: true } : { error: "locationFallback" });
    } catch {
      if (id === generation.current) setLookup({ error: "locationFallback" });
    }
  }

  return { ...lookup, locate, reset };
}
