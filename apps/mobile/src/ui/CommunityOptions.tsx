import { Linking, View } from "react-native";
import { dateLabel, type API, type Language } from "@ciclolocal/api-client";
import { siteLink } from "../api/demo";
import { useCommunityLookup } from "../features/useCommunityLookup";
import { formatDistance } from "../domain/discovery";
import { label } from "../i18n/copy";
import { Body, Button, Card, Heading, Status, styles } from "./primitives";

const mapKind = {
  pharmacy: { en: "Pharmacy", es: "Farmacia" },
  supermarket: { en: "Supermarket", es: "Supermercado" },
  convenience: { en: "Convenience store", es: "Tienda de conveniencia" },
  community: { en: "Community organization", es: "Organización comunitaria" },
};

export function CommunityOptions({ coverage, language }: {
  coverage?: API["SearchCoverage"] | null; language: Language;
}) {
  const { country, programs, suggestions, branches, mapped, retailers, pending, error, lookupNearby, load } = useCommunityLookup(coverage, language);
  const en = language === "en";

  if (!country) return null;
  return <Card blush>
    <Heading>{en ? "Free and subsidized products" : "Productos gratuitos y subsidiados"}</Heading>
    <Body>{en ? "Check community programmes and their pickup or eligibility details for this area."
      : "Consulta los programas comunitarios, dónde recoger productos y los requisitos de esta zona."}</Body>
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
      {program.distribution_sites?.map((site) => <View key={site.id} style={styles.field}>
        <Body>{site.site_name ?? site.locality ?? (en ? "Distribution site" : "Punto de distribución")}</Body>
        {(site.formatted_address ?? site.street_address) && <Body muted>{site.formatted_address ?? site.street_address}</Body>}
        {site.distance_km != null && <Body muted>{formatDistance(site.distance_km, language)}</Body>}
        {site.location_source_url && <Button secondary onPress={() => void Linking.openURL(site.location_source_url!)}>
          {en ? "Distribution site source" : "Fuente del punto de distribución"}
        </Button>}
      </View>)}
      {program.details.schedule && <Body>{program.details.schedule}</Body>}
      <Body muted>{en ? "Checked" : "Verificado"} · {dateLabel(program.verified_at, language, "")}</Body>
      <View style={styles.row}>
        <Button secondary onPress={() => void Linking.openURL(program.source_url)}>{en ? "Program source" : "Fuente del programa"}</Button>
        {program.contact_url && <Button secondary onPress={() => void Linking.openURL(program.contact_url!)}>
          {en ? "Contact organization" : "Contactar a la organización"}
        </Button>}
      </View>
    </View>)}
    {!!suggestions.length && <View style={styles.field}>
      <Heading>{en ? "Community leads to check" : "Programas comunitarios por confirmar"}</Heading>
      {suggestions.map((program) => <View key={program.id} style={styles.field}>
        <Body>{program.name}</Body>
        <Body muted>{[program.organization, program.published_locality,
          program.historical ? (en ? "Past programme" : "Programa anterior")
            : (en ? "Availability unconfirmed" : "Disponibilidad sin confirmar")].filter(Boolean).join(" · ")}</Body>
        <Button secondary onPress={() => void Linking.openURL(program.source_url)}>
          {en ? "Check programme source" : "Consultar la fuente del programa"}
        </Button>
      </View>)}
    </View>}
    {programs && <Button secondary onPress={() => void Linking.openURL(siteLink(language) + "partners/")}>
      {en ? "Report a program update" : "Informar de un cambio en un programa"}
    </Button>}
    {branches && (branches.length > 0 || !mapped?.mapped_places?.length) && <>
      <Heading>{en ? "Documented stores" : "Comercios documentados"}</Heading>
      <Body muted>{en ? "Contact a store to check product availability." : "Consulta la disponibilidad con el comercio."}</Body>
      {!branches.length && <Status>{en ? "No documented stores were found within this distance."
        : "No se encontraron comercios documentados dentro de esta distancia."}</Status>}
      {branches.map((branch) => <View key={branch.id} style={styles.field}>
        <Body>{branch.branch_name ?? branch.retailer_name}</Body>
        {(branch.formatted_address ?? branch.street_address ?? branch.locality) &&
          <Body muted>{branch.formatted_address ?? branch.street_address ?? branch.locality}</Body>}
        {branch.distance_km != null && <Body muted>{formatDistance(branch.distance_km, language)}</Body>}
        {branch.location_source_url && <Button secondary onPress={() => void Linking.openURL(branch.location_source_url!)}>
          {en ? "Store source" : "Fuente del comercio"}
        </Button>}
      </View>)}
    </>}
    {!!mapped?.mapped_places?.length && <View style={styles.field}>
      <Heading>{en ? "Places on the map" : "Lugares en el mapa"}</Heading>
      <Body muted>{en ? "Product stock and services are unconfirmed. Contact the location before visiting."
        : "La disponibilidad de productos y servicios está sin confirmar. Consulta al establecimiento antes de ir."}</Body>
      {mapped.osm_attribution && <Button secondary onPress={() => void Linking.openURL(mapped.osm_attribution!.url)}>
        {mapped.osm_attribution.text}
      </Button>}
      {mapped.mapped_places.map((place) => <View key={place.id} style={styles.field}>
        <Body>{place.name ?? mapKind[place.kind][language]}</Body>
        <Body muted>{[
          place.name && mapKind[place.kind][language],
          place.distance_km != null && formatDistance(place.distance_km, language),
          place.address ?? place.locality,
        ].filter(Boolean).join(" · ")}</Body>
        <Body muted>{en ? "Map data" : "Datos del mapa"} · {dateLabel(place.snapshot_at, language, "")}</Body>
        <Button secondary onPress={() => void Linking.openURL(place.source_url)}>
          {en ? "View on OpenStreetMap" : "Ver en OpenStreetMap"}
        </Button>
      </View>)}
    </View>}
    {retailers && <>
      <Body muted>{en ? "Google Maps. Ask the store about product availability." : "Google Maps. Consulta la disponibilidad con el comercio."}</Body>
      {!retailers.length && <Status>{en ? "No store suggestions for this search." : "No hay sugerencias de comercios."}</Status>}
      {retailers.map((store) => <Button key={store.id} secondary onPress={() => void Linking.openURL(store.directions_url)}>
        {store.name}
      </Button>)}
    </>}
  </Card>;
}
