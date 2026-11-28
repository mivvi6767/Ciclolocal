import { useState } from "react";
import { View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { countries, currencies, localityName, type AreaDraft, type BudgetDraft } from "../domain/discovery";
import { useLocalitySearch } from "../features/useLocalitySearch";
import { discoveryCopy } from "../i18n/discovery";
import { Body, Button, ChoiceGroup, Input, Status, styles } from "./primitives";

function Selector<T extends string>({ title, value, choices, disabled, labelFor, onChange }: {
  title: string; value: T; choices: readonly T[]; disabled: boolean;
  labelFor: (id: T) => string; onChange: (id: T) => void;
}) {
  const [open, setOpen] = useState(false);
  return <View style={styles.field}>
    <Body>{title}</Body>
    <View style={styles.row}>
      <Button secondary expanded={open} disabled={disabled} onPress={() => setOpen(!open)}>{labelFor(value)}</Button>
    </View>
    {open && <ChoiceGroup label={title} value={value} disabled={disabled}
      options={choices.map((id) => ({ id, label: labelFor(id) }))}
      onChange={(id) => { onChange(id); setOpen(false); }} />}
  </View>;
}

export function countryName(country: AreaDraft["country"], language: Language) {
  return new Intl.DisplayNames([language], { type: "region" }).of(country) ?? country;
}

export function AreaFields({ value, onChange, disabled, language }: {
  value: AreaDraft; onChange: (value: AreaDraft) => void; disabled: boolean; language: Language;
}) {
  const text = discoveryCopy(language);
  const { places, error, busy, reset, find } = useLocalitySearch(language);
  const term = value.town.trim();
  return <>
    <Selector title={text.country} value={value.country} choices={countries} disabled={disabled}
      labelFor={(id) => countryName(id, language)}
      onChange={(country) => {
        if (country === value.country) return;
        reset();
        onChange({ ...value, country, town: "", locality: undefined, radius: "" });
      }} />
    <Input label={text.locality} value={value.town} editable={!disabled} maxLength={100}
      onChangeText={(town) => {
        reset();
        onChange({ ...value, town, locality: undefined });
      }} />
    <View style={styles.row}>
      <Button secondary disabled={disabled || busy || term.length < 2}
        onPress={() => void find({ country: value.country, query: term })}>{text.lookup}</Button>
    </View>
    {busy && <Status kind="busy">{text.searching}</Status>}
    {error && <Status kind="error">{error}</Status>}
    {places?.length === 0 && <Status>{text.noPlaces}</Status>}
    {!!places?.length && <ChoiceGroup label={text.pickPlace} value={value.locality?.id} disabled={disabled}
      options={places.map((place) => ({ id: place.id, label: localityName(place) }))}
      onChange={(id) => {
        const place = places.find((item) => item.id === id);
        if (!place) return;
        reset();
        onChange({ ...value, town: localityName(place), locality: place });
      }} />}
    <Input label={text.radiusLabel} value={value.radius} editable={!disabled} maxLength={3} keyboardType="number-pad"
      onChangeText={(radius) => onChange({ ...value, radius })} />
    <Body muted>{text.radiusHint}</Body>
  </>;
}

export function BudgetFields({ value, onChange, disabled, language }: {
  value: BudgetDraft; onChange: (value: BudgetDraft) => void; disabled: boolean; language: Language;
}) {
  const text = discoveryCopy(language);
  const names = new Intl.DisplayNames([language], { type: "currency" });
  return <View style={styles.row}>
    <Input label={text.budget} value={value.amount} editable={!disabled} maxLength={12} keyboardType="decimal-pad"
      onChangeText={(amount) => onChange({ ...value, amount })} />
    <Selector title={text.currency} value={value.currency} choices={currencies} disabled={disabled}
      labelFor={(id) => id + " · " + (names.of(id) ?? id)} onChange={(currency) => onChange({ ...value, currency })} />
  </View>;
}

export function CoverageNote({ value, language }: { value?: API["SearchCoverage"] | null; language: Language }) {
  if (!value) return null;
  const text = discoveryCopy(language);
  if (value.status === "ambiguous" || value.status === "unverified") return <Status>{text[value.status]}</Status>;
  return <>
    <Body muted>
      {value.locality ? localityName(value.locality) : text.countryWide} · {countryName(value.country, language)}
      {value.radius_km ? " · " + text.range + " " + value.radius_km + " km" : ""}
    </Body>
    {!value.sample_regions?.length && <Status>{text.outside}</Status>}
  </>;
}

export function BudgetNote({ value, language }: { value?: API["BudgetEstimate"] | null; language: Language }) {
  if (!value) return null;
  const text = discoveryCopy(language);
  const format = (amount: string, id: string) => new Intl.NumberFormat(language, {
    style: "currency", currency: id, currencyDisplay: "code", maximumFractionDigits: 2,
  }).format(Number(amount));
  return <View style={styles.field}>
    <Body>{text.equivalent} · {format(value.amount, value.currency)}
      {value.currency !== "CRC" && " ≈ " + format(value.amount_crc, "CRC")}</Body>
    {value.reference_date && <Body muted>{text.rateDate} · {dateLabel(value.reference_date, language, "")} · Frankfurter</Body>}
  </View>;
}
