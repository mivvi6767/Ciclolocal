import type { API, Language } from "@ciclolocal/api-client";
import { Notice } from "./primitives";

type Evidence = NonNullable<API["MarketOverview"]["research"]>[number];
const copy = {
  en: {
    heading: "Published market research", periods: "External research uses each source’s reference period and geographic scope. Retail and demand filters apply to their own evidence.",
    notes: "Menstrual access findings", trade: "Bilateral trade observations", programmes: "Documented distribution programmes",
    suppliers: "Product supplier leads", textiles: "Textile supplier leads", tenders: "Institutional procurement",
    prices: "Verified wholesale prices", materials: "Verified material prices",
    noPrices: "No verified wholesale unit prices are available for this country.",
    noMaterials: "No verified material prices are available for this country.",
    empty: "No reviewed sources are available for this view.",
    noTrade: "No eligible bilateral trade observations are available for this country in this workspace.",
    period: "Reference period", checked: "Checked", updated: "Source updated", unknown: "Undated",
    source: "Source", value: "Value", observation: "Observation", history: "Source details and earlier periods",
    published: "Published evidence", lead: "Unconfirmed lead", reuse: "Noncommercial prototype reuse",
    sourceTerms: "Source terms", people: "people",
    regionalPopulation: "Population by area",
    sampleHeading: "Fictional economic indicators", samplePeriods: "Illustrative figures for the selected country. The scenario has its own reference periods.",
    sampleEvidence: "Fictional evidence", samplePrices: "Sample wholesale quotes", sampleMaterials: "Sample material quotes",
    action: "Contact the organizations about current eligibility, service areas and capacity before proposing distribution.",
  },
  es: {
    heading: "Investigación de mercado publicada", periods: "La investigación externa usa el período y alcance geográfico de cada fuente. Los filtros de oferta y demanda se aplican a sus propios datos.",
    notes: "Hallazgos sobre el acceso menstrual", trade: "Observaciones de comercio bilateral", programmes: "Programas de distribución documentados",
    suppliers: "Contactos de proveedores de productos", textiles: "Contactos de proveedores textiles", tenders: "Compras institucionales",
    prices: "Precios mayoristas verificados", materials: "Precios de materiales verificados",
    noPrices: "Este país aún no tiene precios mayoristas unitarios verificados.",
    noMaterials: "Este país aún no tiene precios de materiales verificados.",
    empty: "Aún no hay fuentes revisadas para esta vista.",
    noTrade: "En este espacio aún no hay observaciones de comercio bilateral aptas para este país.",
    period: "Período de referencia", checked: "Revisión", updated: "Actualización de la fuente", unknown: "Sin fecha",
    source: "Fuente", value: "Valor", observation: "Observación", history: "Detalles y períodos anteriores",
    published: "Evidencia publicada", lead: "Contacto por confirmar", reuse: "Reutilización en prototipo no comercial",
    sourceTerms: "Condiciones de la fuente", people: "personas",
    regionalPopulation: "Población por zona",
    sampleHeading: "Indicadores económicos ficticios", samplePeriods: "Cifras ilustrativas del país seleccionado. El escenario usa sus propios períodos de referencia.",
    sampleEvidence: "Evidencia ficticia", samplePrices: "Cotizaciones mayoristas ficticias", sampleMaterials: "Cotizaciones ficticias de materiales",
    action: "Consulta la elegibilidad, las zonas de servicio y la capacidad actuales antes de proponer una distribución.",
  },
} satisfies Record<Language, Record<string, string>>;

function value(row: Evidence, language: Language) {
  if (row.amount == null) return null;
  const amount = new Intl.NumberFormat(language, { maximumFractionDigits: row.unit === "people" ? 0 : 2 })
    .format(Number(row.amount));
  const units = { people: copy[language].people, percent: "%", USD_2015: "USD (2015)" };
  const unit = row.unit in units ? units[row.unit as keyof typeof units] : row.unit;
  return amount + " " + unit;
}

function identity(row: Evidence) {
  return [row.code, row.reference_period, row.source_url].join("|");
}

function EvidenceSource({ row }: { row: Evidence }) {
  return row.source_url ? <a href={row.source_url} target="_blank" rel="noreferrer">{row.source}</a> : <>{row.source}</>;
}

export function EvidenceList({ rows, language }: { rows: Evidence[]; language: Language }) {
  const t = copy[language];
  return <ul className="market-research-list">
    {rows.map((row) => <li key={identity(row)}>
      <strong>{row.label[language]}</strong>
      {row.amount != null && <p className="market-research-value">{value(row, language)}</p>}
      <p className="meta">{row.geography[language]} · {row.reference_period ?? t.unknown} · {row.is_sample ? t.sampleEvidence : row.verification === "lead" ? t.lead : t.published}</p>
      <p>{row.note[language]}</p>
      <p className="meta">{row.limitation[language]}</p>
      <p className="meta">
        <EvidenceSource row={row} /> · {t.checked} {row.observed_on}
        {row.source_updated_on && <> · {t.updated} {row.source_updated_on}</>}
        {row.noncommercial_only && <> · {t.reuse}</>}
        {row.license_url && <> · <a href={row.license_url} target="_blank" rel="noreferrer">{t.sourceTerms}</a></>}
      </p>
    </li>)}
  </ul>;
}

