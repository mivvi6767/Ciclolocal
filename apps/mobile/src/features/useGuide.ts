import { useRef, useState } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { apiFor } from "../api/demo";
import { copy } from "../i18n/copy";
import { areaInput, budgetInput, type AreaDraft, type BudgetDraft } from "../domain/discovery";

type Turn = { question: string; answer?: API["GuideResponse"]; error?: string };

export function useGuide(language: Language, area: AreaDraft, budget: BudgetDraft) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const generation = useRef(0);
  const working = useRef(false);
  const context = useRef<API["GuideRequest"]["product_context"]>(null);

  async function send(question: string, retry = false) {
    const message = question.trim();
    if (!message || working.current) return;
    const id = ++generation.current;
    working.current = true;
    setBusy(true);
    setTurns((previous) => [...(retry ? previous.slice(0, -1) : previous), { question: message }]);
    try {
      let amount: API["GuideRequest"]["budget_input"];
      try {
        amount = budgetInput(budget);
      } catch {
        amount = undefined;
      }
      const answer = await apiFor(language).guide({ message, country: area.country, product_context: context.current,
        access_area: areaInput(area),
        budget_input: amount,
      });
      if (id !== generation.current) return;
      context.current = answer.product_context;
      setTurns((previous) => [...previous.slice(0, -1), { question: message, answer }]);
    } catch (failure) {
      if (id !== generation.current) return;
      const error = failure instanceof Error ? failure.message : copy(language).retry;
      setTurns((previous) => [...previous.slice(0, -1), { question: message, error }]);
    } finally {
      if (id === generation.current) {
        working.current = false;
        setBusy(false);
      }
    }
  }

  function clear() {
    generation.current += 1;
    context.current = null;
    working.current = false;
    setBusy(false);
    setTurns([]);
  }

  return { turns, send, busy, clear };
}

export type GuideModel = ReturnType<typeof useGuide>;
