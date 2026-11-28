import { useEffect, useRef, useState } from "react";
import { Linking, ScrollView, StatusBar, StyleSheet, Text, View } from "react-native";
import { currency } from "@ciclolocal/api-client";
import { siteLink } from "../api/demo";
import { productCategories } from "../domain/catalogue";
import { CatalogueFeature } from "../features/CatalogueFeature";
import type { Consumer } from "../features/useConsumer";
import { copy, label } from "../i18n/copy";
import { catalogueCopy } from "../i18n/catalogue";
import { tokens as t } from "../theme/tokens";
import { Badge, Body, Button, Card, ChoiceGroup, Heading, Input, Status, styles as common } from "./primitives";
import { Results } from "./Results";

const categories = ["disposable", "reusable", "either", "unsure"] as const;
const careOptions = ["yes", "no", "unknown"] as const;
const deliveryOptions = ["local", "nearby", "delivery_only"] as const;
const absorbencyOptions = ["unknown", "light", "moderate", "heavy"] as const;
const sizeOptions = ["unknown", "regular", "long"] as const;

export function ConsumerView({ model }: { model: Consumer }) {
  const { language, view, busy, error, notice } = model;
  const text = copy(language);
  const scroll = useRef<ScrollView>(null);
  useEffect(() => scroll.current?.scrollTo({ y: 0, animated: false }), [view]);
  return (
    <ScrollView ref={scroll} style={styles.screen} contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
      <StatusBar barStyle="dark-content" />
      <View style={styles.header}>
        <Text style={styles.brand}>CicloLocal</Text>
        <Button secondary disabled={!!busy} onPress={() => model.setLanguage(language === "es" ? "en" : "es")}>
          {language === "es" ? "English" : "Español"}
        </Button>
      </View>
      <View style={common.row}>
        <Button selected={view === "search"} disabled={!!busy} onPress={() => model.changeView("search")}>{text.search}</Button>
        <Button selected={view === "catalogue"} disabled={!!busy} onPress={() => model.changeView("catalogue")}>{catalogueCopy(language).title}</Button>
        <Button selected={view === "plan"} disabled={!!busy} onPress={() => model.changeView("plan")}>{text.plan}</Button>
      </View>
      {error && view === "plan" && <Status kind="error">{error}</Status>}
      {notice && <Status>{notice}</Status>}
      {view === "search" && <Search model={model} />}
      {view === "catalogue" && <CatalogueFeature language={language} onPlan={model.planForListing} />}
      {view === "plan" && <Saved model={model} />}
      <View style={styles.footer}>
        <Button secondary onPress={() => void Linking.openURL("https://www.unicef.org/supply/menstrual-hygiene-products")}>{text.education}</Button>
        <Button secondary onPress={() => void Linking.openURL(siteLink(language))}>{text.site}</Button>
        <Button secondary disabled={!!busy} onPress={() => model.setResetting(!model.resetting)}>{text.reset}</Button>
        {model.resetting && <Card>
          <Body>{text.resetHint}</Body>
          <View style={common.row}>
            <Button onPress={model.reset} disabled={!!busy}>{text.resetConfirm}</Button>
            <Button secondary onPress={() => model.setResetting(false)}>{text.cancel}</Button>
          </View>
        </Card>}
      </View>
    </ScrollView>
  );
}

