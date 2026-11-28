import { currency, dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { canSource, materialRoles, materialUnits } from "../domain/sourcing";
import type { Business } from "../features/useBusiness";
import { dashboardCopyFor, dashboardTerm, regions, siteCopyFor } from "../i18n/copy";
import { Badge, Button, Input, Notice, Select, Table } from "./primitives";

function labels(language: Language) {
  const text = dashboardCopyFor(language);
  return {
    text,
    cost: (amount: string | number | null | undefined) => currency(amount, language, text.unknown),
    date: (value: string | null | undefined) => dateLabel(value, language, text.unknown),
    term: (value: string | null | undefined) => dashboardTerm(language, value),
    periodTitle: (period: string) => new Intl.DateTimeFormat(language + "-CR", {
      year: "numeric", month: "long", timeZone: "UTC",
    }).format(new Date(period + "-01T00:00:00Z")),
  };
}

function Demand({ model }: { model: Business }) {
  const { report, busy, filtered } = model;
  const { text, date, term, periodTitle } = labels(model.language);
  if (!report) {
    return <section className="panel">
      <h2>{text.demand}</h2>
      {busy ? <Notice>{text.loading}</Notice> : <Button onClick={() => model.loadPeriod()}>{text.retry}</Button>}
    </section>;
  }

  const regionOptions = [...new Set(report.groups.map((group) => group.region_id))];
  const categoryOptions = [...new Set(report.groups.map((group) => group.category))];
  return <section className="panel">
    <div className="section-head">
      <div><h2>{text.demand}</h2><p>{text.counts}</p></div>
      <Badge>{text[report.coverage]}</Badge>
    </div>
    <div className="field-grid three">
      <Select label={text.period} disabled={!!busy} value={report.period} onChange={(event) => model.loadPeriod(event.target.value)}>
        {report.periods.map((period) => <option key={period} value={period}>{periodTitle(period)}</option>)}
      </Select>
      <Select label={text.region} disabled={!!busy} value={model.region} onChange={(event) => model.setRegion(event.target.value)}>
        <option value="">{text.allRegions}</option>
        {regionOptions.map((region) => <option key={region} value={region}>{regions[region]}</option>)}
      </Select>
      <Select label={text.category} disabled={!!busy} value={model.category} onChange={(event) => model.setCategory(event.target.value)}>
        <option value="">{text.all}</option>
        {categoryOptions.map((category) => <option key={category} value={category}>{term(category)}</option>)}
      </Select>
    </div>
    <p className="meta">{text.displayRange} · {date(report.start_date)} – {date(report.end_date)}. {text.cohortMinimum(report.minimum_cohort)}</p>
    {report.catalogue_coverage && <p className="meta">{text.catalogueCoverage(
      report.catalogue_coverage.listing_count, report.catalogue_coverage.priced_count,
      report.catalogue_coverage.current_price_count,
    )}</p>}
    {busy === "load" && <Notice>{text.loading}</Notice>}
    {filtered.length ? <Table label={text.demand} headers={[text.region, text.category, text.count, text.matched, text.unmatched, text.known, text.action]}>
      {filtered.map((group) => <tr key={group.region_id + group.category}>
        <th scope="row">{regions[group.region_id]}</th>
        <td>{term(group.category)}</td>
        {group.status === "reported"
          ? <><td>{group.requests}</td><td>{group.matched}</td><td>{group.unmatched}</td><td>{group.known_outcomes}</td></>
          : <td colSpan={4} className="meta">{text.suppressed}</td>}
        <td>{canSource(group) && <Button secondary disabled={!!busy} onClick={() => {
          model.openOpportunity(group);
          document.getElementById("comparar")?.focus();
        }}>{text.opportunityAction}</Button>}</td>
      </tr>)}
    </Table> : <Notice>{text.empty}</Notice>}
  </section>;
}

function MaterialList({ model }: { model: Business }) {
  const { suppliers, lots, language } = model;
  const { text, date, term } = labels(language);
  const byId = new Map(suppliers.map((supplier) => [supplier.id, supplier]));
  return <details className="panel">
    <summary>{text.details}</summary>
    <Table label={text.details} headers={[text.lot, text.supplier, text.role, text.quantity, text.reviewed, text.verified]}>
      {lots.map((lot) => <tr key={lot.id}>
        <th scope="row">{lot.name[language]}</th>
        <td>{byId.get(lot.supplier_id)?.name ?? text.unknown}</td>
        <td>{term(lot.role)}</td><td>{lot.quantity ?? text.unknown} {lot.unit && term(lot.unit)}</td>
        <td>{term(lot.review_status)}</td><td>{date(lot.verified_at)}</td>
      </tr>)}
    </Table>
    <h3>{text.supplierList}</h3>
    <ul className="source-list">{suppliers.map((supplier) => <li key={supplier.id}>{supplier.name} · {regions[supplier.region_id]}</li>)}</ul>
  </details>;
}

function ComparedLots({ rows, heading, model }: {
  rows: API["MaterialOption"][]; heading: string; model: Business;
}) {
  const { language } = model;
  const { text, cost, date, term } = labels(language);
  if (!rows.length) return null;
  const eligible = rows[0].status === "eligible";
  const headers = [text.lot, text.quantity, text.unitCost, text.landed, text.outcome];
  return <div className="lot-group">
    <h3>{heading}</h3>
    <Table label={heading} headers={eligible ? [...headers, text.choose] : headers}>
      {rows.map((option) => {
        const lot = option.lot;
        return <tr key={lot.id}>
          <th scope="row">
            <span>{lot.name[language]}</span>
            <span className="stack-meta">{option.supplier.name} · {term(lot.origin)}</span>
            <span className="stack-meta">{text.composition} · {lot.composition ?? text.unknown}</span>
            <span className="stack-meta">{text.verified} · {date(lot.verified_at)}</span>
          </th>
          <td>{option.quantity ?? text.unknown} {term(option.unit)}</td>
          <td>{cost(option.unit_price_crc)}</td>
          <td>
            <span>{cost(option.estimated_cost_crc)}</span>
            <span className="stack-meta">{text.materialCost} · {cost(option.material_cost_crc)}</span>
            <span className="stack-meta">{text.transport} · {cost(lot.transport_crc)}</span>
            <span className="stack-meta">{text.handling} · {cost(lot.handling_crc)}</span>
            <span className="stack-meta">{text.screening} · {cost(lot.screening_crc)}</span>
          </td>
          <td>{option.budget_status !== "unknown" && <span>{term(option.budget_status)}</span>}
            {option.reasons.map((reason) => <span className="stack-meta" key={reason}>{term(reason)}</span>)}
            {!option.reasons.length && option.budget_status === "unknown" && term(lot.review_status)}
          </td>
          {eligible && <td><label className="check">
            <input type="checkbox" checked={model.selected.includes(lot.id)} disabled={!!model.busy}
              aria-label={text.choose + " " + lot.name[language]} onChange={() => model.toggle(lot.id)} />
            {text.choose}
          </label></td>}
        </tr>;
      })}
    </Table>
  </div>;
}

function Comparison({ model }: { model: Business }) {
  const { opportunity, draft, busy, comparison } = model;
  const { text, term, periodTitle } = labels(model.language);
  return <section className="panel" id="comparar" tabIndex={-1} aria-labelledby="comparison-title">
    <h2 id="comparison-title">{text.opportunity}</h2>
    {!opportunity ? <p>{text.noOpportunity}</p> : <>
      <p>{regions[opportunity.region_id]} · {term(opportunity.category)} · {periodTitle(opportunity.period)}</p>
      <form onSubmit={(event) => { event.preventDefault(); void model.compare(); }} className="form">
        <div className="field-grid three">
          <Input label={text.production} inputMode="numeric" required disabled={!!busy} value={draft.production}
            onChange={(event) => model.updateDraft({ ...draft, production: event.target.value })} />
          <Select label={text.role} value={draft.role} disabled={!!busy} onChange={(event) =>
            model.updateDraft({ ...draft, role: event.target.value as typeof draft.role })}>
            {materialRoles.map((value) => <option key={value} value={value}>{term(value)}</option>)}
          </Select>
          <Input label={text.required} inputMode="decimal" required disabled={!!busy} value={draft.quantity}
            onChange={(event) => model.updateDraft({ ...draft, quantity: event.target.value })} />
          <Select label={text.unit} value={draft.unit} disabled={!!busy} onChange={(event) =>
            model.updateDraft({ ...draft, unit: event.target.value as typeof draft.unit })}>
            {materialUnits.map((value) => <option key={value} value={value}>{term(value)}</option>)}
          </Select>
          <Input label={text.budget} inputMode="numeric" disabled={!!busy} value={draft.budget}
            onChange={(event) => model.updateDraft({ ...draft, budget: event.target.value })} />
        </div>
        <Button type="submit" disabled={!!busy}>{busy === "compare" ? text.comparePending : text.compare}</Button>
      </form>
    </>}
    {comparison && <>
      {!comparison.eligible.length && <Notice>{text.noneEligible}</Notice>}
      <ComparedLots heading={text.comparable} rows={comparison.eligible} model={model} />
      <ComparedLots heading={text.verifyFirst} rows={comparison.verify_first} model={model} />
      <ComparedLots heading={text.excluded} rows={comparison.excluded} model={model} />
      {comparison.eligible.length > 0 && <div className="form">
        <p className="meta">{text.selectHelp}</p>
        <Button disabled={!!busy || !model.selected.length} onClick={model.save}>{busy === "save" ? text.saving : text.save}</Button>
      </div>}
    </>}
  </section>;
}

function Proposal({ model }: { model: Business }) {
  const { saved, savedKey, recovery, busy, language } = model;
  const { text, cost } = labels(language);
  return <section className="panel">
    <h2>{text.sourcing}</h2>
    <p>{text.noOrder}</p>
    {saved && savedKey && <div className="saved">
      <h3 role="status">{text.saved}</h3>
      <p>{text.savedHelp}</p>
      <dl>
        <div><dt>{text.id}</dt><dd><code>{savedKey.id}</code></dd></div>
        <div><dt>{text.key}</dt><dd><code>{savedKey.token}</code></dd></div>
        <div><dt>{text.landed}</dt><dd>{cost(saved.estimated_cost_crc)}</dd></div>
        <div><dt>{text.region}</dt><dd>{regions[saved.request.opportunity.region_id]}</dd></div>
        <div><dt>{text.production}</dt><dd>{saved.request.opportunity.production_quantity}</dd></div>
        <div><dt>{text.lot}</dt><dd>{saved.lots.map((option) => option.lot.name[language]).join(", ")}</dd></div>
      </dl>
    </div>}
    <h3>{text.reopen}</h3>
    <form className="form" onSubmit={(event) => { event.preventDefault(); void model.reopen(); }}>
      <div className="field-grid">
        <Input label={text.id} value={recovery.id} disabled={!!busy} autoComplete="off"
          onChange={(event) => model.setRecovery({ ...recovery, id: event.target.value })} />
        <Input label={text.key} type="password" value={recovery.token} disabled={!!busy} autoComplete="off"
          onChange={(event) => model.setRecovery({ ...recovery, token: event.target.value })} />
      </div>
      <Button disabled={!!busy} type="submit">{busy === "open" ? text.opening : text.open}</Button>
    </form>
  </section>;
}

export function BusinessView({ model }: { model: Business }) {
  const text = dashboardCopyFor(model.language);
  return <main className="shell dashboard" id="contenido">
    <div className="dashboard-heading">
      <h1>{text.title}</h1>
      <p>{text.description}</p>
      <Badge>{siteCopyFor(model.language).sample}</Badge>
      <p className="meta">{siteCopyFor(model.language).sourcingImpact}</p>
    </div>
    {model.error && <Notice error>{model.error}</Notice>}
    {model.notice && <Notice>{model.notice}</Notice>}
    <Demand model={model} />
    <Comparison model={model} />
    <Proposal model={model} />
    {model.lots.length > 0 && <MaterialList model={model} />}
    <div className="actions">
      <Button secondary disabled={!!model.busy} onClick={() => model.setResetting(!model.resetting)}>{text.reset}</Button>
    </div>
    {model.resetting && <div className="form">
      <p>{text.resetHelp}</p>
      <div className="actions">
        <Button disabled={!!model.busy} onClick={model.reset}>{text.resetConfirm}</Button>
        <Button secondary onClick={() => model.setResetting(false)}>{text.cancel}</Button>
      </div>
    </div>}
  </main>;
}
