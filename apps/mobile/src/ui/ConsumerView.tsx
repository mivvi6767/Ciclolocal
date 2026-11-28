import { useEffect, useRef, useState } from "react";
import { Linking, ScrollView, StatusBar, StyleSheet, Text, View } from "react-native";
import { currency } from "@ciclolocal/api-client";
import { liveBuild, siteLink } from "../api/demo";
import { countryCurrency, countryName, defaultBudget, formatMoney, localityName } from "../domain/discovery";
import { CatalogueFeature } from "../features/CatalogueFeature";
import type { Consumer } from "../features/useConsumer";
import { copy, label } from "../i18n/copy";
import { catalogueCopy } from "../i18n/catalogue";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { Badge, Body, Button, Card, ChoiceGroup, Heading, Input, Status, styles as common } from "./primitives";
import { Results } from "./Results";
import { AreaFields, BudgetFields, DisplayCurrencyField, DistanceField } from "./DiscoveryFields";
import { GuideView } from "./GuideView";
import { ProductChoices } from "./ProductChoices";

const careOptions = ["yes", "no", "unknown"] as const;
const deliveryOptions = ["local", "nearby", "delivery_only"] as const;
const absorbencyOptions = ["unknown", "light", "moderate", "heavy"] as const;
const sizeOptions = ["unknown", "regular", "long"] as const;
const reuseOptions = ["either", "disposable", "reusable"] as const;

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
        <Button selected={view === "guide"} disabled={!!busy} onPress={() => model.changeView("guide")}>{discoveryCopy(language).guide}</Button>
        <Button selected={view === "plan"} disabled={!!busy} onPress={() => model.changeView("plan")}>{text.plan}</Button>
      </View>
      {error && view === "plan" && <Status kind="error">{error}</Status>}
      {notice && <Status>{notice}</Status>}
      {view === "search" && <Search model={model} />}
      {view === "catalogue" && <CatalogueFeature language={language} live={(model.catalog?.is_sample === false || (!model.catalog && liveBuild))} onPlan={model.planForListing}
        onGuide={() => model.changeView("guide")} />}
      {view === "guide" && <GuideView key={language} language={language} model={model.guide}
        onDiscover={model.discoverFromGuide} />}
      {view === "plan" && <Saved model={model} />}
      <View style={styles.footer}>
        <Button secondary onPress={() => void Linking.openURL("https://sdgs.un.org/goals/goal6")}>{text.impact}</Button>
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
  const { language, draft, matches, busy } = model;
  const [extra, setExtra] = useState(false);
  const live = model.catalog?.is_sample === false || matches?.is_sample === false || (!model.catalog && liveBuild);
  const text = copy(language);
  const discovery = discoveryCopy(language);
  function terms<T extends string>(items: readonly T[]) {
    return items.map((id) => ({ id, label: label(language, id) }));
  }
  return <>
    <View style={styles.lead}>
      <Heading primary>{text.title}</Heading>
      <Body>{text.intro}</Body>
      {live ? <Body muted>{language === "en" ? "Compare published offers and check their sources."
        : "Compara ofertas publicadas y consulta sus fuentes."}</Body>
        : <View style={styles.context}><Badge>{text.demo}</Badge><Body muted>{text.sampleIntro}</Body></View>}
    </View>
    <Card>
      <Heading>{discovery.where}</Heading>
      <AreaFields language={language} live={live} value={draft.area} disabled={!!busy}
        onChange={(area) => model.updateDraft(area.country === draft.area.country ? { ...draft, area }
          : { ...draft, area, budget: defaultBudget(area.country), display_currency: countryCurrency(area.country) })} />
    </Card>
    <Card>
      <Heading>{discovery.budgetQuestion}</Heading>
      <BudgetFields language={language} value={draft.budget} disabled={!!busy}
        country={draft.area.country}
        onChange={(budget) => model.updateDraft({ ...draft, budget })} />
    </Card>
    <Card>
      <Heading>{discovery.chooseProducts}</Heading>
      <ProductChoices language={language} selected={draft.categories ?? []} disabled={!!busy}
        onChange={(categories) => model.updateDraft({ ...draft, categories })} />
      <View style={common.row}>
        <Button secondary disabled={!!busy} onPress={() => model.changeView("guide")}>{discovery.askGuide}</Button>
      </View>
    </Card>
    <View style={common.row}>
      <Button secondary expanded={extra} onPress={() => setExtra(!extra)}>{discovery.personalize}</Button>
    </View>
    {extra && <Card>
        <DistanceField language={language} value={draft.area} disabled={!!busy}
          onChange={(area) => model.updateDraft({ ...draft, area })} />
        {!live && <DisplayCurrencyField language={language} country={draft.area.country} disabled={!!busy}
          value={draft.display_currency ?? countryCurrency(draft.area.country)}
          onChange={(display_currency) => model.updateDraft({ ...draft, display_currency })} />}
        <Input label={language === "en" ? "Requested units (optional)" : "Unidades solicitadas (opcional)"}
          value={draft.quantity == null ? "" : String(draft.quantity)} editable={!busy} keyboardType="number-pad" maxLength={4}
          onChangeText={(value) => {
            if (value === "" || (/^[1-9]\d{0,3}$/.test(value) && Number(value) <= 1000)) {
              model.updateDraft({ ...draft, quantity: value ? Number(value) : undefined });
            }
          }} />
        <ChoiceGroup label={discovery.preference} value={draft.reusability ?? "either"} options={terms(reuseOptions)}
          onChange={(value) => model.updateDraft({ ...draft, reusability: value === "either" ? undefined : value })}
          disabled={!!busy} />
        <ChoiceGroup label={text.care} value={draft.care_access} options={terms(careOptions)}
          onChange={(care_access) => model.updateDraft({ ...draft, care_access })} disabled={!!busy} />
        <ChoiceGroup label={text.pickup} value={draft.pickup} options={terms(deliveryOptions)}
          onChange={(pickup) => model.updateDraft({ ...draft, pickup })} disabled={!!busy} />
        <ChoiceGroup label={text.absorbency} value={draft.absorbency ?? "unknown"} options={terms(absorbencyOptions)}
          onChange={(item) => model.updateDraft({ ...draft, absorbency: item === "unknown" ? null : item })} disabled={!!busy} />
        <ChoiceGroup label={text.size} value={draft.size ?? "unknown"} options={terms(sizeOptions)}
          onChange={(item) => model.updateDraft({ ...draft, size: item === "unknown" ? null : item })} disabled={!!busy} />
    </Card>}
    {model.error && !matches && <Status kind="error">{model.error}</Status>}
    <Button disabled={!!busy} onPress={model.match}>{busy === "match" ? text.matching : text.submit}</Button>
    {matches && <>
      <Results result={matches} language={language} />
      {matches.is_sample && matches.outcome !== "matched" && matches.coverage?.locality && <Body muted>{text.optionalGap}</Body>}
      {model.error && <Status kind="error">{model.error}</Status>}
      {matches.coverage?.status !== "ambiguous" && matches.coverage?.status !== "unverified" &&
        <Button disabled={!!busy} onPress={model.save}>{busy === "save" ? text.saving : text.save}</Button>}
    </>}
  </>;
}

