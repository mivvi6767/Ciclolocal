import { useState } from "react";
import { View } from "react-native";
import type { API, Language } from "@ciclolocal/api-client";
import { countryCurrency, defaultBudget } from "../domain/discovery";
import type { CatalogueModel } from "../features/CatalogueFeature";
import { catalogueCopy } from "../i18n/catalogue";
import { discoveryCopy } from "../i18n/discovery";
import { AreaFields, BudgetFields, CoverageNote, DisplayCurrencyField, DistanceField, PriceNotes } from "./DiscoveryFields";
import { CommunityOptions } from "./CommunityOptions";
import { ProductChoices } from "./ProductChoices";
import { ProductCard } from "./Results";
import { groupOffers } from "../domain/productGroups";
import { Badge, Body, Button, Card, ChoiceGroup, Heading, Input, Status, styles } from "./primitives";

export function CatalogueView({ model, language, onPlan, onGuide, live }: {
  model: CatalogueModel; language: Language; live: boolean; onPlan: (item: API["Listing"]) => void; onGuide: () => void;
}) {
  const { filters, setFilters, data, busy, error, countryFallback } = model;
  const [advanced, setAdvanced] = useState(false);
  const text = catalogueCopy(language);
  const discovery = discoveryCopy(language);
  return <>
    <Heading primary>{text.title}</Heading>
    <Body>{live ? (language === "en" ? "Browse source-attributed offers and check the date on each listing."
      : "Explora ofertas con sus fuentes y consulta la fecha de cada una.") : text.intro}</Body>
    {!live && <Badge>{text.sample}</Badge>}
    <Card>
      <Heading>{discovery.where}</Heading>
      <AreaFields language={language} live={live} value={filters.area} disabled={busy}
        onChange={(area) => setFilters(area.country === filters.area.country ? { ...filters, area }
          : { ...filters, area, budget: defaultBudget(area.country), display_currency: countryCurrency(area.country),
            administrative_area_1: undefined, neighborhood: undefined })} />
    </Card>
    <Card>
      <Heading>{discovery.budgetQuestion}</Heading>
      <BudgetFields language={language} value={filters.budget} disabled={busy} country={filters.area.country}
        onChange={(budget) => setFilters({ ...filters, budget })} />
    </Card>
    <Card>
      <Heading>{discovery.chooseProducts}</Heading>
      <Input label={text.query} value={filters.q} editable={!busy} maxLength={100}
        onChangeText={(q) => setFilters({ ...filters, q })} />
      <ProductChoices language={language} selected={filters.categories ?? []} disabled={busy}
        onChange={(categories) => setFilters({ ...filters, categories })} />
      <View style={styles.row}><Button secondary onPress={onGuide}>{discovery.askGuide}</Button></View>
    </Card>
    <View style={styles.row}>
      <Button secondary expanded={advanced} onPress={() => setAdvanced(!advanced)}>{discovery.personalize}</Button>
    </View>
    {advanced && <Card>
      <DistanceField language={language} value={filters.area} disabled={busy}
        onChange={(area) => setFilters({ ...filters, area })} />
      {!live && <DisplayCurrencyField language={language} country={filters.area.country} disabled={busy}
        value={filters.display_currency ?? countryCurrency(filters.area.country)}
        onChange={(display_currency) => setFilters({ ...filters, display_currency })} />}
      {live && <>
        <Input label={language === "en" ? "Administrative area" : "Área administrativa"}
          value={filters.administrative_area_1 ?? ""} editable={!busy} maxLength={200}
          onChangeText={(administrative_area_1) => setFilters({ ...filters, administrative_area_1 })} />
        <Input label={language === "en" ? "Neighborhood" : "Barrio"} value={filters.neighborhood ?? ""}
          editable={!busy} maxLength={200} onChangeText={(neighborhood) => setFilters({ ...filters, neighborhood })} />
      </>}
      <ChoiceGroup label={text.sort} value={filters.sort === "distance" && !filters.area.locality ? "id" : filters.sort} disabled={busy}
        options={[
          { id: "id", label: text.defaultSort }, { id: "price_asc", label: text.priceSort },
          { id: "unit_price_asc", label: text.unitSort },
          ...(live && filters.area.locality ? [{ id: "distance" as const, label: language === "en" ? "Distance" : "Distancia" }] : []),
        ]}
        onChange={(sort) => setFilters({ ...filters, sort })} />
      {filters.sort === "unit_price_asc" && <Body muted>{text.unitHint}</Body>}
    </Card>}
    <Button onPress={model.search} disabled={busy}>{text.find}</Button>
    {error && <Status kind="error">{error}</Status>}
    {busy && <Status kind="busy">{text.loading}</Status>}
    {data && <>
      <Heading>{text.results}</Heading>
      <CoverageNote language={language} value={data.coverage} live={!data.is_sample} />
      {countryFallback && <Body muted>{discovery.countryCatalogue}</Body>}
      <PriceNotes language={language} budget={data.budget_estimate} display={data.display_price}
        unavailable={data.budget_conversion_unavailable} />
      {!data.listings.length && !busy && data.is_sample && (!data.coverage || !!data.coverage.sample_regions?.length) && <Status>{text.empty}</Status>}
      {!data.is_sample && !data.listings.length && <Status>{data.is_prototype
        ? language === "en" ? "No prototype observations match these filters." : "No hay observaciones piloto para estos filtros."
        : language === "en" ? "No verified offers match these filters." : "No hay ofertas verificadas que coincidan con estos filtros."}</Status>}
      {(data.products ?? groupOffers(data.listings)).map((product) => <ProductCard
        key={product.id} product={product} language={language} display={data.display_price} action={(item) =>
          <Button secondary onPress={() => onPlan(item)} disabled={busy}>{text.use}</Button>} />)}
      {!data.is_sample && <CommunityOptions coverage={data.coverage} language={language} />}
      {data.next_cursor && <Button secondary disabled={busy} onPress={model.more}>{text.more}</Button>}
    </>}
  </>;
}
