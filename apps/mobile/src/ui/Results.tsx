import type { ReactNode } from "react";
import { StyleSheet, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { formatMoney } from "../domain/discovery";
import { copy, label } from "../i18n/copy";
import { catalogueCopy } from "../i18n/catalogue";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { CoverageNote, PriceNotes } from "./DiscoveryFields";
import { Badge, Body, Card, Heading, Status } from "./primitives";

export function ListingCard({ item, option, onePack, display, language, children }: {
  item: API["Listing"]; option?: API["ProductOption"]; onePack?: boolean;
  display?: API["DisplayPrice"] | null; language: Language; children?: ReactNode;
}) {
  const text = copy(language);
  const catalogue = catalogueCopy(language);
  const discovery = discoveryCopy(language);
  const money = (value: string | number | null | undefined) => {
    if (value == null) return text.unknown;
    const original = formatMoney(value, item.currency ?? "CRC", language);
    if (!display?.rate_from_crc || display.currency === "CRC") return original;
    const converted = formatMoney(Number(value) * Number(display.rate_from_crc), display.currency, language, true);
    return "≈ " + converted + "\n" + discovery.original + " · " + original;
  };
  const date = (value: string | null | undefined) => dateLabel(value, language, text.unknown);
  const stock = option ? label(language, option.stock_status)
    : item.stock_observation_status === "stale" ? label(language, "outdated")
    : item.stock_observation_status === "unverified" ? catalogue.stockUnverified
    : label(language, item.availability ?? "unknown");
  const facts = [
    [text.pack, money(item.price_crc)],
    [catalogue.unit, money(item.unit_price_crc)],
    [text.perPack, item.pack_quantity ?? text.unknown],
    [catalogue.unitKind, label(language, "unit_" + (item.unit_kind ?? "unknown"))],
    [text.access, label(language, item.access_type)],
    [catalogue.priceStatus, label(language, "price_" + (item.price_status ?? "unverified"))],
    [catalogue.priceDate, date(item.price_observed_at ?? item.verified_at)],
    [catalogue.stockDate, date(item.availability_observed_at ?? (item.observation_id ? null : item.verified_at))],
    [catalogue.source, item.source_label ?? item.source],
  ];
  if (option) facts.unshift([onePack ? discovery.packTotal : text.total, money(option.total_crc)]);
  if (option?.total_crc == null && option?.pack_subtotal_crc != null) {
    facts.push([catalogue.subtotal, money(option.pack_subtotal_crc)]);
  }
  if (item.promotion_expires_at) facts.push([catalogue.expiry, date(item.promotion_expires_at)]);
  if (item.delivery) facts.push([catalogue.delivery, money(item.shipping_included ? 0 : item.delivery_fee_crc)]);
  if (item.observation_id) {
    facts.push([catalogue.service, money(item.mandatory_fee_crc)]);
    facts.push([catalogue.tax, label(language, item.tax_included == null ? "unknown" : item.tax_included ? "yes" : "no")]);
  }
  return <Card>
    <Heading level={option ? 4 : 3}>{item.name[language]}</Heading>
    <Body muted>{item.location[language]}</Body>
    {item.retailer_name && <Body muted>{item.retailer_name}</Body>}
    {!item.region_id && <Body muted>{catalogue.locationUnknown}</Body>}
    <View style={styles.badges}><Badge>{catalogue.sample}</Badge><Badge>{stock}</Badge></View>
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
      <CoverageNote value={result.coverage} language={language} />
      <PriceNotes budget={result.budget_estimate} display={result.display_price} language={language}
        unavailable={result.budget_conversion_unavailable} />
      {result.cost_basis === "one_pack" && <Body muted>{discovery.packBasis}</Body>}
      {result.matches.length > 0 ? <Body muted>{text.review}</Body>
        : (!result.coverage || !!result.coverage.sample_regions?.length) && <Status>{text.empty}</Status>}
      {!groups.some(([, options]) => options.length) && <Body muted>{result.free_only ? discovery.freeEmpty : discovery.tryWider}</Body>}
      {groups.filter(([, options]) => options.length > 0).map(([title, options]) => (
        <View key={title} style={styles.group}>
          <Heading level={3}>{title}</Heading>
          {options.map((option) => <ListingCard key={option.listing.id} item={option.listing} option={option}
            onePack={result.cost_basis === "one_pack"} display={result.display_price} language={language} />)}
        </View>
      ))}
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
