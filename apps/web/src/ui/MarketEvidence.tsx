import type { API, Language } from "@ciclolocal/api-client";
import { dashboardTerm } from "../i18n/copy";
import { marketCopy } from "../i18n/market";
import { Badge, Table } from "./primitives";

export function monthLabel(month: string | null | undefined, language: Language) {
  return month ? new Intl.DateTimeFormat(language, { month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(month + "-01T12:00:00Z")) : "—";
}

export function money(value: number | string, currency: string, language: Language) {
  return new Intl.NumberFormat(language, {
    style: "currency", currency, currencyDisplay: "code", maximumFractionDigits: 4,
  }).format(Number(value));
}

export function Metrics({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  const keys = ["requests", "suitable", "without_suitable", "match_rate", "listings", "distinct_products",
    "retailers", "retailer_locations", "participating_localities", "verified_stock_listings", "current_prices", "dated_prices"] as const;
  const format = new Intl.NumberFormat(language, { maximumFractionDigits: 1 });
  const available = keys.filter((key) => data.metrics[key] != null);
  const missing = keys.filter((key) => data.metrics[key] == null);
  return <>
    {!!available.length && <dl className="market-kpis">
      {available.map((key) => <div className="market-kpi" key={key}>
        <dt>{text[key]}</dt>
        <dd>{format.format(data.metrics[key]!) + (key === "match_rate" ? "%" : "")}</dd>
      </div>)}
    </dl>}
    {!!missing.length && <details className="market-details market-missing">
      <summary>{language === "en" ? "Metrics unavailable for this selection" : "Indicadores sin datos para esta selección"}</summary>
      <ul>{missing.map((key) => <li key={key}>{text[key]}</li>)}</ul>
    </details>}
  </>;
}

export function Chart({ title, rows, language, trend = false }: {
  title: string; rows: Array<{ id: string; label: string; requests: number; month?: string }>; language: Language; trend?: boolean;
}) {
  const text = marketCopy(language);
  const total = new Intl.NumberFormat(language);
  const peak = Math.max(1, ...rows.map((row) => row.requests));
  const months = trend ? rows.map(({ month }) => {
    const [year, part] = month!.split("-").map(Number);
    return year * 12 + part;
  }) : [];
  const span = (months.at(-1) ?? 0) - (months[0] ?? 0);
  const points = trend && rows.map(({ requests }, index) => [
    span ? 12 + 264 * (months[index] - months[0]) / span : 144, 88 - 76 * requests / peak,
  ]);
  return <section className="panel market-chart">
    <h3>{title}</h3>
    {!rows.length ? <p className="meta">{text.chartEmpty}</p> : <>
      {points ? <div className="market-trend">
        <svg viewBox="0 0 288 100" aria-hidden="true" focusable="false">
          <path d="M12 88H276 M12 50H276 M12 12H276" className="market-gridlines" />
          <path className="market-series" d={points.map(([x, y], index) =>
            `${months[index] - months[index - 1] === 1 ? "L" : "M"}${x} ${y}`).join(" ")} />
          {points.map(([x, y], index) => <circle key={rows[index].id} cx={x} cy={y} r="2.5" />)}
        </svg>
        <p className="meta">{rows[0].label} · {total.format(rows[0].requests)}
          {rows.length > 1 && <> / {rows.at(-1)!.label} · {total.format(rows.at(-1)!.requests)}</>}</p>
      </div> : <ul className="market-bars">
        {rows.map((row) => <li key={row.id}>
          <span>{row.label}</span><strong>{total.format(row.requests)}</strong>
          <div className="market-bar" aria-hidden="true"><span style={{ width: (100 * row.requests / peak) + "%" }} /></div>
        </li>)}
      </ul>}
      <details className="market-details">
        <summary>{text.table}</summary>
        <Table label={title} headers={[title, text.visualLabel]}>
          {rows.map((row) => <tr key={row.id}><th scope="row">{row.label}</th><td>{total.format(row.requests)}</td></tr>)}
        </Table>
      </details>
    </>}
  </section>;
}

export function DemandCharts({ data, language, compact = false }: {
  data: API["MarketOverview"]; language: Language; compact?: boolean;
}) {
  const text = marketCopy(language);
  const outcomes = data.outcomes;
  const rows = outcomes ? Object.entries(outcomes).map(([id, requests]) => ({
    id, requests, label: id === "unknown" ? text.unknownOutcome
      : text[id as NonNullable<API["Recommendations"]["discovery_outcome"]>],
  })) : [];
  return <div className="market-columns">
    <Chart language={language} title={text.trends} trend
      rows={data.trends.map((row) => ({ ...row, month: row.label, label: monthLabel(row.label, language) }))} />
    <Chart language={language} title={text.categories}
      rows={data.categories.map((row) => ({ ...row, label: dashboardTerm(language, row.label) }))} />
    {!compact && <>
      <Chart language={language} title={text.geography} rows={data.geography} />
      {outcomes ? <Chart language={language} title={text.outcomes} rows={rows} /> : <section className="panel market-chart">
        <h3>{text.outcomes}</h3><p className="meta">{data.metrics.requests == null ? text.chartEmpty : text.withheld}</p>
      </section>}
    </>}
  </div>;
}

export function GeographyCoverage({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  const title = language === "en" ? "Demand and observed coverage by area" : "Demanda y cobertura observada por zona";
  if (!data.geographic_coverage?.length) return null;
  return <section className="panel">
    <h3>{title}</h3>
    <Table label={title} headers={[language === "en" ? "Area" : "Zona", text.requests, text.without_suitable,
      text.outside_budget, text.listings, text.retailer_locations, text.assistance]}>
      {data.geographic_coverage.map((row) => <tr key={row.id}>
        <th scope="row">{row.name}</th><td>{row.requests ?? text.unknown}</td>
        <td>{row.unmatched ?? text.unknown}</td><td>{row.outside_budget ?? text.unknown}</td>
        <td>{row.observed_listings ?? text.unknown}</td><td>{row.retailer_locations ?? text.unknown}</td>
        <td>{row.assistance ?? text.unknown}</td>
      </tr>)}
    </Table>
  </section>;
}

function budgetLabel(row: API["BudgetCount"], language: Language) {
  const text = marketCopy(language);
  if (row.band === "free") return row.currency + " · " + text.free;
  if (row.band === "low" && row.maximum_exclusive != null) {
    return text.below + " " + money(row.maximum_exclusive, row.currency, language);
  }
  return text.from + " " + money(row.minimum ?? 0, row.currency, language)
    + (row.maximum_exclusive == null ? "" : " · " + text.below + " " + money(row.maximum_exclusive, row.currency, language));
}

export function Affordability({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  const outcomes = data.outcomes;
  return <section className="panel">
    <h3>{text.budget}</h3>
    {outcomes && <dl className="market-facts">
      <div><dt>{text.suitable}</dt><dd>{outcomes.suitable ?? 0}</dd></div>
      <div><dt>{text.outside_budget}</dt><dd>{outcomes.outside_budget ?? 0}</dd></div>
      <div><dt>{text.limited_coverage}</dt><dd>{outcomes.limited_coverage ?? 0}</dd></div>
    </dl>}
    <BudgetMedian data={data} language={language} />
    {data.budgets.length ? <Table label={text.budget} headers={[text.currency, text.range, text.requests]}>
      {data.budgets.map((row) => <tr key={row.currency + row.band}>
        <th scope="row">{row.currency}</th>
        <td>{budgetLabel(row, language)}</td>
        <td>{row.requests}</td>
      </tr>)}
    </Table> : <p className="meta">{data.metrics.requests ? text.withheld : text.chartEmpty}</p>}
    {!!data.affordability_gaps?.length && <section className="market-evidence-section">
      <h4>{text.affordabilityGaps}</h4>
      <p className="meta">{text.affordabilityLimits}</p>
      <Table label={text.affordabilityGaps} headers={[text.locality, text.category, text.range, text.requests, text.priceMinimum]}>
        {data.affordability_gaps.map((row) => <tr key={[row.region.id, row.category, row.budget.currency, row.budget.band].join(":")}>
          <th scope="row">{row.region.name}</th><td>{dashboardTerm(language, row.category)}</td>
          <td>{budgetLabel(row.budget, language)}</td><td>{row.budget.requests}</td>
          <td>{money(row.lowest_pack_price, row.budget.currency, language)}</td>
        </tr>)}
      </Table>
    </section>}
    <Prices data={data} language={language} />
  </section>;
}

export function BudgetMedian({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  return <dl className="market-facts">
    <div><dt>{text.medianBudget}</dt>
      {(data.median_budget_bands ?? []).length ? data.median_budget_bands?.map((row) =>
        <dd key={row.currency}>{budgetLabel(row, language)}</dd>)
        : <dd>{text.unknown}</dd>}
    </div>
  </dl>;
}

export function Prices({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  return <details className="market-details">
    <summary>{text.prices}</summary>
    <p className="meta">{text.compatible}</p>
    {data.prices.length ? <Table label={text.prices}
      headers={[text.category, text.pack, text.priceMinimum, text.priceMaximum, text.listings]}>
      {data.prices.map((row) => <tr key={[row.category, row.currency, row.pack_quantity, row.unit_kind].join(":")}>
        <th scope="row">{dashboardTerm(language, row.category)}</th><td>{row.pack_quantity}</td>
        <td>{money(row.minimum, row.currency, language)}</td><td>{money(row.maximum, row.currency, language)}</td>
        <td>{row.observations}</td>
      </tr>)}
    </Table> : <p className="meta">{text.limited}</p>}
  </details>;
}

export function SupplyTable({ rows, language, label }: {
  rows: API["SupplyEvidence"][]; language: Language; label?: string;
}) {
  const text = marketCopy(language);
  return <Table label={label ?? text.sources} headers={[text.product, text.type, text.locality, text.range, text.stock, text.source]}>
    {rows.map((row) => <tr key={row.id}>
      <th scope="row">{row.name[language]}{row.retailer && <span className="stack-meta">{row.retailer}</span>}</th>
      <td>{text[row.kind]}<span className="stack-meta">{text[row.scope]}</span>
        {row.access && <span className="stack-meta">{text[row.access]}</span>}</td>
      <td>{row.region?.name ?? text.unknown}</td>
      <td>{row.price == null || !row.currency ? text.unknown : money(row.price, row.currency, language)}
        {row.pack_quantity && <span className="stack-meta">{text.pack} · {row.pack_quantity}</span>}</td>
      <td>{row.stock === "unknown" ? text.stockUnknown : text[row.stock]}
        {row.availability && <span className="stack-meta">{text[row.availability]}</span>}
        {row.stock_units != null && <span className="stack-meta">{text.units} · {row.stock_units}</span>}
        {row.stock_observed_at && <span className="stack-meta">{text.stockDate} · {row.stock_observed_at}</span>}</td>
      <td>{row.source_url ? <a href={row.source_url}>{row.source}</a> : row.source}
        <span className="stack-meta">{text.observation} · {row.observed_at ?? text.unknown}</span></td>
    </tr>)}
  </Table>;
}

export function SupplyPanel({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  return <section className="panel">
    <h3>{text.supply}</h3>
    {data.supply_limited && <p className="meta">{text.limited}</p>}
    <dl className="market-facts">
      {(["listings", "retailer_locations", "verified_stock_listings", "participating_localities"] as const).map((key) =>
        <div key={key}><dt>{text[key]}</dt><dd>{data.metrics[key] ?? text.unknown}</dd></div>)}
    </dl>
    <Prices data={data} language={language} />
    {!!data.assortment?.length && <section className="market-evidence-section">
      <h4>{text.assortment}</h4>
      <Table label={text.assortment} headers={[text.retailers, text.distinct_products, text.listings, text.categories]}>
        {data.assortment.map((row) => <tr key={row.retailer}>
          <th scope="row">{row.retailer}</th><td>{row.products ?? text.unknown}</td>
          <td>{row.listings}</td>
          <td>{row.categories.map((id) => dashboardTerm(language, id)).join(", ") || text.unknown}</td>
        </tr>)}
      </Table>
    </section>}
    {!!data.supply.length && <details className="market-details">
      <summary>{text.sources}</summary>
      <SupplyTable rows={data.supply} language={language} />
    </details>}
  </section>;
}

export function Provenance({ data, language }: { data: API["MarketOverview"]; language: Language }) {
  const text = marketCopy(language);
  if (!data.release_bases.length) return null;
  return <ul className="market-badges" aria-label={text.provenance}>
    {data.release_bases.map((basis) => <li key={basis}><Badge>{text[basis]}</Badge></li>)}
  </ul>;
}
