import { useState } from "react";
import type { API } from "@ciclolocal/api-client";
import { marketMode } from "../api/demo";
import type { Market } from "../features/useMarket";
import { dashboardTerm, siteCopyFor } from "../i18n/copy";
import { countryNames, marketCopy, type MarketTab } from "../i18n/market";
import { Affordability, BudgetMedian, DemandCharts, GeographyCoverage, Metrics, monthLabel, Provenance, SupplyPanel, SupplyTable } from "./MarketEvidence";
import { CompetitivePricing, GeographicIntelligence } from "./MarketResearch";
import { MarketMap } from "./MarketMap";
import { EvidenceList, RegionalEvidence } from "./RegionalEvidence";
import { Badge, Button, Input, Notice, Select, Table } from "./primitives";

const categories: NonNullable<API["MarketFilter"]["category"]>[] = [
  "disposable_pad", "reusable_pad", "tampon", "menstrual_cup", "menstrual_disc",
  "period_underwear", "pantyliner", "menstrual_kit", "other", "either", "unsure",
];
const tabGroups: { en: string; es: string; tabs: MarketTab[] }[] = [
  { en: "Market evidence", es: "Evidencia de mercado", tabs: ["overview", "demand", "supply", "pricing", "geographic", "economics"] },
  { en: "Supply planning", es: "Planificación de oferta", tabs: ["wholesale", "opportunities", "sourcing"] },
  { en: "Analysis and reports", es: "Análisis e informes", tabs: ["analyst", "reports"] },
];

function Filters({ model }: { model: Market }) {
  const [expanded, setExpanded] = useState(false);
  const { language, filters, filter } = model;
  const text = marketCopy(language);
  return <section className="market-filter-panel" aria-label={text.filters}>
    <button className="market-filter-toggle" type="button" aria-label={text.filters}
      aria-expanded={expanded} aria-controls="market-filters"
      onClick={() => setExpanded(!expanded)}>{text.filters}</button>
    <div className="market-filters" id="market-filters" data-expanded={expanded}>
      <Select label={text.country} value={filters.country}
        onChange={(event) => filter({ country: event.target.value as typeof filters.country })}>
        {Object.entries(countryNames).map(([id, name]) => <option key={id} value={id}>{name[language]}</option>)}
      </Select>
      <Select label={text.locality} value={filters.region ?? ""}
        onChange={(event) => filter({ region: event.target.value || null })}>
        <option value="">{text.allRegions}</option>
        {model.regionOptions.map((region) => <option key={region.id} value={region.id}>{region.name}</option>)}
      </Select>
      <>
        <Select label={language === "en" ? "Administrative area" : "Área administrativa"}
          value={filters.administrative_area_1 ?? ""} onChange={(event) => filter({ administrative_area_1: event.target.value || null, region: null })}>
          <option value="">{language === "en" ? "All administrative areas" : "Todas las áreas administrativas"}</option>
          {model.data?.administrative_areas?.map((area) => <option key={area} value={area}>{area}</option>)}
        </Select>
        <Select label={language === "en" ? "Group coverage by" : "Agrupar cobertura por"}
          value={filters.geography_level ?? "locality"} onChange={(event) => filter({ geography_level: event.target.value as typeof filters.geography_level })}>
          <option value="locality">{text.locality}</option>
          <option value="administrative_area_1">{language === "en" ? "Administrative area" : "Área administrativa"}</option>
          <option value="country">{text.country}</option>
        </Select>
      </>
      <Select label={text.category} value={filters.category ?? ""}
        onChange={(event) => filter({ category: (event.target.value || null) as typeof filters.category })}>
        <option value="">{text.all}</option>
        {categories.map((value) => <option key={value} value={value}>{dashboardTerm(language, value)}</option>)}
      </Select>
      <Input label={text.start} type="month" max={model.data?.current_month ?? undefined}
        value={filters.start ?? model.data?.filters.start ?? ""}
        onChange={(event) => filter({ start: event.target.value || null })} />
      <Input label={text.end} type="month" max={model.data?.current_month ?? undefined}
        value={filters.end ?? model.data?.filters.end ?? ""}
        onChange={(event) => filter({ end: event.target.value || null })} />
      {marketMode === "demo" && <Select label={text.mode} value={filters.mode} onChange={(event) =>
        filter({ mode: event.target.value as typeof filters.mode })}>
        <option value="demo">{text.demo}</option><option value="live">{text.live}</option>
      </Select>}
    </div>
  </section>;
}

