import { View } from "react-native";
import type { API, Language } from "@ciclolocal/api-client";
import { productCategories } from "../domain/catalogue";
import type { CatalogueModel } from "../features/CatalogueFeature";
import { catalogueCopy } from "../i18n/catalogue";
import { label } from "../i18n/copy";
import { AreaFields, BudgetFields, BudgetNote, CoverageNote } from "./DiscoveryFields";
import { ListingCard } from "./Results";
import { Badge, Body, Button, Card, ChoiceGroup, Heading, Input, Status, styles } from "./primitives";

export function CatalogueView({ model, language, onPlan }: {
  model: CatalogueModel; language: Language; onPlan: (item: API["Listing"]) => void;
}) {
  const { filters, setFilters, data, busy, error } = model;
  const text = catalogueCopy(language);
  return <>
    <Heading primary>{text.title}</Heading>
    <Body>{text.intro}</Body>
    <Badge>{text.sample}</Badge>
    <Card>
      <Input label={text.query} value={filters.q} editable={!busy} maxLength={100}
        onChangeText={(q) => setFilters({ ...filters, q })} />
      <AreaFields language={language} value={filters.area} disabled={busy}
        onChange={(area) => setFilters({ ...filters, area })} />
      <ChoiceGroup label={text.category} value={filters.category ?? ""}
        options={[{ id: "", label: text.all }, ...productCategories.map((id) => ({ id, label: label(language, id) }))]}
        onChange={(category) => setFilters({ ...filters, category: category || undefined })} disabled={busy} />
      <BudgetFields language={language} value={filters.budget} disabled={busy}
        onChange={(budget) => setFilters({ ...filters, budget })} />
      <ChoiceGroup label={text.sort} value={filters.sort} disabled={busy}
        options={[
          { id: "id", label: text.defaultSort }, { id: "price_asc", label: text.priceSort },
          { id: "unit_price_asc", label: text.unitSort },
        ]}
        onChange={(sort) => setFilters({ ...filters, sort })} />
      {filters.sort === "unit_price_asc" && <Body muted>{text.unitHint}</Body>}
      <Button onPress={model.search} disabled={busy}>{text.find}</Button>
    </Card>
    {error && <Status kind="error">{error}</Status>}
    {busy && <Status kind="busy">{text.loading}</Status>}
    {data && <>
      <Heading>{text.results}</Heading>
      <CoverageNote language={language} value={data.coverage} />
      <BudgetNote language={language} value={data.budget_estimate} />
      {!data.listings.length && !busy && (!data.coverage || !!data.coverage.sample_regions?.length) && <Status>{text.empty}</Status>}
      {data.listings.map((item) => <ListingCard key={item.id} item={item} language={language}>
        <View style={styles.row}>
          <Button secondary onPress={() => onPlan(item)} disabled={busy}>{text.use}</Button>
        </View>
      </ListingCard>)}
      {data.next_cursor && <Button secondary disabled={busy} onPress={model.more}>{text.more}</Button>}
    </>}
  </>;
}
