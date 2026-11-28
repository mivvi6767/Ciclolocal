import { StyleSheet, View } from "react-native";
import { currency, dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { copy, label } from "../i18n/copy";
import { tokens as t } from "../theme/tokens";
import { Badge, Body, Card, Heading, Status } from "./primitives";

function Listing({ option, language }: { option: API["ProductOption"]; language: Language }) {
  const text = copy(language);
  const item = option.listing;
  const facts = [
    [text.total, currency(option.total_crc, language, text.unknown)],
    [text.pack, currency(item.price_crc, language, text.unknown)],
    [text.perPack, item.pack_quantity ?? text.unknown],
    [text.access, label(language, item.access_type)],
    [text.checked, dateLabel(item.verified_at, language, text.unknown)],
  ];
  return <Card>
    <Heading level={4}>{item.name[language]}</Heading>
    <Body muted>{item.location[language]}</Body>
    <Badge>{label(language, option.stock_status)}</Badge>
    <View style={styles.facts}>
      {facts.map(([name, value]) => <View key={name} style={styles.fact}>
        <Body muted>{name}</Body>
        <Body>{value}</Body>
      </View>)}
    </View>
    {option.reasons.map((reason) => <Body key={reason} muted>{label(language, reason)}</Body>)}
  </Card>;
}

export function Results({ result, language }: { result: API["Recommendations"]; language: Language }) {
  const text = copy(language);
  const groups: [string, API["ProductOption"][]][] = [
    [text.matches, result.matches], [text.verify, result.verify_first], [text.over, result.over_budget],
    [text.community, result.community],
  ];
  return (
    <View style={styles.results}>
      <Heading>{text.results}</Heading>
      {result.matches.length === 0 ? <Status>{text.empty}</Status> : <Body muted>{text.review}</Body>}
      {groups.filter(([, options]) => options.length > 0).map(([title, options]) => (
        <View key={title} style={styles.group}>
          <Heading level={3}>{title}</Heading>
          {options.map((option) => <Listing key={option.listing.id} option={option} language={language} />)}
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
  facts: { flexDirection: "row", flexWrap: "wrap", gap: t.space.sm, borderTopWidth: 1,
    borderTopColor: t.color.line, paddingTop: t.space.sm },
  fact: { flexBasis: 130, flexGrow: 1 },
});