function Assistant({ model, standalone, openMap }: { model: Market; standalone?: boolean; openMap: () => void }) {
  const [question, setQuestion] = useState("");
  const text = marketCopy(model.language);
  const { working, answer, enhancing } = model;
  const needsClarification = answer?.ai_status === "needs_clarification";
  function editQuestion(value: string) {
    setQuestion(value);
    model.clearAnswer();
  }
  const usage = answer?.ai_usage;
  const formatCount = new Intl.NumberFormat(model.language);
  const tokenUsage = usage && [
    [usage.total_tokens, text.aiTotalTokens],
    [usage.input_tokens, text.aiInputTokens],
    [usage.output_tokens, text.aiOutputTokens],
  ].flatMap(([count, label]) => typeof count === "number" ? [`${formatCount.format(count)} ${label}`] : []);
  return <details open={standalone || undefined} className="panel market-assistant">
    <summary>{text.ask}</summary>
    <form className="form" onSubmit={(event) => { event.preventDefault(); void model.ask(question.trim()); }}>
      <Input label={text.question} value={question} maxLength={500} aria-describedby="market-question-example"
        onChange={(event) => editQuestion(event.target.value)} required />
      <p className="meta" id="market-question-example">{text.askHint}</p>
      <Button type="submit" disabled={!question.trim() || !!working}>{working === "ask" ? text.asking : text.send}</Button>
    </form>
    {needsClarification && <p className="market-answer" role="status">{answer.text}</p>}
    {!working && ((standalone && !answer) || needsClarification) && <div className="actions market-prompts">
      {[text.demandPrompt, text.pricesPrompt,
        model.language === "en" ? "What affordability concerns are documented here?" : "¿Qué barreras de asequibilidad se han documentado aquí?",
        model.language === "en" ? "What material sourcing options are available?" : "¿Qué opciones de abastecimiento de materiales hay?",
        model.language === "en" ? "Where could subsidized distribution improve access?" : "¿Dónde ayudaría una distribución subsidiada?",
      ].map((prompt) =>
        <Button key={prompt} type="button" secondary onClick={() => editQuestion(prompt)}>{prompt}</Button>)}
    </div>}
    {working === "ask" && <p className="meta" role="status">{text.asking}</p>}
    {answer && !needsClarification && <section className="market-answer">
      <div className="market-answer-copy" role="status">
        <Badge>{text[answer.mode]}</Badge>
        <p className="market-answer-takeaway">{answer.text}</p>
        <p className="meta">{text.answerBasis} · {answer.basis}</p>
        <p><strong>{text.nextAction}</strong> · {answer.next_action}</p>
        {answer.related_text && <p><strong>{text.relatedObservation}</strong> · {answer.related_text}</p>}
        {enhancing && <p className="meta">{text.enhancing}</p>}
        {answer.ai_status === "unavailable" && <p className="meta">{text.aiUnavailable}</p>}
        {usage && <p className="meta">{[
          usage.model && `${text.aiModel} · ${usage.model}`, tokenUsage?.join(" · ") || text.aiTokenUsageUnavailable,
        ].filter(Boolean).join(" · ")}</p>}
        {answer.ai_status === "no_evidence" && <p className="meta">{text.noAnswerEvidence}</p>}
      </div>
      {!!answer.demand_sources?.length && <Table label={text.demandEvidence} headers={[text.category, text.requests]}>
        {answer.demand_sources.map((row) => <tr key={row.category}>
          <th scope="row">{dashboardTerm(model.language, row.category)}</th>
          <td>{formatCount.format(row.requests)}</td>
        </tr>)}
      </Table>}
      {!!answer.sources.length && <details className="market-details">
        <summary>{text.retailEvidence}</summary><SupplyTable rows={answer.sources} language={model.language} />
      </details>}
      {(answer.filters?.region || answer.filters?.administrative_area_1 || answer.sources.some((row) => row.latitude != null)) &&
        <Button secondary type="button" onClick={openMap}>{text.openRetailerMap}</Button>}
      {!!answer.research_sources?.length && <details className="market-details">
        <summary>{text.researchEvidence}</summary><EvidenceList rows={answer.research_sources} language={model.language} />
      </details>}
    </section>}
  </details>;
}

