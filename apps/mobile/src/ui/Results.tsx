import { useEffect, useState, type ReactNode } from "react";
import { Linking, StyleSheet, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { formatDistance, formatMoney } from "../domain/discovery";
import { recommendedProducts } from "../domain/productGroups";
import { apiFor } from "../api/demo";
import { SelectField } from "./SelectField";
import { copy, label } from "../i18n/copy";
import { catalogueCopy } from "../i18n/catalogue";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { CoverageNote, PriceNotes } from "./DiscoveryFields";
import { CommunityOptions } from "./CommunityOptions";
import { Badge, Body, Button, Card, Heading, Status } from "./primitives";

function OfferDetails({ item, option, onePack, display, language }: {
  item: API["Listing"]; option?: API["ProductOption"]; onePack?: boolean;
  display?: API["DisplayPrice"] | null; language: Language;
}) {
  const text = copy(language);
  const catalogue = catalogueCopy(language);
  const discovery = discoveryCopy(language);
  const money = (value: string | number | null | undefined) => {
    if (value == null) return text.unknown;
    if (!item.currency) return text.unknown;
    const original = formatMoney(value, item.currency, language, !item.is_sample);
    if (!item.is_sample || !display?.rate_from_crc || display.currency === "CRC") return original;
    const converted = formatMoney(Number(value) * Number(display.rate_from_crc), display.currency, language, true);
    return "≈ " + converted + "\n" + discovery.original + " · " + original;
  };
  const isOnline = !item.is_sample && (item.coverage_scope === "online" || item.coverage_scope === "chain");
  const branch = item.retailer_location;
  const branchAddress = branch?.formatted_address ?? branch?.street_address;
  const location = branchAddress ?? item.location[language];
  const priceLabel = !item.is_sample && item.price_status === "current"
    ? (language === "en" ? "Recent observed price" : "Precio observado reciente")
    : !item.is_sample && item.price_status === "stale"
      ? (language === "en" ? "Price needs updating" : "El precio requiere actualización")
      : label(language, "price_" + (item.price_status ?? "unverified"));
  const date = (value: string | null | undefined) => dateLabel(value, language, text.unknown);
  const stock = isOnline ? (language === "en" ? "Local stock unknown" : "Existencias locales desconocidas") : option ? label(language, option.stock_status)
    : item.stock_observation_status === "stale" ? label(language, "outdated")
    : item.stock_observation_status === "unverified" ? catalogue.stockUnverified
    : label(language, item.availability ?? "unknown");
  const facts = [
    [text.pack, money(item.is_sample ? item.price_crc : item.price_amount)],
    [catalogue.unit, money(item.is_sample ? item.unit_price_crc : item.unit_price_amount)],
    [text.perPack, item.pack_quantity ?? text.unknown],
    [catalogue.unitKind, label(language, "unit_" + (item.unit_kind ?? "unknown"))],
    [text.access, label(language, item.access_type)],
    [catalogue.priceStatus, priceLabel],
    [catalogue.priceDate, date(item.price_observed_at ?? item.verified_at)],
    [catalogue.stockDate, date(item.availability_observed_at ?? (item.observation_id ? null : item.verified_at))],
    [catalogue.source, item.source_label ?? item.source],
  ];
  if (option) {
    const total = item.is_sample ? option.total_crc : option.total_amount;
    const subtotal = item.is_sample ? option.pack_subtotal_crc : option.pack_subtotal_amount;
    facts.unshift([onePack ? discovery.packTotal : text.total, money(total)]);
    if (total == null && subtotal != null) facts.push([catalogue.subtotal, money(subtotal)]);
  }
  if (item.promotion_expires_at) facts.push([catalogue.expiry, date(item.promotion_expires_at)]);
  if (item.delivery) facts.push([catalogue.delivery, money(item.shipping_included ? 0 : item.is_sample ? item.delivery_fee_crc : item.delivery_fee_amount)]);
  if (item.observation_id) {
    facts.push([catalogue.service, money(item.is_sample ? item.mandatory_fee_crc : item.mandatory_fee_amount)]);
    facts.push([catalogue.tax, label(language, item.tax_included == null ? "unknown" : item.tax_included ? "yes" : "no")]);
  }
  return <View style={styles.offer}>
    {item.retailer_name && <Body muted>{item.retailer_name}</Body>}
    {branch?.branch_name && branch.branch_name !== item.retailer_name && <Body>{branch.branch_name}</Body>}
    {location && location !== item.retailer_name && location !== branch?.branch_name && <Body muted>{location}</Body>}
    {item.distance_km != null && <Body muted>{formatDistance(item.distance_km, language)}</Body>}
    {item.brand && <Body muted>{item.brand}</Body>}
    {item.variant_label && <Body muted>{item.variant_label}</Body>}
    <Body muted>{label(language, item.category)}</Body>
    {isOnline ? <Body muted>{language === "en" ? "Online listing · " : "Oferta en línea · "}{item.country_code}</Body>
      : !(item.is_sample ? item.region_id : item.locality_id) && <Body muted>{catalogue.locationUnknown}</Body>}
    <View style={styles.badges}>
      {item.is_sample && <Badge>{catalogue.sample}</Badge>}
      {item.is_prototype && <Badge>{language === "en" ? "Prototype observation" : "Observación piloto"}</Badge>}
      <Badge>{stock}</Badge>
    </View>
    {item.published_online_availability && item.published_online_availability !== "unknown" && <Body muted>
      {language === "en" ? "Published online availability" : "Disponibilidad publicada en línea"} · {
        label(language, item.published_online_availability)
      }
    </Body>}
    {item.published_online_orderable != null && <Body muted>
      {item.published_online_orderable
        ? (language === "en" ? "Publisher lists this variant as orderable online" : "El comercio permite pedir esta variante en línea")
        : (language === "en" ? "Publisher lists this variant as unavailable to order" : "El comercio indica que esta variante no se puede pedir")}
    </Body>}
    <View style={styles.facts}>
      {facts.map(([name, value]) => <View key={name} style={styles.fact}>
        <Body muted>{name}</Body>
        <Body>{value}</Body>
      </View>)}
    </View>
    {!!item.conditions?.length && <>
      <Body>{catalogue.terms}</Body>
      {item.conditions.map((condition, index) => <Body key={index} muted>{condition}</Body>)}
    </>}
    {item.pickup_notes && <Body muted>{item.pickup_notes}</Body>}
    {option?.reasons.map((reason) => <Body key={reason} muted>{label(language, reason)}</Body>)}
    {branch?.location_source_url && <Button secondary onPress={() => void Linking.openURL(branch.location_source_url!)}>
      {language === "en" ? "Branch location source" : "Fuente de la ubicación"}
    </Button>}
    {item.source_url && !item.is_sample && <Button secondary onPress={() => void Linking.openURL(item.source_url!)}>
      {language === "en" ? "Open source listing" : "Ver la oferta original"}
    </Button>}
    {item.observation_id && !item.is_sample && <OfferHistory id={item.id} language={language} />}
  </View>;
}

function OfferHistory({ id, language }: { id: string; language: Language }) {
  const [open, setOpen] = useState(false);
  const [history, setHistory] = useState<API["OfferPriceObservation"][] | null>(null);
  const [failed, setFailed] = useState(false);
  const en = language === "en";
  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    setHistory(null);
    setFailed(false);
    void apiFor(language).offerPriceHistory(id, controller.signal).then(setHistory).catch(() => {
      if (!controller.signal.aborted) setFailed(true);
    });
    return () => controller.abort();
  }, [id, language, open]);
  return <View style={styles.group}>
    <Button secondary expanded={open} onPress={() => setOpen(!open)}>
      {en ? "Price history" : "Historial de precios"}
    </Button>
    {open && (failed ? <Status kind="error">{en ? "Price history is unavailable." : "El historial no está disponible."}</Status>
      : !history ? <Status kind="busy">{catalogueCopy(language).loading}</Status>
      : !history.length ? <Body muted>{en ? "No price observations." : "No hay observaciones de precio."}</Body>
      : history.map((row, index) => <Body key={index} muted>
        {dateLabel(row.observed_at, language, copy(language).unknown)} · {
          row.amount == null || !row.currency ? copy(language).unknown : formatMoney(row.amount, row.currency, language, true)
        }{row.superseded ? en ? " · corrected" : " · corregido" : ""}
      </Body>))}
  </View>;
}

