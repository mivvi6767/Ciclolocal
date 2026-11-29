import type { components, paths } from "./schema";

export type API = components["schemas"] & {
  Preferences: components["schemas"]["Preferences-Input"];
  SourcingRequest: paths["/api/v1/sourcing"]["post"]["requestBody"]["content"]["application/json"];
};
export type Language = "es" | "en";
export type AccessKey = { id: string; token: string };
export type CatalogueQuery = NonNullable<paths["/api/v1/products"]["get"]["parameters"]["query"]>;

export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export function client(origin: string, language: Language) {
  const unavailable = language === "es" ? "No pudimos conectar. Intenta de nuevo." : "Couldn’t connect. Try again.";

  async function request<T>(path: string, options: {
    method?: string; token?: string; body?: unknown; signal?: AbortSignal; text?: boolean; timeout?: number;
  } = {}): Promise<T> {
    const headers: Record<string, string> = { "Accept-Language": language };
    if (options.token) headers.Authorization = "Bearer " + options.token;
    if (options.body !== undefined) headers["Content-Type"] = "application/json";
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), options.timeout ?? 25_000);
    const abort = () => controller.abort();
    if (options.signal?.aborted) abort();
    options.signal?.addEventListener("abort", abort, { once: true });
    try {
      const result = await fetch(origin.replace(/\/$/, "") + "/api/v1" + path, {
        headers,
        method: options.method || "GET",
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
        signal: controller.signal,
      });
      if (result.status === 204) return undefined as T;
      if (result.ok && options.text) return await result.text() as T;
      const data = await result.json();
      if (!result.ok) {
        throw new ApiError(result.status, data.error?.code ?? "unavailable", data.error?.message ?? unavailable);
      }
      return data as T;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError(0, "unavailable", unavailable);
    } finally {
      clearTimeout(timer);
      options.signal?.removeEventListener("abort", abort);
    }
  }

  const get = <T>(path: string, token?: string) => request<T>(path, { token });
  const post = <T>(path: string, body: unknown, token?: string) => request<T>(path, { method: "POST", body, token });
  const byId = (id: string) => "/" + encodeURIComponent(id.trim());
  function marketQuery(filters: API["MarketFilter"]) {
    const query = new URLSearchParams();
    for (const [name, value] of Object.entries(filters)) {
      if (value != null && value !== "") query.set(name, String(value));
    }
    return query;
  }
  return {
    catalog: (filters: CatalogueQuery = {}) => {
      const query = Object.entries(filters)
        .filter(([, value]) => value !== undefined)
        .flatMap(([name, value]) => (Array.isArray(value) ? value : [value])
          .map((item) => encodeURIComponent(name) + "=" + encodeURIComponent(String(item))))
        .join("&");
      return get<API["Catalog"]>("/products" + (query ? "?" + query : ""));
    },
    offerPriceHistory: (id: string, signal?: AbortSignal) =>
      request<API["OfferPriceObservation"][]>("/listings" + byId(id) + "/price-history", { signal }),
    session: (role: API["SessionRequest"]["role"]) => post<API["SessionCreated"]>("/sessions", { role }),
    recommend: (input: API["Preferences"]) => post<API["Recommendations"]>("/recommendations", input),
    assist: (message: string) => post<API["ChatResult"]>("/chat", { message }),
    localities: (body: API["LocalitySearch"], signal?: AbortSignal) =>
      request<API["PublicLocality"][]>("/localities/search", { method: "POST", body, signal }),
    submitLocality: (body: API["LocalitySearch"]) => post<API["SubmittedLocality"]>("/localities/submit", body),
    googleLocalities: (body: API["GoogleSearch"], signal: AbortSignal) =>
      request<API["GoogleSuggestions"]>("/localities/google", { method: "POST", body, signal }),
    googleResolve: (body: API["GoogleChoice"], signal: AbortSignal) =>
      request<API["GoogleResolution"]>("/localities/google/resolve", { method: "POST", body, signal }),
    retailerLocations: (body: API["GeoSearch"]) => post<API["BranchSearchResult"]>("/retailer-locations/search", body),
    nearbyRetailers: (body: API["NearbyArea"]) => post<API["NearbyRetailer"][]>("/retailers/nearby", body),
    community: (country: API["AccessArea"]["country"], locality?: string, radius?: number) =>
      get<API["Directory"]>("/community-resources?country=" + country +
        (locality ? "&locality_id=" + encodeURIComponent(locality) : "") +
        (locality && radius ? "&radius_km=" + radius : "")),
    partnership: (body: API["PartnershipRequest"]) => post<API["PartnershipReceipt"]>("/partnership-inquiries", body),
    reverseLocality: (input: API["LocalityReverse"]) => post<API["PublicLocality"] | null>("/localities/reverse", input),
    guide: (input: API["GuideRequest"]) => post<API["GuideResponse"]>("/guide", input),
    save: (input: API["ConsumerPlanRequest"], token: string) => post<API["ConsumerPlanCreated"]>("/plans", input, token),
    reopen: (key: AccessKey) => get<API["ConsumerPlan"]>("/plans" + byId(key.id), key.token.trim()),
    contribute: (key: AccessKey) => post<API["DemandReceipt"]>("/demand", { plan_id: key.id, consent: true }, key.token),
    withdraw: (id: string, token: string) => request<void>("/demand" + byId(id), { method: "DELETE", token }),
    demand: (token: string, month?: string) => get<API["DemandReport"]>(
      "/analytics/demand" + (month ? "?period=" + encodeURIComponent(month) : ""), token,
    ),
    market: (token: string, filters: API["MarketFilter"]) =>
      get<API["MarketOverview"]>("/analytics/overview?" + marketQuery(filters), token),
    marketCsv: (token: string, filters: API["MarketFilter"]) =>
      request<string>("/analytics/export?" + marketQuery(filters), { token, text: true }),
    reportCsv: (key: AccessKey) =>
      request<string>("/reports" + byId(key.id) + "/export", { token: key.token.trim(), text: true }),
    marketAsk: (token: string, input: API["MarketQuestion"], signal?: AbortSignal) =>
      request<API["MarketAnswer"]>("/analytics/assistant", {
        method: "POST", body: input, token, signal, timeout: input.assist === false ? 25_000 : 65_000,
      }),
    marketReports: (token: string) => get<API["MarketReportSummary"][]>("/reports", token),
    saveMarketReport: (token: string, input: API["MarketReportRequest"]) =>
      post<API["MarketReportCreated"]>("/reports", input, token),
    marketReport: (key: AccessKey) => get<API["MarketSavedReport"]>("/reports" + byId(key.id), key.token.trim()),
    materials: (token: string) => get<API["Material"][]>("/materials", token),
    suppliers: (token: string) => get<API["Supplier"][]>("/suppliers", token),
    source: (input: API["SourcingRequest"], token: string) => post<API["SourcingResult"]>("/sourcing", input, token),
    saveSource: (input: API["ProductionPlanRequest"], token: string) =>
      post<API["ProductionPlanCreated"]>("/production-plans", input, token),
    reopenSource: (key: AccessKey) => get<API["ProductionPlan"]>("/production-plans" + byId(key.id), key.token.trim()),
  };
}

export function currency(amount: number | string | null | undefined, language: Language, unknown: string) {
  return amount == null ? unknown : new Intl.NumberFormat(language === "es" ? "es-CR" : "en-CR", {
    style: "currency", currency: "CRC", maximumFractionDigits: 2,
  }).format(Number(amount));
}

export function dateLabel(date: string | null | undefined, language: Language, unknown: string) {
  if (!date) return unknown;
  return new Intl.DateTimeFormat(language === "es" ? "es-CR" : "en-CR", {
    dateStyle: "medium", timeZone: "America/Costa_Rica",
  }).format(new Date(date.length === 10 ? date + "T12:00:00Z" : date));
}