function LiveCoverageNote({ data, model, tab }: { data: API["MarketOverview"]; model: Market; tab: MarketTab }) {
  if (data.filters.mode !== "live") return null;
  const text = marketCopy(model.language);
  const noDemand = (tab === "overview" || tab === "demand") && data.metrics.requests == null;
  const noListings = tab !== "demand" && !data.metrics.listings;
  if (!noDemand && !noListings) return null;
  return <aside className="market-live-note">
    {noDemand && <p>{text.liveDemandEmpty}</p>}
    {noListings && <p>{data.supply_outside_period ? text.supplyOutsidePeriod : text.liveSupplyEmpty}</p>}
    {noListings && !!data.mapped_retailers && <p>{text.liveMapOnly}</p>}
    {marketMode === "demo" && <Button secondary onClick={() => model.filter({ mode: "demo" })}>{text.demo}</Button>}
  </aside>;
}

function Opportunities({ data, model, go }: {
  data: API["MarketOverview"]; model: Market; go: (tab: MarketTab) => void;
}) {
  const { language, working } = model;
  const text = marketCopy(language);
  if (!data.opportunities.length) return <Notice>{text.unavailableGap}</Notice>;
  return <div className="market-opportunities">
    {data.opportunities.map((row) => {
      const gap = row.basis === "recorded_gap";
      return <article className="panel market-opportunity" key={row.id}>
        <div>
          <Badge>{gap ? text.recordedGap : text.coverageReview}</Badge>
          <h3>{row.region.name} <span>· {dashboardTerm(language, row.category)}</span></h3>
          <p className="meta">{countryNames[row.country][language]} · {monthLabel(row.start, language)}
            {row.end === row.start ? "" : " – " + monthLabel(row.end, language)}</p>
        </div>
        <dl className="market-facts">
          <div><dt>{text.requests}</dt><dd>{row.requests}</dd></div>
          <div><dt>{text.without_suitable}</dt><dd>{row.without_suitable ?? text.unknown}</dd></div>
          <div><dt>{text.outside_budget}</dt><dd>{row.outside_budget ?? text.unknown}</dd></div>
          <div><dt>{text.listings}</dt><dd>{row.observed_listings ?? text.unknown}</dd></div>
        </dl>
        <p>{gap ? text.gapEvidence : text.coverageEvidence}</p>
        <p className="meta">{row.action === "affordability" ? text.affordabilityAction
          : row.action === "distribution" ? text.distributionAction : row.action === "sourcing"
            ? text.sourcingAction : gap ? text.nextGap : text.nextCoverage}</p>
        {!!row.sources.length && <details className="market-details">
          <summary>{text.sources}</summary><SupplyTable rows={row.sources} language={language} />
        </details>}
        <div className="actions">
          <Button disabled={!!working} onClick={() => void model.save("opportunity", row.id)}>{text.saveAnalysis}</Button>
          <Button secondary disabled={!!working} onClick={() => void model.save("distribution", row.id)}>{text.saveDistribution}</Button>
          {row.country === "CR" && row.category === "reusable_pad" && data.filters.mode === "demo" &&
            <Button secondary onClick={() => go("sourcing")}>{text.sourcingLink}</Button>}
        </div>
      </article>;
    })}
  </div>;
}

