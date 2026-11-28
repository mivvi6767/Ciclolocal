import { Linking, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { siteLink } from "../api/demo";
import { useCommunityLookup } from "../features/useCommunityLookup";
import { label } from "../i18n/copy";
import { Body, Button, Card, Heading, Status, styles } from "./primitives";

export function CommunityOptions({ coverage, language }: {
  coverage?: API["SearchCoverage"] | null; language: Language;
}) {
  const { country, programs, retailers, pending, error, lookupNearby, load } = useCommunityLookup(coverage, language);
  const en = language === "en";

  if (!country) return null;
  return <Card>
    <Heading>{en ? "Other ways to find products" : "Otras formas de encontrar productos"}</Heading>
    <View style={styles.row}>
      <Button secondary onPress={() => void load("directory")} disabled={!!pending}>
        {en ? "Community programs" : "Programas comunitarios"}
      </Button>
      {lookupNearby && <Button secondary onPress={() => void load("retailers")} disabled={!!pending}>
        {en ? "Look up nearby stores" : "Buscar comercios cercanos"}
      </Button>}
    </View>
    {pending && <Status kind="busy">{en ? "Looking up options…" : "Buscando opciones…"}</Status>}
    {error && <Status kind="error">{en ? "This lookup is unavailable. You can keep using the catalogue."
      : "La consulta no está disponible. Puedes seguir usando el catálogo."}</Status>}
    {programs?.length === 0 && <Status>{en ? "No currently verified programs in this area."
      : "No hay programas verificados actualmente en esta zona."}</Status>}
    {programs?.map((program) => <View key={program.id} style={styles.field}>
      <Heading>{program.name}</Heading>
      <Body>{program.organization} · {label(language, program.access_type)}</Body>
      <Body>{program.details.products.map((item) => label(language, item)).join(", ")}</Body>
      <Body>{program.details.eligibility}</Body>
      <Body>{program.details.method}</Body>
      {program.details.schedule && <Body>{program.details.schedule}</Body>}
      <Body muted>{en ? "Checked" : "Verificado"} · {dateLabel(program.verified_at, language, "")}</Body>
      <View style={styles.row}>
        <Button secondary onPress={() => void Linking.openURL(program.source_url)}>{en ? "Program source" : "Fuente del programa"}</Button>
        {program.contact_url && <Button secondary onPress={() => void Linking.openURL(program.contact_url!)}>
          {en ? "Contact organization" : "Contactar a la organización"}
        </Button>}
      </View>
    </View>)}
    {programs && <Button secondary onPress={() => void Linking.openURL(siteLink(language) + "partners/")}>
      {en ? "Report a program update" : "Informar de un cambio en un programa"}
    </Button>}
    {retailers && <>
      <Body muted>{en ? "Google Maps. Ask the store about product availability." : "Google Maps. Consulta la disponibilidad con el comercio."}</Body>
      {!retailers.length && <Status>{en ? "No store suggestions for this search." : "No hay sugerencias de comercios."}</Status>}
      {retailers.map((store) => <Button key={store.id} secondary onPress={() => void Linking.openURL(store.directions_url)}>
        {store.name}
      </Button>)}
    </>}
  </Card>;
}
