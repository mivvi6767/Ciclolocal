"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ApiError, type AccessKey, type API, type Language } from "@ciclolocal/api-client";
import { load, loadPlan, resetBusiness, store, websiteApi } from "../api/demo";
import { buildRequest, startDraft, type Group, type SourceDraft } from "../domain/sourcing";
import { dashboardCopyFor } from "../i18n/copy";

type Task = "load" | "compare" | "save" | "open" | "reset";

export function useBusiness(language: Language) {
  const api = useMemo(() => websiteApi(language), [language]);
  const text = dashboardCopyFor(language);
  const [report, setReport] = useState<API["DemandReport"] | null>(null);
  const [lots, setLots] = useState<API["Material"][]>([]);
  const [suppliers, setSuppliers] = useState<API["Supplier"][]>([]);
  const [region, setRegion] = useState("");
  const [category, setCategory] = useState("");
  const [opportunity, setOpportunity] = useState<Group | null>(null);
  const [draft, setDraft] = useState<SourceDraft>(startDraft);
  const [comparison, setComparison] = useState<API["SourcingResult"] | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [saved, setSaved] = useState<API["ProductionPlan"] | null>(null);
  const [savedKey, setSavedKey] = useState<AccessKey | null>(null);
  const [recovery, setRecovery] = useState<AccessKey>({ id: "", token: "" });
  const [busy, setBusy] = useState<Task | null>("load");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [resetting, setResetting] = useState(false);
  const sessionKey = useRef<string | null>(null);
  const requestId = useRef<string | null>(null);
  const active = useRef(false);

  const filtered = report?.groups.filter((group) => (
    (!region || group.region_id === region) && (!category || group.category === category)
  )) ?? [];

  function clearComparison() {
    setComparison(null);
    setSelected([]);
    requestId.current = null;
  }

  async function run(task: Task, action: () => Promise<void>) {
    if (active.current) return;
    active.current = true;
    setBusy(task);
    setError("");
    setNotice("");
    try {
      await action();
    } catch (failure) {
      setError(failure instanceof Error && failure.message === "invalid_number"
        ? text.invalid : failure instanceof Error ? failure.message : text.generic);
    } finally {
      active.current = false;
      setBusy(null);
    }
  }

  async function asBusiness<T>(action: (token: string) => Promise<T>): Promise<T> {
    async function newSession() {
      const current = await api.session("business");
      store("session", current.token);
      return current.token;
    }
    sessionKey.current ??= load("session") ?? await newSession();
    try {
      return await action(sessionKey.current);
    } catch (error) {
      if (!(error instanceof ApiError) || error.status !== 401) throw error;
      sessionKey.current = await newSession();
      return action(sessionKey.current);
    }
  }

  async function loadReport(month?: string) {
    const [next, nextLots, nextSuppliers] = await asBusiness((token) => Promise.all([
      api.demand(token, month), api.materials(token), api.suppliers(token),
    ]));
    setReport(next);
    setLots(nextLots);
    setSuppliers(nextSuppliers);
  }

  function setSavedPlan(key: AccessKey, value: API["ProductionPlan"]) {
    setSaved(value);
    setSavedKey(key);
    setRecovery(key);
    if (!store("plan", JSON.stringify(key))) setNotice(text.storageWarning);
  }

  useEffect(() => {
    void run("load", async () => {
      await loadReport();
      const key = loadPlan();
      if (key) {
        setRecovery(key);
        setSavedPlan(key, await api.reopenSource(key));
      }
    });
  }, []);

  return {
    language, report, lots, suppliers, filtered, region, category, opportunity, draft, comparison, selected, saved, savedKey,
    recovery, busy, error, notice, resetting, setRegion, setCategory, setRecovery, setResetting,
    loadPeriod: (month?: string) => run("load", async () => {
      await loadReport(month);
      setOpportunity(null);
      clearComparison();
    }),
    openOpportunity(group: Group) {
      setOpportunity(group);
      setError("");
      setNotice("");
      clearComparison();
    },
    updateDraft(next: SourceDraft) {
      setDraft(next);
      clearComparison();
    },
    compare: () => run("compare", async () => {
      if (!opportunity) return;
      const payload = buildRequest(opportunity, draft);
      setComparison(await asBusiness((token) => api.source(payload, token)));
      setSelected([]);
    }),
    toggle(id: string) {
      setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
      requestId.current = null;
    },
    save: () => run("save", async () => {
      if (!opportunity || !selected.length) return;
      requestId.current ??= crypto.randomUUID();
      const request = {
        ...buildRequest(opportunity, draft), client_request_id: requestId.current, lot_ids: selected,
      };
      const response = await asBusiness((token) => api.saveSource(request, token));
      setSavedPlan({ id: response.id, token: response.token }, response);
    }),
    reopen: () => run("open", async () => {
      if (!recovery.id.trim() || !recovery.token.trim()) throw new Error(text.needKey);
      const key = { id: recovery.id.trim(), token: recovery.token.trim() };
      setSavedPlan(key, await api.reopenSource(key));
    }),
    reset: () => run("reset", async () => {
      resetBusiness();
      sessionKey.current = null;
      setResetting(false);
      setSaved(null);
      setSavedKey(null);
      setRecovery({ id: "", token: "" });
      setOpportunity(null);
      setRegion("");
      setCategory("");
      setDraft(startDraft);
      clearComparison();
      await loadReport();
    }),
  };
}

export type Business = ReturnType<typeof useBusiness>;