function SavedReports({ model }: { model: Market }) {
  const { language, working, reports, saved, recovery } = model;
  const text = marketCopy(language);
  function scope(filters: API["MarketFilter"]) {
    return countryNames[filters.country][language] + " · " + text[filters.mode ?? "demo"] + " · "
      + monthLabel(filters.start, language) + " – " + monthLabel(filters.end, language);
  }
  return <>
    <section className="panel">
      <h3>{text.reportList}</h3>
      {working === "report" && <Notice>{text.loading}</Notice>}
      {!reports.length && !working ? <p>{text.noReports}</p> : <ul className="market-reports">
        {reports.map((row) => <li key={row.id}>
          <div><strong>{text.reportPurpose[row.purpose]}</strong><p className="meta">{scope(row.filters)}</p></div>
          <Button secondary disabled={!!working} onClick={() => void model.open(row.id)}>{text.show}</Button>
        </li>)}
      </ul>}
      <details className="market-details">
        <summary>{text.recover}</summary>
        <form className="form" onSubmit={(event) => { event.preventDefault(); void model.open(); }}>
          <div className="field-grid">
            <Input label={text.reportId} value={recovery.id} autoComplete="off" required
              onChange={(event) => model.setRecovery({ ...recovery, id: event.target.value })} />
            <Input label={text.recoveryKey} value={recovery.token} type="password" autoComplete="off" required
              onChange={(event) => model.setRecovery({ ...recovery, token: event.target.value })} />
          </div>
          <Button type="submit" disabled={!!working}>{text.show}</Button>
        </form>
      </details>
    </section>
    {saved && <section className="panel">
      <h3>{text.selectedReport} · {text.reportPurpose[saved.purpose]}</h3>
      <p>{scope(saved.filters)}</p>
      {recovery.id === saved.id && recovery.token && <p className="meta">{text.accessNote}</p>}
      <Metrics data={saved.snapshot} language={language} />
      <div className="actions">
        <Button secondary disabled={!!working} onClick={() => void model.download(saved.id)}>{text.exportCsv}</Button>
      </div>
      {saved.opportunity_id && (() => {
        const row = saved.snapshot.opportunities.find((item) => item.id === saved.opportunity_id);
        return row && <p>{row.region.name} · {dashboardTerm(language, row.category)} · {row.requests} {text.visualLabel.toLowerCase()}</p>;
      })()}
    </section>}
    {saved?.purpose === "pricing" && <CompetitivePricing data={saved.snapshot} language={language} />}
    {saved?.purpose === "affordability" && <Affordability data={saved.snapshot} language={language} />}
  </>;
}