export function ProductCard({ product, language, options = [], onePack, display, action }: {
  product: API["ProductGroup"]; language: Language; options?: API["ProductOption"][]; onePack?: boolean;
  display?: API["DisplayPrice"] | null; action?: (item: API["Listing"]) => ReactNode;
}) {
  const [expanded, setExpanded] = useState(false);
  const [variantId, setVariantId] = useState("");
  const variant = product.variants.find(({ id }) => id === variantId) ?? product.variants[0];
  const item = variant?.offers[0] ?? product.representative;
  const en = language === "en";
  const unknown = copy(language).unknown;
  const catalogue = catalogueCopy(language);
  const money = (amount: string | number | null | undefined) => {
    if (amount == null || !item.currency) return unknown;
    if (item.is_sample && display?.rate_from_crc && display.currency !== "CRC")
      return "≈ " + formatMoney(Number(amount) * Number(display.rate_from_crc), display.currency, language, true);
    return formatMoney(amount, item.currency, language, !item.is_sample);
  };
  const pack = money(item.is_sample ? item.price_crc : item.price_amount);
  const unitAmount = item.is_sample ? item.unit_price_crc : item.unit_price_amount;
  const currentOption = options.find((option) => option.listing.id === item.id);
  const online = item.coverage_scope === "online" || item.coverage_scope === "chain";
  const place = item.retailer_location?.locality ?? item.location[language];
  const access = [place !== item.retailer_name ? place : null,
    item.distance_km != null ? formatDistance(item.distance_km, language) : null].filter(Boolean).join(" · ");
  return <Card>
    <Heading level={3}>{product.representative.name[language]}</Heading>
    <View style={styles.offerOverview}>
      <Body muted>{label(language, item.category)}{item.pack_quantity ? " · " + item.pack_quantity + " " + label(language, "unit_" + (item.unit_kind ?? "unknown")) : ""}</Body>
      <Body>{copy(language).pack} · {pack}{item.pack_quantity && item.pack_quantity > 1 && unitAmount != null ? " · " + money(unitAmount) + " " + catalogue.unit : ""}</Body>
      {item.retailer_name && <Body>{item.retailer_name}</Body>}
    </View>
    {online ? <Body muted>{en ? "Online offer · local stock unknown" : "Oferta en línea · existencias locales desconocidas"}</Body>
      : access && <Body muted>{access}</Body>}
    {currentOption?.stock_status && !online && <Body muted>{label(language, currentOption.stock_status)}</Body>}
    {item.price_status === "stale" && <Body muted>{en ? "Price needs updating" : "El precio requiere actualización"}</Body>}
    {action?.(item)}
    <Button secondary expanded={expanded} onPress={() => setExpanded(!expanded)}>
      {en ? "Details and offers" : "Detalles y ofertas"}
    </Button>
    {expanded && <>
      {product.variants.length > 1 && <SelectField label={en ? "Variant" : "Variante"} value={variant?.id ?? ""}
        options={product.variants.map((entry, index) => ({
          id: entry.id, label: entry.label ?? (en ? "Variant " : "Variante ") + (index + 1),
        }))} onChange={setVariantId} cancelLabel={en ? "Cancel" : "Cancelar"} />}
      {(variant?.offers ?? [item]).map((offer) => <View key={offer.id} style={styles.group}>
        <OfferDetails item={offer} option={options.find(({ listing }) => listing.id === offer.id)}
          onePack={onePack} display={display} language={language} />
      </View>)}
    </>}
  </Card>;
}

