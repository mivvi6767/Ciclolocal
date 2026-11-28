import { useRef, useState } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";

export function useLocalitySearch(language: Language) {
  const [places, setPlaces] = useState<API["PublicLocality"][] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const generation = useRef(0);

  function reset() {
    generation.current += 1;
    setBusy(false);
    setPlaces(null);
    setError("");
  }

  async function find(input: API["LocalitySearch"]) {
    const id = ++generation.current;
    setBusy(true);
    setPlaces(null);
    setError("");
    try {
      const suggestions = await apiFor(language).localities(input);
      if (id === generation.current) setPlaces(suggestions);
    } catch (failure) {
      if (id === generation.current && failure instanceof Error) setError(failure.message);
    } finally {
      if (id === generation.current) setBusy(false);
    }
  }

  return { places, error, busy, reset, find };
}