function Search({ model }: { model: Consumer }) {
  const { language, draft, catalog, catalogLoading, catalogError, matches, assistant, busy } = model;
  const [extra, setExtra] = useState(false);
  const [tryAssistant, setTryAssistant] = useState(false);
  const text = copy(language);
  function terms<T extends string>(items: readonly T[]) {
    return items.map((id) => ({ id, label: label(language, id) }));
  }
  const example = assistant?.preferences;
  const regionName = (id: string | null | undefined) => catalog?.regions.find((region) => region.id === id)?.name ?? text.unknown;
  return <>
    <View style={styles.lead}>
      <Heading primary>{text.title}</Heading>
      <Body>{text.intro}</Body>
      <View style={styles.context}><Badge>{text.demo}</Badge><Body muted>{text.sampleIntro}</Body></View>
    </View>
    <Card>
      <Heading>{text.criteria}</Heading>
      {catalogLoading && <Status kind="busy">{text.busy}</Status>}
      {catalogError && <>
        <Status kind="error">{text.catalogFailure}</Status>
        <Button secondary onPress={model.retryCatalog}>{text.retry}</Button>
      </>}
      {catalog && <ChoiceGroup label={text.region} value={draft.region_id}
        options={catalog.regions.map((region) => ({ id: region.id, label: region.name }))}
        onChange={(region_id) => model.updateDraft({ ...draft, region_id })} disabled={!!busy} />}
      <View style={styles.fields}>
        <Input label={text.budget} value={draft.budget} editable={!busy}
          onChangeText={(budget) => model.updateDraft({ ...draft, budget })} keyboardType="number-pad"
          placeholder={text.optional} maxLength={9} />
        <Input label={text.quantity} value={draft.units} editable={!busy}
          onChangeText={(units) => model.updateDraft({ ...draft, units })} keyboardType="number-pad"
          placeholder={text.optional} maxLength={4} />
      </View>
      <ChoiceGroup label={text.product} value={draft.product_preference} options={terms(categories)}
        onChange={(product_preference) => model.updateDraft({ ...draft, product_preference, category: null })} disabled={!!busy} />
      {(extra || draft.category) && <ChoiceGroup label={catalogueCopy(language).category}
        value={draft.category ?? ""} disabled={!!busy}
        options={[{ id: "", label: catalogueCopy(language).all }, ...terms(productCategories)]}
        onChange={(category) => model.updateDraft({
          ...draft, category: category || null, product_preference: category ? "either" : draft.product_preference,
        })} />}
      {draft.product_preference !== "disposable" && <ChoiceGroup
        label={text.care} value={draft.care_access} options={terms(careOptions)}
        onChange={(care_access) => model.updateDraft({ ...draft, care_access })} disabled={!!busy} />}
      <View style={common.row}>
        <Button secondary onPress={() => setExtra(!extra)}>{extra ? text.less : text.more}</Button>
        <Button secondary onPress={() => setTryAssistant(!tryAssistant)}>{text.assist}</Button>
      </View>
      {extra && <>
        <ChoiceGroup label={text.pickup} value={draft.pickup} options={terms(deliveryOptions)}
          onChange={(pickup) => model.updateDraft({ ...draft, pickup })} disabled={!!busy} />
        <ChoiceGroup label={text.absorbency} value={draft.absorbency ?? "unknown"} options={terms(absorbencyOptions)}
          onChange={(item) => model.updateDraft({ ...draft, absorbency: item === "unknown" ? null : item })} disabled={!!busy} />
        <ChoiceGroup label={text.size} value={draft.size ?? "unknown"} options={terms(sizeOptions)}
          onChange={(item) => model.updateDraft({ ...draft, size: item === "unknown" ? null : item })} disabled={!!busy} />
      </>}
      {tryAssistant && <>
        <Body muted>{text.assistantHint}</Body>
        <Button secondary disabled={!!busy} onPress={() => model.assist(text.example1)}>{text.example1}</Button>
        <Button secondary disabled={!!busy} onPress={() => model.assist(text.example2)}>{text.example2}</Button>
        {busy === "assist" && <Status kind="busy">{text.assistantBusy}</Status>}
        {assistant && <Status>{assistant.message}</Status>}
        {example && <>
          <Body>{text.region} · {regionName(example.region_id)}{"\n"}
            {text.product} · {label(language, example.product_preference ?? "unknown")}{"\n"}
            {text.budget} · {currency(example.budget_crc, language, text.unknown)}{"\n"}
            {text.quantity} · {example.quantity ?? text.unknown}{"\n"}
            {text.care} · {label(language, example.care_access ?? "unknown")}</Body>
          <Button secondary onPress={model.applyAssistant}>{text.useExample}</Button>
        </>}
      </>}
      {model.error && !matches && <Status kind="error">{model.error}</Status>}
      <Button disabled={!!busy || !catalog} onPress={model.match}>{busy === "match" ? text.matching : text.submit}</Button>
    </Card>
    {matches && <>
      <Results result={matches} language={language} />
      {model.error && <Status kind="error">{model.error}</Status>}
      <Button disabled={!!busy} onPress={model.save}>{busy === "save" ? text.saving : text.save}</Button>
    </>}
  </>;
}

function Saved({ model }: { model: Consumer }) {
  const { language, plan, planKey, recovery, busy, dismissed } = model;
  const text = copy(language);
  const region = model.catalog?.regions.find((item) => item.id === plan?.preferences.region_id);
  return <>
    <Heading primary>{text.plan}</Heading>
    {busy === "open" && <Status kind="busy">{text.loading}</Status>}
    {plan && planKey ? <>
      <Card>
        <Heading>{text.saved}</Heading>
        <Body>{text.savedInfo}</Body>
        <Body selectable>{text.planId} · {planKey.id}</Body>
        <Body selectable>{text.planKey} · {planKey.token}</Body>
        <Heading>{text.summary}</Heading>
        <Body>{region?.name ?? plan.preferences.region_id} · {label(language, plan.preferences.category ?? plan.preferences.product_preference ?? "unsure")}</Body>
        <Body>{text.budget} · {currency(plan.preferences.budget_crc, language, text.unknown)}</Body>
        <Body>{text.quantity} · {plan.preferences.quantity ?? text.unknown}</Body>
      </Card>
      <Card>
        <Heading>{text.consent}</Heading>
        <Body>{plan.demand_id ? text.consentSaved : text.consentInfo}</Body>
        <View style={common.row}>
          <Button disabled={!!busy} onPress={model.consent}>{busy === "consent" ? text.busy : plan.demand_id ? text.withdraw : text.consentButton}</Button>
          {!plan.demand_id && !dismissed && <Button secondary onPress={model.decline}>{text.noConsent}</Button>}
        </View>
      </Card>
      {plan.snapshot_stale && <Status>{catalogueCopy(language).savedStale}</Status>}
      <Results result={plan.result} language={language} />
    </> : busy !== "open" && <Body>{text.noPlan}</Body>}
    <Card>
      <Heading>{text.reopen}</Heading>
      <Input label={text.planId} value={recovery.id} editable={!busy} autoCapitalize="none" autoCorrect={false}
        onChangeText={(id) => model.setRecovery({ ...recovery, id })} />
      <Input label={text.planKey} value={recovery.token} editable={!busy} autoCapitalize="none" autoCorrect={false}
        secureTextEntry onChangeText={(token) => model.setRecovery({ ...recovery, token })} />
      <Button disabled={!!busy} onPress={model.reopen}>{text.load}</Button>
    </Card>
  </>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: t.color.background },
  container: {
    alignSelf: "center", width: "100%", maxWidth: t.layout.content, gap: t.space.lg,
    paddingHorizontal: t.space.md, paddingTop: t.space.lg, paddingBottom: t.space.xxl,
  },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: t.space.xs },
  brand: { color: t.color.accent, fontWeight: "800", fontSize: t.text.heading },
  lead: { gap: t.space.sm },
  context: { gap: t.space.xs },
  fields: { flexDirection: "row", flexWrap: "wrap", gap: t.space.md },
  footer: { gap: t.space.sm, alignItems: "flex-start", marginTop: t.space.md },
});
