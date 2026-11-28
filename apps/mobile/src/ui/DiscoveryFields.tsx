import { StyleSheet, View, useWindowDimensions } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import {
  budgetPresets, countries, countryCurrencies, countryName, formatMoney, localityName, radii,
  type AreaDraft, type BudgetDraft, type Currency,
} from "../domain/discovery";
import { useLocalitySearch } from "../features/useLocalitySearch";
import { copy } from "../i18n/copy";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";
import { LocationInput } from "./LocationInput";
import { SelectField } from "./SelectField";
import { Body, Button, ChoiceGroup, Input, Status, styles } from "./primitives";

export function AreaFields({ value, onChange, disabled, language }: {
  value: AreaDraft; onChange: (area: AreaDraft) => void; disabled: boolean; language: Language;
}) {
  const text = discoveryCopy(language);
  const { places, error, pending, approximate, reset, locate } = useLocalitySearch(language, value);
  const { width } = useWindowDimensions();
  const wide = width >= t.layout.narrow;
  return <>
    <View style={wide ? layout.columns : layout.stack}>
      <View style={wide && layout.country}>
        <SelectField label={text.country} value={value.country} disabled={disabled} cancelLabel={copy(language).cancel}
          options={countries.map((id) => ({ id, label: countryName(id, language) }))}
          onChange={(country) => {
            if (country === value.country) return;
            reset();
            onChange({ ...value, country, town: "", locality: undefined });
          }} />
      </View>
      <View style={wide && layout.locality}>
        <LocationInput label={text.locality} hint={text.townHint} listLabel={text.pickPlace} value={value.town}
          places={places} approximate={approximate} disabled={disabled} busy={!!pending}
          onChange={(town) => {
            if (town.trim() !== value.town.trim() || value.locality) reset();
            onChange({ ...value, town, locality: undefined });
          }}
          onChoose={(locality) => {
            reset();
            onChange({ ...value, town: localityName(locality), locality });
          }} />
      </View>
    </View>
    <View style={styles.row}>
      <Button secondary disabled={disabled || pending === "locating"} onPress={() => void locate()}>{text.useLocation}</Button>
    </View>
    {pending && <Status kind="busy">{text[pending]}</Status>}
    {error && <Status>{text[error]}</Status>}
    {places?.length === 0 && <Status>{text.noPlaces}</Status>}
    {approximate && <Body muted>{text.nearbyPlace}</Body>}
  </>;
}

export function DistanceField({ value, onChange, disabled, language }: {
  value: AreaDraft; onChange: (area: AreaDraft) => void; disabled: boolean; language: Language;
}) {
  const text = discoveryCopy(language);
  return <>
    <ChoiceGroup label={text.radiusLabel} value={String(value.radius ?? 0)} disabled={disabled}
      options={[...radii.map((radius) => ({ id: String(radius), label: radius + " km" })), { id: "0", label: text.noDistance }]}
      onChange={(radius) => onChange({ ...value, radius: Number(radius) || null })} />
    <Body muted>{text.radiusHint}</Body>
  </>;
}

function CurrencyField({ value, onChange, label, country, language, disabled }: {
  value: Currency; onChange: (currency: Currency) => void; label: string;
  country: AreaDraft["country"]; language: Language; disabled: boolean;
}) {
  return <SelectField label={label} value={value} disabled={disabled} cancelLabel={copy(language).cancel}
    options={countryCurrencies(country).map((id) => ({ id, label: id }))} onChange={onChange} />;
}

export function DisplayCurrencyField({ value, onChange, country, disabled, language }: {
  value: Currency; onChange: (currency: Currency) => void;
  country: AreaDraft["country"]; disabled: boolean; language: Language;
}) {
  return <CurrencyField value={value} onChange={onChange} label={discoveryCopy(language).priceCurrency}
    country={country} disabled={disabled} language={language} />;
}

export function BudgetFields({ value, onChange, disabled, language, country }: {
  value: BudgetDraft; onChange: (budget: BudgetDraft) => void; disabled: boolean;
  language: Language; country: AreaDraft["country"];
}) {
  const text = discoveryCopy(language);
  function chooseAmount(amount: string) {
    onChange({ ...value, amount, mode: "amount" });
  }
  return <>
    <View style={layout.columns}>
      <View style={layout.locality}>
        <Input label={text.budget} value={value.mode === "free" ? "0" : value.amount} editable={!disabled}
          maxLength={12} keyboardType="decimal-pad" onChangeText={chooseAmount} />
      </View>
      <View style={layout.currency}>
        <CurrencyField label={text.currency} value={value.currency} country={country} language={language} disabled={disabled}
          onChange={(currency) => {
            if (currency !== value.currency) onChange({ ...value, currency, amount: "" });
          }} />
      </View>
    </View>
    <View style={styles.row}>
      {budgetPresets(value.currency).map((amount) => <Button key={amount} disabled={disabled}
        selected={value.mode === "amount" && value.amount === String(amount)}
        onPress={() => chooseAmount(String(amount))}>{formatMoney(amount, value.currency, language)}</Button>)}
    </View>
    <View style={styles.row}>
      <Button disabled={disabled} selected={value.mode === "free"}
        onPress={() => onChange({ ...value, mode: "free", amount: "" })}>{text.free}</Button>
      <Button disabled={disabled} selected={value.mode === "open"}
        onPress={() => onChange({ ...value, mode: "open", amount: "" })}>{text.noBudget}</Button>
    </View>
  </>;
}

export function CoverageNote({ value, language }: { value?: API["SearchCoverage"] | null; language: Language }) {
  if (!value) return null;
  const text = discoveryCopy(language);
  if (value.status === "ambiguous" || value.status === "unverified") {
    return <View style={layout.stack}>
      <Status>{text[value.status]}</Status>
      {value.radius_km && <Body muted>{text.noCoordinates}</Body>}
    </View>;
  }
  return <>
    <Body muted>
      {value.locality ? localityName(value.locality) : text.countryWide} · {countryName(value.country, language)}
      {value.radius_km && value.distance_available !== false ? " · " + text.range + " " + value.radius_km + " km" : ""}
    </Body>
    {value.radius_km && value.distance_available === false && <Body muted>{text.noCoordinates}</Body>}
    {!value.sample_regions?.length && <Status>{text.outside}</Status>}
  </>;
}

export function PriceNotes({ budget, display, unavailable, language }: {
  budget?: API["BudgetEstimate"] | null; display?: API["DisplayPrice"] | null; unavailable?: boolean;
  language: Language;
}) {
  const text = discoveryCopy(language);
  const reference = display?.reference_date ?? budget?.reference_date;
  return <>
    {budget && <Body>{text.equivalent} · {formatMoney(budget.amount, budget.currency, language, true)}
      {budget.currency !== "CRC" && " ≈ " + formatMoney(budget.amount_crc, "CRC", language, true)}</Body>}
    {unavailable ? <Status>{text.noBudgetRate}</Status>
      : display && !display.rate_from_crc && <Status>{text.noDisplayRate}</Status>}
    {reference && <Body muted>{text.rateDate} · {dateLabel(reference, language, "")} · Frankfurter</Body>}
  </>;
}

const layout = StyleSheet.create({
  columns: { flexDirection: "row", alignItems: "flex-start", gap: t.space.sm },
  stack: { gap: t.space.sm },
  country: { flex: 2, minWidth: 0 },
  locality: { flex: 3, minWidth: 0 },
  currency: { flex: 2, minWidth: 96 },
});
