import { useEffect, useRef, useState } from "react";
import { randomUUID } from "expo-crypto";
import type { API, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";
import { currentCoordinates } from "../api/deviceLocation";
import type { AreaDraft, Locality, LocationSuggestion } from "../domain/discovery";

type Lookup = {
  places?: LocationSuggestion[];
  error?: "lookupError" | "locationFallback" | "providerFallback";
  pending?: "searching" | "locating";
  approximate?: boolean;
  googleReady?: boolean;
  googleReason?: API["GoogleSuggestions"]["reason"];
  deviceDenied?: boolean;
};

export function useLocalitySearch(language: Language, area: AreaDraft, live: boolean) {
  const [lookup, setLookup] = useState<Lookup>({});
  const generation = useRef(0);
  const session = useRef<{ country: AreaDraft["country"]; id: string } | null>(null);
  const resolution = useRef<AbortController | null>(null);
  const query = area.locality ? "" : area.town.trim();
  const { country } = area;

  useEffect(() => {
    const id = ++generation.current;
    setLookup({});
    if (session.current?.country !== country) session.current = null;
    if (query.length < 2) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      if (id !== generation.current) return;
      setLookup({ pending: "searching" });
      const api = apiFor(language);
      try {
        const places = await api.localities({ country, query }, controller.signal);
        if (id !== generation.current) return;
        if (!live || query.length < 3 || places.length) {
          setLookup({ places });
          return;
        }
        session.current ??= { country, id: randomUUID() };
        const result = await api.googleLocalities({ country, query, session_token: session.current.id }, controller.signal);
        if (id !== generation.current) return;
        if (result.status !== "ready") {
          setLookup({ places: [], googleReason: result.reason,
            error: result.status === "unavailable" ? "providerFallback" : undefined });
          return;
        }
        setLookup({ places: (result.suggestions ?? []).map((place) => ({ ...place, provider: "google" })), googleReady: true });
      } catch {
        if (id === generation.current) setLookup({ error: "lookupError" });
      }
    }, 350);
    return () => {
      clearTimeout(timer);
      controller.abort();
      resolution.current?.abort();
      generation.current += 1;
    };
  }, [country, language, query, live]);

  function reset() {
    resolution.current?.abort();
    generation.current += 1;
    setLookup({});
  }

  async function choose(place: LocationSuggestion, onChoose: (place: Locality) => void) {
    if (!("provider" in place)) {
      reset();
      session.current = null;
      onChoose(place);
      return;
    }
    const token = session.current;
    if (!token || token.country !== country) return;
    const id = ++generation.current;
    const controller = new AbortController();
    resolution.current?.abort();
    resolution.current = controller;
    session.current = null;
    setLookup({ pending: "locating" });
    try {
      const result = await apiFor(language).googleResolve({
        country, id: place.id, session_token: token.id,
      }, controller.signal);
      if (id !== generation.current) return;
      if (result.locality) onChoose(result.locality);
      else setLookup({ error: "providerFallback" });
    } catch {
      if (id === generation.current) setLookup({ error: "providerFallback" });
    }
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
    } catch (failure) {
      if (id === generation.current) setLookup({ error: "locationFallback",
        deviceDenied: live && failure instanceof Error && failure.message === "location_denied" });
    }
  }

  return { ...lookup, choose, locate, reset };
}