export function MarketView({ model, tab, go, sourcing }: {
  model: Market; tab: MarketTab; go: (tab: MarketTab) => void;
  sourcing: (view: "sourcing" | "reports") => React.ReactNode;
}) {
  const { language, data, loading, loadError, working, filters } = model;
  const text = marketCopy(language);
  const regionalDemo = filters.mode === "demo" && !!data?.research?.length;
  const analytical = tab !== "reports" && (tab !== "sourcing" || filters.mode === "live" || regionalDemo || loading);
  const canExport = ["overview", "demand", "supply", "pricing", "geographic", "opportunities"].includes(tab);
  const reportPurpose = tab === "pricing" ? "pricing" : tab === "demand" && filters.category ? "category"
    : tab === "demand" ? "affordability" : tab === "overview" || tab === "geographic" || tab === "analyst" ? "overview" : null;
  return <main className="shell market-workspace" id="contenido">
    <header className="market-heading">
      <div>
        <h1>{text.title}</h1>
        <p className="meta">{language === "en" ? "Explore demand, affordability and supply by market."
          : "Explora la demanda, la asequibilidad y la oferta por mercado."}</p>
      </div>
      <Badge>{filters.mode === "live" ? data?.research_preview ? text.researchPreview : text.live : text.demo}</Badge>
    </header>
    <div className="market-layout">
      <nav className="market-nav" aria-label={text.navigation}>
        {tabGroups.map((group) => <div className="market-nav-group" key={group.en}>
          <p>{group[language]}</p>
          {group.tabs.map((id) => <button type="button" key={id} aria-current={id === tab ? "page" : undefined}
            className={id === "analyst" ? "market-analyst-link" : undefined}
            onClick={() => go(id)}>{text[id]}</button>)}
        </div>)}
      </nav>
      <div className="market-content">
        <div className="market-section-head">
          <h2>{text[tab]}</h2>
          {data && tab === "analyst" && <Button secondary disabled={!!working}
            onClick={() => void model.save("overview")}>{text.saveOverview}</Button>}
          {data && canExport && <div className="actions">
            <Button secondary disabled={!!working} onClick={() => void model.download()}>{text.exportCsv}</Button>
            {reportPurpose && <Button secondary disabled={!!working}
              onClick={() => void model.save(reportPurpose)}>{tab === "overview" ? text.saveOverview : text.saveReport}</Button>}
            {tab === "demand" && reportPurpose === "category" && <Button secondary disabled={!!working}
              onClick={() => void model.save("affordability")}>{text.saveAffordability}</Button>}
          </div>}
        </div>
        {model.error && <Notice error>{model.error}</Notice>}
        {model.notice && <Notice>{model.notice} <button className="market-inline" type="button" onClick={() => go("reports")}>{text.reports}</button></Notice>}
        {analytical && <>
          <Filters model={model} />
          {loadError && <div className="actions"><Notice error>{loadError}</Notice>
            <Button secondary onClick={model.retry}>{text.retry}</Button></div>}
          {loading && <div aria-busy="true"><Notice>{text.loading}</Notice>
            <div className="market-kpis" aria-hidden="true">{Array.from({ length: 4 }, (_, i) =>
              <div className="market-skeleton" key={i} />)}</div>
          </div>}
          {data && <>
            <div className="market-period">
              <p className="meta">{text.period} · {countryNames[data.filters.country][language]} · {monthLabel(data.filters.start, language)} – {monthLabel(data.filters.end, language)}</p>
              <Provenance data={data} language={language} />
            </div>
            {["overview", "demand", "supply", "pricing"].includes(tab) && <LiveCoverageNote data={data} model={model} tab={tab} />}
            {(tab === "overview" || tab === "economics" || tab === "wholesale" || tab === "sourcing" || tab === "opportunities") &&
              <RegionalEvidence data={data} language={language} view={tab} />}
            {(tab === "overview" || tab === "demand") && <>
              {data.filters.mode === "demo" && data.metrics.requests == null && <Notice>{text.insufficient}</Notice>}
              {tab === "overview" && <>
                <Metrics data={data} language={language} />
                <BudgetMedian data={data} language={language} />
                {data.filters.mode === "demo" && data.supply_limited && <p className="meta">{text.limited}</p>}
                <MarketMap data={data} language={language} />
              </>}
              {data.metrics.requests != null && <DemandCharts data={data} language={language} compact={tab === "overview"} />}
              {tab === "overview" && data.filters.mode === "live" && <GeographyCoverage data={data} language={language} />}
              {tab === "demand" && data.metrics.requests != null && <Affordability data={data} language={language} />}
              <p className="meta">{text.privacy(data.minimum_cohort)} {text.dataLimits}</p>
            </>}
            {tab === "supply" && <div id="market-supply">
              <MarketMap data={data} language={language} focusIds={model.answer?.source_ids} />
              <SupplyPanel data={data} language={language} />
            </div>}
            {tab === "pricing" && <CompetitivePricing data={data} language={language} />}
            {tab === "geographic" && <GeographicIntelligence data={data} language={language} />}
            {tab === "opportunities" && <Opportunities data={data} model={model} go={go} />}
          </>}
          {(data || model.answer) && <Assistant model={model} standalone={tab === "analyst"} openMap={() => {
            if (model.answer?.filters) model.applyScope(model.answer.filters);
            go("supply");
            requestAnimationFrame(() => document.getElementById("market-supply")?.scrollIntoView({ block: "start" }));
          }} />}
        </>}
        {tab === "sourcing" && filters.mode === "demo" && (!regionalDemo || filters.country === "CR") &&
          (regionalDemo ? <details className="panel market-details">
            <summary>{language === "en" ? "Compare sample material lots" : "Comparar lotes ficticios"}</summary>
            {sourcing("sourcing")}
          </details> : !loading && sourcing("sourcing"))}
        {tab === "reports" && <><SavedReports model={model} />{marketMode === "demo" && sourcing("reports")}</>}
        <p className="market-impact meta">{siteCopyFor(language).sourcingImpact}</p>
      </div>
    </div>
  </main>;
}
