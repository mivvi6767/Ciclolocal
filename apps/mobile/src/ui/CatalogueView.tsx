import { View } from "react-native";
import type { API, Language } from "@ciclolocal/api-client";
import { productCategories } from "../domain/catalogue";
import type { CatalogueModel } from "../features/CatalogueFeature";
import { catalogueCopy } from "../i18n/catalogue";
import { copy, label } from "../i18n/copy";
import { ListingCard } from "./Results";
import { Badge, Body, Button, Card, ChoiceGroup, Heading, Input, Status, styles } from "./primitives";

export function CatalogueView({ model, language, onPlan }: {
  model: CatalogueModel; language: Language; onPlan: (item: API["Listing"]) => void;
}) {
  const { filters, setFilters, data, busy, error } = model;
  const text = catalogueCopy(language);
  const common = copy(language);
  return <>
    <Heading primary>{text.title}</Heading>
    <Body>{text.intro}</Body>
    <Badge>{text.sample}</Badge>
    <Card>
      <Input label={text.query} value={filters.q} editable={!busy} maxLength={100}
        onChangeText={(q) => setFilters({ ...filters, q })} />
      <ChoiceGroup label={common.region} value={filters.region_id ?? ""}
        options={[{ id: "", label: text.anyRegion }, ...(data?.regions ?? []).map((region) => ({
          id: region.id, label: region.name,
        }))]}
        onChange={(region_id) => setFilters({ ...filters, region_id: region_id || undefined })} disabled={busy} />
      <ChoiceGroup label={text.category} value={filters.category ?? ""}
        options={[{ id: "", label: text.all }, ...productCategories.map((id) => ({ id, label: label(language, id) }))]}
        onChange={(category) => setFilters({ ...filters, category: category || undefined })} disabled={busy} />
      <Input label={text.budget} value={filters.budget} editable={!busy} maxLength={9} keyboardType="number-pad"
        onChangeText={(budget) => setFilters({ ...filters, budget })} />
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
      {!data.listings.length && !busy && <Status>{text.empty}</Status>}
      {data.listings.map((item) => <ListingCard key={item.id} item={item} language={language}>
        <View style={styles.row}>
          <Button secondary onPress={() => onPlan(item)} disabled={busy}>{text.use}</Button>
        </View>
      </ListingCard>)}
      {data.next_cursor && <Button secondary disabled={busy} onPress={model.more}>{text.more}</Button>}
    </>}
  </>;
}
