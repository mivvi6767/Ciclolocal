import type { Language } from "@ciclolocal/api-client";

const es = {
  country: "País", locality: "Ciudad o localidad", lookup: "Buscar localidad", searching: "Buscando localidades…",
  noPlaces: "No encontramos coincidencias. Prueba con otro nombre o agrega la provincia o departamento.",
  pickPlace: "Elige la localidad que puedes visitar.", radiusLabel: "Radio en kilómetros (opcional)",
  radiusHint: "Distancia en línea recta desde el centro de la localidad.", radius: "Ingresa un radio entero entre 1 y 500 km.",
  radiusTown: "Ingresa una localidad para buscar por radio.", localityRequired: "Busca y selecciona una localidad para filtrar el catálogo.",
  budget: "Presupuesto (opcional)", currency: "Moneda", budgetError: "Ingresa un presupuesto válido con hasta dos decimales.",
  countryWide: "Búsqueda por país", outside: "No hay ofertas de demostración en esta zona. Las ofertas ficticias cubren partes de Guanacaste, Costa Rica.",
  ambiguous: "Encontramos varias localidades con ese nombre. Usa Buscar localidad para elegir una.",
  unverified: "No pudimos ubicar esa localidad. Revisa el nombre o elige una sugerencia.",
  range: "Radio en línea recta", equivalent: "Presupuesto de referencia", rateDate: "Tipo de cambio de referencia",
  packBasis: "Costos para un paquete o unidad de venta, según la presentación.",
  packTotal: "Total de un paquete con cargos",
  guide: "Guía de productos", guideIntro: "Pregunta sobre opciones menstruales, cómo usarlas y cómo cuidarlas.",
  privacy: "Evita incluir nombres, direcciones o información médica personal.",
  starters: ["¿Qué productos menstruales puedo considerar?", "¿Cómo limpio una copa menstrual?", "¿Cómo uso un tampón?"],
  ask: "Tu pregunta", send: "Enviar pregunta", thinking: "Buscando una respuesta…", retry: "Reintentar pregunta",
  reviewed: "Guía revisada", ai: "Selección con IA", you: "Tú", clear: "Borrar conversación", source: "Fuente",
};
const en: typeof es = {
  country: "Country", locality: "City or town", lookup: "Find locality", searching: "Finding localities…",
  noPlaces: "No matches found. Try another spelling or add the province or department.",
  pickPlace: "Choose the locality you can visit.", radiusLabel: "Radius in kilometres (optional)",
  radiusHint: "Straight-line distance from the centre of the locality.", radius: "Enter a whole-number radius from 1 to 500 km.",
  radiusTown: "Enter a locality to search by radius.", localityRequired: "Find and select a locality to filter the catalogue.",
  budget: "Budget (optional)", currency: "Currency", budgetError: "Enter a valid budget with up to two decimal places.",
  countryWide: "Country-wide search", outside: "There are no demo offers in this area. Fictional offers cover parts of Guanacaste, Costa Rica.",
  ambiguous: "Several localities have that name. Use Find locality to choose one.",
  unverified: "We couldn’t locate that place. Check the spelling or choose a suggestion.",
  range: "Straight-line radius", equivalent: "Reference budget", rateDate: "Reference exchange rate",
  packBasis: "Costs are for one pack or retail unit, depending on how it’s sold.",
  packTotal: "Total for one pack including fees",
  guide: "Product guide", guideIntro: "Ask about menstrual product options, how to use them and how to take care of them.",
  privacy: "Avoid including names, addresses or personal medical information.",
  starters: ["What menstrual products could I consider?", "How do I clean a menstrual cup?", "How do I use a tampon?"],
  ask: "Your question", send: "Send question", thinking: "Looking up an answer…", retry: "Retry question",
  reviewed: "Reviewed guidance", ai: "AI-assisted selection", you: "You", clear: "Clear conversation", source: "Source",
};

export const discoveryCopy = (language: Language) => language === "es" ? es : en;
export function inputError(language: Language, error: unknown, fallback: string) {
  const text = discoveryCopy(language);
  switch (error instanceof Error ? error.message : "") {
    case "radius": return text.radius;
    case "radiusTown": return text.radiusTown;
    case "budgetError": return text.budgetError;
    case "localityRequired": return text.localityRequired;
    default: return error instanceof Error ? error.message : fallback;
  }
}
