import { useState, type ReactNode } from "react";
import { Linking, StyleSheet, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import type { GuideModel } from "../features/useGuide";
import { formatMoney } from "../domain/discovery";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { Badge, Body, Button, Card, Heading, Input, Status, styles as common } from "./primitives";
import { Results } from "./Results";

function GuideEvidence({ language, children }: { language: Language; children: ReactNode }) {
  const [open, setOpen] = useState(true);
  return <View style={styles.evidence}>
    <Button secondary expanded={open} onPress={() => setOpen(!open)}>
      {language === "en" ? "Supporting source" : "Fuente de la respuesta"}
    </Button>
    {open && children}
  </View>;
}

export function GuideView({ language, model, onDiscover }: {
  language: Language; model: GuideModel; onDiscover: (category?: API["Listing"]["category"] | null) => void;
}) {
  const { turns, send, busy, clear } = model;
  const [question, setQuestion] = useState("");
  const text = discoveryCopy(language);
  const en = language === "en";
  const searchStatus = {
    needs_location: en ? "Choose a locality in product discovery or tell me your town and country." : "Elige una localidad en la búsqueda o dime tu localidad y país.",
    ambiguous_location: en ? "Several places match that name. Add the province or select your locality in product discovery." : "Varias localidades coinciden. Añade la provincia o elige tu localidad en la búsqueda.",
    needs_budget: en ? "Include an amount and currency, or set a budget in product discovery." : "Incluye un monto y la moneda, o fija un presupuesto en la búsqueda.",
    unavailable: en ? "Catalogue search is temporarily unavailable." : "La búsqueda del catálogo no está disponible temporalmente.",
    grounded: null, not_requested: null,
  };
  return <>
    <Card blush>
      <Heading primary>{text.guide}</Heading>
      <Body>{text.guideIntro}</Body>
    </Card>
    {!turns.length && <View style={common.row}>
      {text.starters.map((starter) => <Button key={starter} secondary disabled={busy}
        onPress={() => void send(starter)}>{starter}</Button>)}
    </View>}
    {turns.map((turn, index) => <View key={index} style={styles.turn}>
      <View style={styles.question}>
        <Body muted>{text.you}</Body>
        <Body selectable>{turn.question}</Body>
      </View>
      {turn.answer && <Card blush>
        <Body>{en ? "CicloLocal guide" : "Guía de CicloLocal"}</Body>
        <Badge>{turn.answer.mode === "assisted" ? text.ai : text.reviewed}</Badge>
        {turn.answer.ai_status === "provider_unavailable" && <Body muted>
          {en ? "AI is currently unavailable. Catalogue search and reviewed guidance are available." : "La IA no está disponible temporalmente. Puedes consultar el catálogo y la orientación revisada."}
        </Body>}
        {turn.answer.search_status && searchStatus[turn.answer.search_status] &&
          <Status>{searchStatus[turn.answer.search_status] ?? ""}</Status>}
        {turn.answer.offer_note && <View style={styles.answer}>
          <Heading>{turn.answer.offer_note.title}</Heading>
          <Body>{turn.answer.offer_note.body}</Body>
          <GuideEvidence language={language}>
            <Button secondary onPress={() => void Linking.openURL(turn.answer!.offer_note!.source.url)}>
              {text.source + " · " + turn.answer.offer_note.source.title}
            </Button>
          </GuideEvidence>
        </View>}
        {turn.answer.recommendations && <Results result={turn.answer.recommendations} language={language} showCommunity={false} />}
        {turn.answer.community_programs?.map((program) => <View key={program.id} style={styles.answer}>
          <Heading level={3}>{program.name}</Heading>
          <Body>{program.organization} · {program.details.method}</Body>
          <Body muted>{program.details.eligibility}</Body>
          <Button secondary onPress={() => void Linking.openURL(program.contact_url ?? program.source_url)}>
            {en ? "Check programme details" : "Consultar el programa"}
          </Button>
        </View>)}
        {turn.answer.cards.map((card) => <View key={card.title} style={styles.answer}>
          <Heading>{card.title}</Heading>
          <Body selectable>{card.body}</Body>
          <GuideEvidence language={language}>
            <Button secondary onPress={() => void Linking.openURL(card.source.url)}>{text.source + " · " + card.source.title}</Button>
          </GuideEvidence>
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
    borderRadius: t.radius.panel, backgroundColor: t.color.paper, maxWidth: "90%",
    borderWidth: 1, borderColor: t.color.softLine,
  },
  answer: { gap: t.space.xs },
  evidence: { gap: t.space.xs, alignItems: "flex-start" },
});
