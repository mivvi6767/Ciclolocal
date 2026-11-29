import { useEffect, useRef, useState } from "react";
import type { Map as LeafletMap } from "leaflet";
import type { API, Language } from "@ciclolocal/api-client";
import { marketCopy } from "../i18n/market";
import { money } from "./MarketEvidence";
import "leaflet/dist/leaflet.css";

type BranchPin = {
  point: [number, number];
  location: API["SupplyEvidence"];
  offers: API["SupplyEvidence"][];
  ids: string[];
};

function branches(supply: API["SupplyEvidence"][]) {
  const pins = new Map<string, BranchPin>();
  for (const row of supply) {
    if (row.scope !== "branch" || !row.retailer_location_id || row.latitude == null || row.longitude == null) continue;
    const pin = pins.get(row.retailer_location_id) ?? {
      point: [row.latitude, row.longitude], location: row, offers: [], ids: [],
    };
    if (row.kind === "retailer") pin.location = row;
    else if (row.kind === "listing") pin.offers.push(row);
    pin.ids.push(row.id);
    pins.set(row.retailer_location_id, pin);
  }
  return [...pins.values()];
}

function addText(parent: HTMLElement, tag: keyof HTMLElementTagNameMap, value: string) {
  const element = document.createElement(tag);
  element.textContent = value;
  parent.append(element);
  return element;
}

function pinTitle(pin: BranchPin, language: Language) {
  return pin.location.site_reference ?? pin.location.retailer ?? pin.location.name[language];
}

function branchPopup(pin: BranchPin, language: Language) {
  const copy = marketCopy(language);
  const popup = document.createElement("div");
  popup.className = "retailer-map-popup";
  addText(popup, "strong", pinTitle(pin, language));
  if (pin.location.address) addText(popup, "p", pin.location.address);
  if (pin.location.position_approximate) addText(popup, "p", copy.mapSample);
  else addText(popup, "p", `${copy.mapCoordinates} · ${pin.point.map((value) => value.toFixed(6)).join(", ")}`);
  if (pin.location.location_source_url) {
    const source = document.createElement("a");
    source.href = pin.location.location_source_url;
    source.textContent = copy.mapLocationSource;
    popup.append(source);
  }
  const offers = pin.offers.filter((row) => row.price != null && row.currency);
  if (offers.length) {
    const list = document.createElement("ul");
    for (const offer of offers) {
      const price = money(offer.price!, offer.currency!, language);
      const pack = offer.pack_quantity ? ` · ${copy.pack} ${offer.pack_quantity}` : "";
      const observed = offer.observed_at ? ` · ${copy.observation} ${offer.observed_at}` : "";
      addText(list, "li", `${offer.name[language]} · ${price}${pack}${observed}`);
    }
    popup.append(list);
  } else addText(popup, "p", copy.mapNoPrices);
  return popup;
}

const tileUrl = process.env.NEXT_PUBLIC_MARKET_TILE_URL || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const tileAttribution = process.env.NEXT_PUBLIC_MARKET_TILE_ATTRIBUTION
  || '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';

export function MarketMap({ data, language, focusIds }: {
  data: API["MarketOverview"];
  language: Language;
  focusIds?: string[];
}) {
  const copy = marketCopy(language);
  const host = useRef<HTMLDivElement>(null);
  const [unavailable, setUnavailable] = useState(false);
  const frame = data.map_frame;
  const hasPins = data.supply.some((row) => row.scope === "branch" && row.retailer_location_id && row.latitude != null);

  useEffect(() => {
    const element = host.current;
    if (!element || !frame) return;
    let cancelled = false;
    let map: LeafletMap | undefined;
    setUnavailable(false);
    void import("leaflet").then((leaflet) => {
      if (cancelled) return;
      map = leaflet.map(element, { scrollWheelZoom: false, zoomAnimation: false });
      map.setView([frame.latitude, frame.longitude], frame.zoom);
      leaflet.tileLayer(tileUrl, { maxZoom: 18, attribution: tileAttribution }).addTo(map);
      const pins = branches(data.supply);
      const markers = leaflet.featureGroup().addTo(map);
      let firstMatch;
      for (const [index, pin] of pins.entries()) {
        const title = pinTitle(pin, language);
        const icon = leaflet.divIcon({
          className: "retailer-map-pin", html: String(index + 1), iconSize: [30, 30], iconAnchor: [15, 15],
        });
        const marker = leaflet.marker(pin.point, { title, alt: title, icon }).addTo(markers);
        marker.getElement()?.setAttribute("aria-label", title);
        marker.bindPopup(branchPopup(pin, language), { autoPan: false, maxHeight: 210, maxWidth: 260 });
        if (!firstMatch && focusIds?.some((id) => pin.ids.includes(id))) firstMatch = marker;
      }
      if (pins.length && !data.filters.region && !data.filters.administrative_area_1) {
        map.fitBounds(markers.getBounds(), { padding: [24, 24], maxZoom: 12, animate: false });
      }
      if (firstMatch) firstMatch.openPopup();
    }).catch(() => { if (!cancelled) { map?.remove(); map = undefined; setUnavailable(true); } });
    return () => { cancelled = true; map?.remove(); };
  }, [data, focusIds, frame, language]);

  if (!frame) return null;
  return <section className="panel retailer-map-panel" aria-label={copy.retailerMap}>
    <h3>{copy.retailerMap}</h3>
    {data.filters.mode === "demo" && hasPins && <p className="meta">{copy.mapSample}</p>}
    {!hasPins && <p className="meta">{copy.mapEmpty}</p>}
    {unavailable && <p className="meta" role="status">{copy.mapError}</p>}
    <div ref={host} className="retailer-map-canvas" hidden={unavailable} />
  </section>;
}