export function Results({ result, language, showCommunity = true }: {
  result: API["Recommendations"]; language: Language; showCommunity?: boolean;
}) {
  const text = copy(language);
  const discovery = discoveryCopy(language);
  const products = recommendedProducts(result);
  const groups: [string, API["RecommendedProduct"][]][] = [
    [text.matches, products.filter(({ priority }) => priority === "matches")],
    [text.verify, products.filter(({ priority }) => priority === "verify_first")],
    [text.over, products.filter(({ priority }) => priority === "over_budget")],
    [text.community, products.filter(({ priority }) => priority === "community")],
  ];
  return (
    <View style={styles.results}>
      <Heading>{text.results}</Heading>
      <CoverageNote value={result.coverage} language={language} live={!result.is_sample} />
      <PriceNotes budget={result.budget_estimate} display={result.display_price} language={language}
        unavailable={result.budget_conversion_unavailable} />
      {result.cost_basis === "one_pack" && <Body muted>{discovery.packBasis}</Body>}
      {result.matches.length > 0 ? <Body muted>{text.review}</Body>
        : result.is_sample && (!result.coverage || !!result.coverage.sample_regions?.length) && <Status>{text.empty}</Status>}
      {!result.is_sample && !groups.some(([, options]) => options.length) && <Status>
        {language === "en" ? "We have limited verified catalogue coverage for this search."
          : "Tenemos una cobertura verificada limitada para esta búsqueda."}
      </Status>}
      {!groups.some(([, options]) => options.length) && <Body muted>{result.free_only ? discovery.freeEmpty : discovery.tryWider}</Body>}
      {groups.filter(([, options]) => options.length > 0).map(([title, options]) => (
        <View key={title} style={styles.group}>
          <Heading level={3}>{title}</Heading>
          {options.map(({ product, options: offers }) => <ProductCard key={product.id} product={product} options={offers}
            onePack={result.cost_basis === "one_pack"} display={result.display_price} language={language} />)}
        </View>
      ))}
      {showCommunity && !result.is_sample && <CommunityOptions coverage={result.coverage} language={language} />}
      {result.alternatives.length > 0 && result.matches.length === 0 &&
        <Body>{text.alternatives} · {result.alternatives.map((item) => label(language, item)).join(", ")}</Body>}
    </View>
  );
}

const styles = StyleSheet.create({
  results: { gap: t.space.lg },
  group: { gap: t.space.sm },
  offerOverview: { gap: t.space.tiny, padding: t.space.sm, borderRadius: t.radius.control, backgroundColor: t.color.alternate },
  offer: { gap: t.space.sm, borderTopWidth: 1, borderTopColor: t.color.line, paddingTop: t.space.sm },
  badges: { flexDirection: "row", flexWrap: "wrap", gap: t.space.xs },
  facts: { flexDirection: "row", flexWrap: "wrap", gap: t.space.sm, borderTopWidth: 1,
    borderTopColor: t.color.line, paddingTop: t.space.sm },
  fact: { flexBasis: 130, flexGrow: 1 },
});
