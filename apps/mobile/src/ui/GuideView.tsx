import { useState } from "react";
import { Linking, StyleSheet, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import type { GuideModel } from "../features/useGuide";
import { formatMoney } from "../domain/discovery";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { Body, Button, Card, Heading, Input, Status, styles as common } from "./primitives";

export function GuideView({ language, model, onDiscover }: {
  language: Language; model: GuideModel; onDiscover: (category?: API["Listing"]["category"] | null) => void;
}) {
  const { turns, send, busy, clear } = model;
  const [question, setQuestion] = useState("");
  const text = discoveryCopy(language);
  return <>
    <Heading primary>{text.guide}</Heading>
    <Body>{text.guideIntro}</Body>
    {!turns.length && <View style={common.row}>
      {text.starters.map((starter) => <Button key={starter} secondary disabled={busy}
        onPress={() => void send(starter)}>{starter}</Button>)}
    </View>}
    {turns.map((turn, index) => <View key={index} style={styles.turn}>
      <View style={styles.question}>
        <Body muted>{text.you}</Body>
        <Body selectable>{turn.question}</Body>
      </View>
      {turn.answer && <Card>
        <Body muted>{turn.answer.mode === "assisted" ? text.ai : text.reviewed}</Body>
        {turn.answer.cards.map((card) => <View key={card.title} style={styles.answer}>
          <Heading>{card.title}</Heading>
          <Body selectable>{card.body}</Body>
          <View style={common.row}>
            <Button secondary onPress={() => void Linking.openURL(card.source.url)}>{text.source + " · " + card.source.title}</Button>
          </View>
        </View>)}
        {!!turn.answer.catalogue_examples?.length && <View style={styles.answer}>
          <Heading>{language === "en" ? "Prototype catalogue examples" : "Ejemplos del catálogo piloto"}</Heading>
          {turn.answer.catalogue_examples.map((item) => <View key={item.id} style={styles.answer}>
            <Body>{item.name[language]}</Body>
            <Body muted>{[
              item.retailer_name,
              item.variant_label,
              item.currency && item.price_amount != null && formatMoney(item.price_amount, item.currency, language),
              dateLabel(item.price_observed_at, language, ""),
            ].filter(Boolean).join(" · ")}</Body>
            {item.source_url && <Button secondary onPress={() => void Linking.openURL(item.source_url!)}>
              {language === "en" ? "Check retailer listing" : "Consultar oferta original"}
            </Button>}
          </View>)}
        </View>}
        {turn.answer.product_context && <View style={common.row}>
          <Button secondary onPress={() => onDiscover(turn.answer?.product_context)}>{
            language === "es" ? "Buscar este tipo de producto" : "Find this type of product"
          }</Button>
        </View>}
      </Card>}
      {turn.error && <>
        <Status kind="error">{turn.error}</Status>
        {index === turns.length - 1 && <View style={common.row}>
          <Button secondary disabled={busy} onPress={() => void send(turn.question, true)}>{text.retry}</Button>
        </View>}
      </>}
    </View>)}
    {busy && <Status kind="busy">{text.thinking}</Status>}
    <Card>
      <Input label={text.ask} value={question} editable={!busy} multiline maxLength={600} onChangeText={setQuestion} />
      <Body muted>{text.privacy}</Body>
      <View style={common.row}>
        <Button disabled={busy || !question.trim()} onPress={() => {
          void send(question);
          setQuestion("");
        }}>{text.send}</Button>
        {!!turns.length && <Button secondary onPress={() => { setQuestion(""); clear(); }}>{text.clear}</Button>}
      </View>
    </Card>
  </>;
}

const styles = StyleSheet.create({
  turn: { gap: t.space.sm },
  question: {
    alignSelf: "flex-end", padding: t.space.md, gap: t.space.tiny,
    borderRadius: t.radius.control, backgroundColor: t.color.pale, maxWidth: "90%",
  },
  answer: { gap: t.space.xs },
});
