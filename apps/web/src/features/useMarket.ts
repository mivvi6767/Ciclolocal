import { useEffect, useMemo, useRef, useState } from "react";
import type { API, AccessKey, Language } from "@ciclolocal/api-client";
import { businessRequest, marketMode, websiteApi } from "../api/demo";
import { marketCopy } from "../i18n/market";

export function useMarket(language: Language) {
  const api = useMemo(() => websiteApi(language), [language]);
  const text = marketCopy(language);
  const [filters, setFilters] = useState<API["MarketFilter"]>({ mode: marketMode, country: "CR", geography_level: "locality" });
  const [data, setData] = useState<API["MarketOverview"] | null>(null);
  const [reload, setReload] = useState(0);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState<"ask" | "save" | "report" | "export" | null>(null);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [answer, setAnswer] = useState<API["MarketAnswer"] | null>(null);
  const [enhancing, setEnhancing] = useState(false);
  const [reports, setReports] = useState<API["MarketReportSummary"][]>([]);
  const [saved, setSaved] = useState<API["MarketSavedReport"] | null>(null);
  const [recovery, setRecovery] = useState<AccessKey>({ id: "", token: "" });
  const [notice, setNotice] = useState("");
  const mutex = useRef(false);
  const answerRequest = useRef<AbortController | null>(null);
  const saveId = useRef<{ selection: string; id: string } | null>(null);

  useEffect(() => () => answerRequest.current?.abort(), []);

  function resetAnswer() {
    answerRequest.current?.abort();
    answerRequest.current = null;
    setAnswer(null);
    setEnhancing(false);
  }

  function applyScope(scope: API["MarketFilter"]) {
    const { country, region, administrative_area_1, category } = scope;
    if (country === filters.country && (region ?? null) === (filters.region ?? null)
      && (administrative_area_1 ?? null) === (filters.administrative_area_1 ?? null)
      && (category ?? null) === (filters.category ?? null)) return;
    setLoading(true);
    setFilters({ ...filters, country, region, administrative_area_1, category });
  }

  useEffect(() => {
    let current = true;
    setLoading(true);
    setLoadError("");
    if (filters.start && filters.end && filters.start > filters.end) {
      setLoadError(text.rangeError);
      setLoading(false);
      return;
    }
    void businessRequest(api, (token) => api.market(token, filters)).then((result) => {
      if (current) setData(result);
    }).catch((failure) => {
      if (current) setLoadError(failure instanceof Error ? failure.message : text.generic);
    }).finally(() => {
      if (current) setLoading(false);
    });
    return () => { current = false; };
  }, [api, filters, reload, text]);

  async function act(task: typeof working, operation: () => Promise<void>) {
    if (mutex.current) return;
    mutex.current = true;
    setWorking(task);
    setError("");
    setNotice("");
    try {
      await operation();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : text.generic);
    } finally {
      setWorking(null);
      mutex.current = false;
    }
  }

  const currentData = loading || loadError ? null : data;
  return {
    language, filters, data: currentData, enhancing, regionOptions: data?.filters.country === filters.country
      && data?.filters.mode === filters.mode ? data.regions : [], loading, working, loadError, error, answer,
    reports, saved, recovery, notice, setRecovery,
    clearAnswer: resetAnswer, applyScope,
    filter(update: Partial<API["MarketFilter"]>) {
      setLoading(true);
      resetAnswer();
      setFilters((previous) => ({
        ...previous,
        ...(update.country || update.mode ? { region: null, administrative_area_1: null } : {}),
        ...update,
      }));
    },
    retry: () => setReload((value) => value + 1),
    ask(question: string) {
      return act("ask", async () => {
        resetAnswer();
        const request = new AbortController();
        answerRequest.current = request;
        async function loadAnswer(assist: boolean) {
          return businessRequest(api, (token) => api.marketAsk(token, { filters, question, assist }, request.signal));
        }
        let reviewed;
        try {
          reviewed = await loadAnswer(false);
        } catch (failure) {
          if (!request.signal.aborted) throw failure;
          return;
        }
        if (request.signal.aborted) return;
        setAnswer(reviewed);
        const scope = reviewed.filters;
        if (scope && (scope.region || scope.administrative_area_1) && (
          (scope.region ?? null) !== (filters.region ?? null)
          || (scope.administrative_area_1 ?? null) !== (filters.administrative_area_1 ?? null)
        )) applyScope(scope);
        if (reviewed.ai_status !== "ready") return;
        setEnhancing(true);
        void loadAnswer(true).then((response) => {
          if (!request.signal.aborted) setAnswer(response);
        }).catch(() => {
          if (!request.signal.aborted) setAnswer({ ...reviewed, ai_status: "unavailable" });
        }).finally(() => {
          if (!request.signal.aborted) setEnhancing(false);
        });
      });
    },
    save(purpose: API["MarketReportRequest"]["purpose"], opportunity_id?: string) {
      return act("save", async () => {
        if (!currentData) return;
        const selection = { filters: currentData.filters, purpose, opportunity_id };
        const identity = JSON.stringify(selection);
        if (saveId.current?.selection !== identity) saveId.current = { selection: identity, id: crypto.randomUUID() };
        const request = { ...selection, client_request_id: saveId.current.id };
        const result = await businessRequest(api, (token) => api.saveMarketReport(token, request));
        setSaved(result);
        setRecovery({ id: result.id, token: result.token });
        setNotice(text.saved);
        setReports(await businessRequest(api, (token) => api.marketReports(token)));
      });
    },
    list: () => act("report", async () => {
      setReports(await businessRequest(api, (token) => api.marketReports(token)));
    }),
    download(savedId?: string) {
      return act("export", async () => {
        const csv = savedId
          ? savedId === recovery.id && recovery.token
            ? await api.reportCsv(recovery)
            : await businessRequest(api, (token) => api.reportCsv({ id: savedId, token }))
          : await businessRequest(api, (token) => api.marketCsv(token, filters));
        const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
        const link = document.createElement("a");
        link.href = url;
        link.download = "ciclolocal-market.csv";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      });
    },
    open(id?: string) {
      return act("report", async () => {
        const result = id
          ? await businessRequest(api, (token) => api.marketReport({ id, token }))
          : await api.marketReport(recovery);
        setSaved(result);
      });
    },
  };
}

export type Market = ReturnType<typeof useMarket>;