function Saved({ model }: { model: Consumer }) {
  const { language, plan, planKey, recovery, busy, dismissed } = model;
  const text = copy(language);
  const region = model.catalog?.regions.find((item) => item.id === plan?.preferences.region_id);
  const coverage = plan?.result.coverage;
  const place = coverage?.locality ? localityName(coverage.locality)
    : coverage ? countryName(coverage.country, language)
    : region?.name ?? plan?.preferences.region_id;
  const products = plan?.preferences.categories?.map((category) => label(language, category)).join(", ")
    || label(language, plan?.preferences.category ?? plan?.preferences.product_preference ?? "unsure");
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
        <Body>{place} · {products}</Body>
        {plan.preferences.budget_crc != null && <Body>{text.budget} · {currency(plan.preferences.budget_crc, language, text.unknown)}</Body>}
        {plan.preferences.budget_input && <Body>{text.budget} · {formatMoney(plan.preferences.budget_input.amount, plan.preferences.budget_input.currency, language, true)}</Body>}
        {plan.preferences.quantity != null && <Body>{text.quantity} · {plan.preferences.quantity}</Body>}
      </Card>
      {plan.is_sample && (!coverage || coverage.anchor_region || coverage.locality?.division || plan.demand_id) && <Card>
        <Heading>{text.consent}</Heading>
        <Body>{plan.demand_id ? text.consentSaved : text.consentInfo}</Body>
        <View style={common.row}>
          <Button disabled={!!busy} onPress={model.consent}>{busy === "consent" ? text.busy : plan.demand_id ? text.withdraw : text.consentButton}</Button>
          {!plan.demand_id && !dismissed && <Button secondary onPress={model.decline}>{text.noConsent}</Button>}
        </View>
      </Card>}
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
  footer: { gap: t.space.sm, alignItems: "flex-start", marginTop: t.space.md },
});
