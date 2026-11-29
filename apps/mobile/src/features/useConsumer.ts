import { useEffect, useMemo, useRef, useState } from "react";
import { randomUUID } from "expo-crypto";
import { Platform } from "react-native";
import { type AccessKey, type API, type Language } from "@ciclolocal/api-client";
import { apiFor, consumerSession, forgetDemo, initialLanguage, pinPlan, read, store } from "../api/demo";
import { countryCurrency, defaultArea, defaultBudget } from "../domain/discovery";
import { initialDraft, preferences, type Draft, type View } from "../domain/form";
import { copy } from "../i18n/copy";
import { inputError } from "../i18n/discovery";
import { useGuide } from "./useGuide";

type Task = "match" | "save" | "open" | "consent" | "reset";

export function useConsumer() {
  const [language, setLanguage] = useState<Language>("es");
  const [view, setView] = useState<View>("search");
  const [draft, setDraft] = useState<Draft>(initialDraft);
  const [catalog, setCatalog] = useState<API["Catalog"] | null>(null);
  const [matches, setMatches] = useState<API["Recommendations"] | null>(null);
  const [plan, setPlan] = useState<API["ConsumerPlan"] | null>(null);
  const [planKey, setPlanKey] = useState<AccessKey | null>(null);
  const [recovery, setRecovery] = useState<AccessKey>({ id: "", token: "" });
  const [dismissed, setDismissed] = useState(false);
  const [busy, setBusy] = useState<Task | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [resetting, setResetting] = useState(false);
  const requestId = useRef<string | null>(null);
  const sessionKey = useRef<string | null>(null);
  const active = useRef(false);
  const api = useMemo(() => apiFor(language), [language]);
  const guide = useGuide(language, draft.area, draft.budget);
  const text = copy(language);

  async function fetchCatalog(locale: Language) {
    try {
      setCatalog(await apiFor(locale).catalog({ limit: 1 }));
    } catch {
      // Existing plans can display the region ID until catalogue metadata is available.
    }
  }

  function showPlan(key: AccessKey, saved: API["ConsumerPlan"]) {
    setPlanKey(key);
    setPlan(saved);
    setView("plan");
    setDismissed(false);
  }

  useEffect(() => {
    let mounted = true;
    async function initialize() {
      const locale = await initialLanguage();
      if (!mounted) return;
      setLanguage(locale);
      void fetchCatalog(locale);
      const key = await read<AccessKey>("plan");
      if (key && mounted && !active.current) {
        active.current = true;
        setRecovery(key);
        setView("plan");
        setBusy("open");
        try {
          const saved = await apiFor(locale).reopen(key);
          if (mounted) showPlan(key, saved);
        } catch (failure) {
          if (mounted && failure instanceof Error) setError(failure.message);
        } finally {
          active.current = false;
          if (mounted) setBusy(null);
        }
      }
    }
    void initialize();
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    if (Platform.OS === "web") document.documentElement.lang = language;
  }, [language]);

  async function run(task: Task, action: () => Promise<void>) {
    if (active.current) return;
    active.current = true;
    setBusy(task);
    setError("");
    setNotice("");
    try {
      await action();
    } catch (failure) {
      setError(inputError(language, failure, text.retry));
    } finally {
      active.current = false;
      setBusy(null);
    }
  }

  function updateDraft(next: Draft) {
    setDraft(next);
    setMatches(null);
    requestId.current = null;
    setError("");
    setNotice("");
  }

  return {
    language, view, draft, catalog, matches, guide,
    plan, planKey, recovery, dismissed, busy, notice, error, resetting,
    setLanguage(next: Language) {
      setLanguage(next);
      guide.clear();
      setError("");
      setNotice("");
      void store("language", next);
    },
    changeView(next: View) {
      setView(next);
      setNotice("");
      setError("");
    },
    updateDraft,
    discoverFromGuide(category?: API["Listing"]["category"] | null) {
      updateDraft({ ...draft, categories: category ? [category] : [], discovery_channel: "assistant" });
      setView("search");
    },
    planForListing(item: API["Listing"]) {
      const region = catalog?.regions.find((entry) => entry.id === item.region_id);
      updateDraft({
        ...draft,
        area: region ? { ...defaultArea, town: region.name + ", Guanacaste", radius: null } : draft.area,
        budget: region && draft.area.country !== "CR" ? defaultBudget("CR") : draft.budget,
        display_currency: region && draft.area.country !== "CR" ? countryCurrency("CR") : draft.display_currency,
        categories: [item.category],
        discovery_channel: null,
        product_preference: "either",
        absorbency: null,
        size: null,
        pickup: item.pickup_available === false && item.delivery === true ? "delivery_only" : "local",
      });
      setView("search");
    },
    setRecovery,
    setResetting,
    match: () => run("match", async () => {
      setMatches(await api.recommend(preferences(draft)));
    }),
    save: () => run("save", async () => {
      const input = preferences(draft);
      const locality = matches?.coverage?.locality;
      if (input.access_area && locality && matches?.coverage?.location_provider === "osm") {
        input.access_area = { ...input.access_area, locality_id: locality.id, query: null };
      }
      requestId.current ??= randomUUID();
      sessionKey.current ??= await consumerSession(api);
      const saved = await api.save({ client_request_id: requestId.current, preferences: input }, sessionKey.current);
      const key = { id: saved.id, token: saved.token };
      showPlan(key, saved);
      setRecovery(key);
      if (!await pinPlan(key)) setNotice(text.savedDeviceError);
    }),
    reopen: () => run("open", async () => {
      if (!recovery.id.trim() || !recovery.token.trim()) throw new Error(text.missingKey);
      const key = { id: recovery.id.trim(), token: recovery.token.trim() };
      const saved = await api.reopen(key);
      showPlan(key, saved);
      if (!await pinPlan(key)) setNotice(text.savedDeviceError);
    }),
    decline() {
      setDismissed(true);
      setNotice(text.decline);
    },
    consent: () => run("consent", async () => {
      if (!plan || !planKey) return;
      if (plan.demand_id) {
        await api.withdraw(plan.demand_id, planKey.token);
        setPlan({ ...plan, demand_id: null });
        setNotice(text.consentRemoved);
      } else {
        const receipt = await api.contribute(planKey);
        setPlan({ ...plan, demand_id: receipt.id });
        setNotice(text.consentSaved);
      }
    }),
    reset: () => run("reset", async () => {
      await forgetDemo();
      requestId.current = sessionKey.current = null;
      setResetting(false);
      setPlan(null);
      setPlanKey(null);
      setRecovery({ id: "", token: "" });
      guide.clear();
      updateDraft(initialDraft);
      setView("search");
    }),
  };
}

export type Consumer = ReturnType<typeof useConsumer>;
