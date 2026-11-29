import { useEffect, useRef, useState } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { sitePath } from "../i18n/copy";
import { marketCopy } from "../i18n/market";
import { GeographyCoverage, money } from "./MarketEvidence";
import { Notice, Select, Table } from "./primitives";

type Overview = { data: API["MarketOverview"]; language: Language };

export function CompetitivePricing({ data, language }: Overview) {
  const text = marketCopy(language);
  const [choice, setChoice] = useState("");
  const groups = data.comparable_prices ?? [];
  const group = groups.find((item) => item.id === choice) ?? groups[0];
  if (!group) return <Notice>{text.comparableEmpty}</Notice>;
  const title = (item: API["ComparablePrices"]) =>
    [item.product[language], item.variant_label === String(item.pack_quantity) ? null : item.variant_label,
      item.pack_quantity + " · " + item.currency].filter(Boolean).join(" · ");
  const summary = [
    [text.priceMinimum, group.minimum], [text.medianPrice, group.median],
    [text.priceMaximum, group.maximum], [text.medianUnit, group.median_unit_price],
  ] as const;
  const priceRows = (offers: API["ObservedPrice"][], label: string) => offers.length
    ? <Table label={label} headers={[text.retailers, text.prices, text.unitPrice, text.measureDate, text.source]}>
      {offers.map((offer, index) => <tr key={offer.listing_id + offer.date + index}>
        <th scope="row">{offer.retailer}</th>
        <td>{money(offer.price, group.currency, language)}</td>
        <td>{offer.unit_price == null ? text.unknown : money(offer.unit_price, group.currency, language)}</td>
        <td>{offer.date}</td>
        <td>{offer.source_url ? <a href={offer.source_url}>{text.source}</a> : text.demo}</td>
      </tr>)}
    </Table> : <p className="meta">{text.comparableEmpty}</p>;
  return <section className="panel market-price-panel">
    <Select label={text.variant} value={group.id} onChange={(event) => setChoice(event.target.value)}>
      {groups.map((item) => <option key={item.id} value={item.id}>{title(item)}</option>)}
    </Select>
    <dl className="market-facts market-price-facts">
      {summary.map(([name, amount]) => <div key={name}><dt>{name}</dt>
        <dd>{amount == null ? text.unknown : money(amount, group.currency, language)}</dd>
      </div>)}
    </dl>
    <h3>{text.currentOffers}</h3>
    {priceRows(group.current_offers, text.currentOffers)}
    <details className="market-details">
      <summary>{text.priceHistory} ({group.history.length})</summary>
      {priceRows(group.history, text.priceHistory)}
    </details>
    <p className="meta">{text.priceChanged}</p>
  </section>;
}

type Point = [number, number];
type Outlines = Record<string, Point[][]>;
const width = 880;
const height = 380;
const padding = 32;
let outlines: Promise<Outlines> | undefined;

function drawing(rings: Point[][], points: Point[]) {
  const all = [...rings.flat(), ...points];
  const xs = all.map(([x]) => x);
  const ys = all.map(([, y]) => y);
  const left = Math.min(...xs), right = Math.max(...xs), bottom = Math.min(...ys), top = Math.max(...ys);
  const scale = Math.min((width - padding * 2) / Math.max(.1, right - left),
    (height - padding * 2) / Math.max(.1, top - bottom));
  return (x: number, y: number) => [
    width / 2 + (x - (left + right) / 2) * scale,
    height / 2 - (y - (bottom + top) / 2) * scale,
  ];
}

export function GeographicIntelligence({ data, language }: Overview) {
  const text = marketCopy(language);
  const [layer, setLayer] = useState<"requests" | "unmatched" | "outside_budget" | "observed_listings" |
    "retailer_locations" | "assistance">("observed_listings");
  const [selected, setSelected] = useState("");
  const [shapes, setShapes] = useState<Outlines>({});
  const canvas = useRef<HTMLCanvasElement>(null);
  const rows = data.geographic_coverage ?? [];
  const locations = rows.filter((row) => row.latitude != null && row.longitude != null);
  const rings = shapes[data.filters.country] ?? [];
  const project = drawing(rings, locations.map((row) => [row.longitude!, row.latitude!]));
  const layers = {
    requests: text.requests, unmatched: text.without_suitable, outside_budget: text.outside_budget,
    observed_listings: text.listings, retailer_locations: text.retailer_locations, assistance: text.assistance,
  };
  const metric = layers[layer];
  const chosen = rows.find((row) => row.id === selected);
  useEffect(() => {
    let active = true;
    outlines ??= fetch(sitePath("/market-countries.json")).then((response) => {
      if (!response.ok) throw new Error("Country outlines unavailable");
      return response.json() as Promise<Outlines>;
    });
    void outlines.then((result) => { if (active) setShapes(result); }, () => { outlines = undefined; });
    return () => { active = false; };
  }, []);
  useEffect(() => {
    const surface = canvas.current;
    const ctx = surface?.getContext("2d");
    if (!surface || !ctx) return;
    const theme = getComputedStyle(surface);
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = theme.getPropertyValue("--pale").trim();
    ctx.strokeStyle = theme.getPropertyValue("--line").trim();
    ctx.lineWidth = 1.4;
    for (const ring of rings) {
      ctx.beginPath();
      ring.forEach(([lng, lat], i) => {
        const [x, y] = project(lng, lat);
        if (i) ctx.lineTo(x, y);
        else ctx.moveTo(x, y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  });
  return <>
    <section className="panel market-map-panel">
      <div className="market-section-head">
        <h3>{text.geographicTable}</h3>
        <Select label={text.mapLayer} value={layer} onChange={(event) => setLayer(event.target.value as typeof layer)}>
          {Object.entries(layers).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
        </Select>
      </div>
      {(locations.length > 0 || rings.length > 0) && <div className="market-map">
        <canvas ref={canvas} width={width} height={height} aria-hidden="true" />
        {locations.map((row) => {
          const [x, y] = project(row.longitude!, row.latitude!);
          return <button className="market-map-point" type="button" key={row.id}
            aria-label={row.name + " · " + metric + " · " + (row[layer] ?? text.unknown)}
            aria-pressed={row.id === selected}
            style={{ left: x / width * 100 + "%", top: y / height * 100 + "%" }}
            onClick={() => setSelected(row.id)}>{row[layer] ?? "–"}</button>;
        })}
      </div>}
      {chosen && <p role="status">{chosen.name} · {metric} · {chosen[layer] ?? text.unknown}</p>}
      {!locations.length && <p className="meta">{text.mapMissing}</p>}
      {data.mapped_retailers != null && <p>{text.mappedRetailers} · {data.mapped_retailers}</p>}
      <p className="meta">{text.mappingLimits}</p>
      <p className="meta market-map-credits">
        <a href="https://www.naturalearthdata.com/about/terms-of-use/">Natural Earth</a> ·{" "}
        <a href="https://www.geonames.org/">GeoNames</a>
        {data.mapped_retailers != null && <> · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a></>}
      </p>
    </section>
    <GeographyCoverage data={data} language={language} />
  </>;
}
