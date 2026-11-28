import type { ReactNode } from "react";
import { Linking, StyleSheet, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { formatDistance, formatMoney } from "../domain/discovery";
import { copy, label } from "../i18n/copy";
import { catalogueCopy } from "../i18n/catalogue";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { CoverageNote, PriceNotes } from "./DiscoveryFields";
import { CommunityOptions } from "./CommunityOptions";
import { Badge, Body, Button, Card, Heading, Status } from "./primitives";

export function ListingCard({ item, option, onePack, display, language, children }: {
  item: API["Listing"]; option?: API["ProductOption"]; onePack?: boolean;
  display?: API["DisplayPrice"] | null; language: Language; children?: ReactNode;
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
  return <Card>
    <Heading level={option ? 4 : 3}>{item.name[language]}</Heading>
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
    {children}
  </Card>;
}

export function Results({ result, language }: { result: API["Recommendations"]; language: Language }) {
  const text = copy(language);
  const discovery = discoveryCopy(language);
  const groups: [string, API["ProductOption"][]][] = [
    [text.matches, result.matches], [text.verify, result.verify_first], [text.over, result.over_budget],
    [text.community, result.community],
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
          {options.map((option) => <ListingCard key={option.listing.id} item={option.listing} option={option}
            onePack={result.cost_basis === "one_pack"} display={result.display_price} language={language} />)}
        </View>
      ))}
      {!result.is_sample && <CommunityOptions coverage={result.coverage} language={language} />}
      {result.alternatives.length > 0 && result.matches.length === 0 &&
        <Body>{text.alternatives} · {result.alternatives.map((item) => label(language, item)).join(", ")}</Body>}
    </View>
  );
}

const styles = StyleSheet.create({
  results: { gap: t.space.lg },
  group: { gap: t.space.sm },
  badges: { flexDirection: "row", flexWrap: "wrap", gap: t.space.xs },
  facts: { flexDirection: "row", flexWrap: "wrap", gap: t.space.sm, borderTopWidth: 1,
    borderTopColor: t.color.line, paddingTop: t.space.sm },
  fact: { flexBasis: 130, flexGrow: 1 },
});