function Section({ title, rows, language, empty }: {
  title: string; rows: Evidence[]; language: Language; empty?: string;
}) {
  return <section className="panel market-research-panel">
    <h3>{title}</h3>
    {rows.length ? <EvidenceList rows={rows} language={language} /> : <p>{empty ?? copy[language].empty}</p>}
  </section>;
}

const highlights = ["SP.POP.TOTL", "SI.POV.NAHC", "FP.CPI.TOTL.ZG", "SH.STA.BASS.ZS"];

function latestIndicators(rows: Evidence[]) {
  const latest = new Map<string, Evidence>();
  for (const row of rows) {
    const previous = latest.get(row.code);
    if (!previous || (row.reference_period ?? "") > (previous.reference_period ?? "")) latest.set(row.code, row);
  }
  return [...latest.values()];
}

function RegionalPopulation({ rows, language }: { rows: Evidence[]; language: Language }) {
  if (!rows.length) return null;
  const t = copy[language];
  const current = [...rows].sort((a, b) => (b.reference_period ?? "").localeCompare(a.reference_period ?? ""))[0];
  const comparable = rows.filter((row) =>
    row.reference_period === current.reference_period && row.source_url === current.source_url);
  const max = Math.max(1, ...comparable.map((row) => Number(row.amount)));
  return <section className="panel market-research-panel">
    <h3>{t.regionalPopulation} · {current.reference_period}</h3>
    <ul className="market-research-chart">
      {comparable.map((row) => <li key={identity(row)}>
        <span>{row.geography[language]}</span>
        <strong>{value(row, language)}</strong>
        <span className="market-research-bar" aria-hidden="true">
          <span style={{ width: (100 * Number(row.amount) / max) + "%" }} />
        </span>
      </li>)}
    </ul>
    <p className="meta">{current.limitation[language]}</p>
    <p className="meta"><EvidenceSource row={current} />
      {" · "}{t.checked} {current.observed_on}{current.noncommercial_only && <> · {t.reuse}</>}</p>
  </section>;
}

export function RegionalEvidence({ data, language, view }: {
  data: API["MarketOverview"]; language: Language;
  view: "overview" | "economics" | "wholesale" | "sourcing" | "opportunities";
}) {
  const t = copy[language];
  const records = data.research ?? [];
  const sample = data.filters.mode === "demo";
  if (sample && !records.length) {
    return view === "economics" || view === "wholesale" ? <Notice>{t.empty}</Notice> : null;
  }
  const rows = (kind: Evidence["kind"]) => records.filter((row) => row.kind === kind);
  if (view === "overview" || view === "economics") {
    const indicators = rows("indicator");
    const latest = latestIndicators(indicators.filter((row) => row.geography.en === "National"));
    const visible = view === "overview" ? highlights.flatMap((code) => latest.filter((row) => row.code === code)) : latest;
    return <>
      <section className="panel market-research-panel">
        <h3>{sample ? t.sampleHeading : t.heading}</h3>
        <p className="meta">{sample ? t.samplePeriods : t.periods}</p>
        {visible.length ? <dl className="market-research-metrics">
          {visible.map((row) => <div key={identity(row)}>
            <dt>{row.label[language]}</dt>
            <dd>{value(row, language)} <small className="meta">{row.reference_period}</small></dd>
            <dd className="meta"><EvidenceSource row={row} /></dd>
          </div>)}
        </dl> : <p>{t.empty}</p>}
        {view === "economics" && !!indicators.length && <details className="market-details">
          <summary>{t.history}</summary><EvidenceList rows={indicators} language={language} />
        </details>}
      </section>
      {view === "economics" && <>
        <RegionalPopulation rows={latestIndicators(indicators.filter((row) =>
          row.geography.en !== "National" && row.unit === "people"))} language={language} />
        <Section title={t.notes} rows={rows("finding")} language={language} />
        <Section title={t.trade} rows={rows("trade")} language={language} empty={t.noTrade} />
      </>}
    </>;
  }
  if (view === "wholesale" || view === "sourcing") {
    const sourcing = view === "sourcing";
    return <>
      <Section title={sourcing ? t.textiles : t.suppliers} language={language}
        rows={rows("supplier").filter((row) => (row.supplier_focus === "textile") === sourcing)} />
      <Section title={sourcing ? (sample ? t.sampleMaterials : t.materials) : (sample ? t.samplePrices : t.prices)}
        rows={rows(sourcing ? "material" : "wholesale")}
        language={language} empty={sourcing ? t.noMaterials : t.noPrices} />
      {!sourcing && <Section title={t.tenders} rows={rows("procurement")} language={language} />}
    </>;
  }
  return <>
    <Section title={t.programmes} rows={rows("programme")} language={language} />
    <Section title={t.notes} rows={rows("finding")} language={language} />
    {!sample && !!rows("programme").length && <p className="meta">{t.action}</p>}
  </>;
}
