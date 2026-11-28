import type { Language } from "@ciclolocal/api-client";

const es = {
  where: "¿Dónde estás?", country: "País", locality: "Ciudad o localidad", townHint: "Escribe el nombre de tu localidad",
  searching: "Buscando localidades…", noPlaces: "No encontramos una sugerencia. Puedes usar el nombre que escribiste.",
  pickPlace: "Localidades sugeridas", lookupError: "No se pudieron cargar las sugerencias. Puedes seguir escribiendo tu localidad.",
  useLocation: "Usar mi ubicación", locating: "Buscando una localidad cercana…",
  locationFallback: "No pudimos usar tu ubicación. Puedes escribir tu localidad.",
  nearbyPlace: "Localidad aproximada. Confírmala si te sirve.",
  radiusLabel: "Distancia de búsqueda", radiusHint: "Distancia en línea recta desde la localidad.",
  noDistance: "Sin preferencia", noCoordinates: "Sin coordenadas para esta localidad, no podemos calcular la distancia.",
  countryCatalogue: "Se muestran ofertas del país. Elige una sugerencia para filtrar por localidad.",
  budgetQuestion: "¿Cuál es tu presupuesto?", budget: "Máximo (opcional)", currency: "Moneda del presupuesto",
  priceCurrency: "Moneda para ver precios", budgetError: "Ingresa un presupuesto válido con hasta dos decimales.",
  noBudget: "Sin presupuesto definido", free: "Mostrar opciones gratuitas",
  chooseProducts: "¿Qué productos te interesan?", allProducts: "Quiero ver todas las opciones",
  askGuide: "¿Tienes dudas? Pregunta a la guía",
  personalize: "Personalizar mis recomendaciones", preference: "Desechable o reutilizable",
  freeEmpty: "No encontramos opciones con costo total de cero. Puedes explorar con otro presupuesto.",
  tryWider: "Prueba otra localidad, una distancia mayor o más tipos de productos.",
  noBudgetRate: "No hay un tipo de cambio para tu presupuesto. Los precios siguen visibles en su moneda original.",
  noDisplayRate: "La conversión no está disponible. Se muestran los precios originales.",
  original: "Original",
  countryWide: "Búsqueda por país", outside: "No hay ofertas de demostración en esta zona. Las ofertas ficticias cubren partes de Guanacaste, Costa Rica.",
  ambiguous: "Encontramos varias localidades con ese nombre. Usa Buscar localidad para elegir una.",
  unverified: "No pudimos ubicar esa localidad. Prueba otro nombre o borra la localidad para buscar por país.",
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
  where: "Where are you located?", country: "Country", locality: "City or town", townHint: "Start typing your city or town",
  searching: "Finding localities…", noPlaces: "No suggestions found. You can use the name you typed.",
  pickPlace: "Suggested localities", lookupError: "Couldn’t load suggestions. You can still enter your locality.",
  useLocation: "Use my location", locating: "Looking for a nearby locality…",
  locationFallback: "We couldn’t use your location. You can type your city or town.",
  nearbyPlace: "Approximate match. Choose it if it works for you.",
  radiusLabel: "Search distance", radiusHint: "Straight-line distance from the locality.",
  noDistance: "No preference", noCoordinates: "Distance is unavailable for this locality without coordinates.",
  countryCatalogue: "Showing offers for the country. Choose a suggestion to filter by locality.",
  budgetQuestion: "What’s your budget?", budget: "Maximum (optional)", currency: "Budget currency",
  priceCurrency: "Price display currency", budgetError: "Enter a valid budget with up to two decimal places.",
  noBudget: "I don’t have a budget in mind", free: "Show me free options",
  chooseProducts: "What products interest you?", allProducts: "I’m open to all options",
  askGuide: "Not sure? Ask the product guide",
  personalize: "Personalize my recommendations", preference: "Disposable or reusable",
  freeEmpty: "We couldn’t find options with a known total of zero. Try another budget.",
  tryWider: "Try another locality, a wider search distance or more product types.",
  noBudgetRate: "There’s no exchange rate for your budget. You can still see prices in their original currency.",
  noDisplayRate: "Conversion is unavailable. Prices are shown in their original currency.",
  original: "Original",
  countryWide: "Country-wide search", outside: "There are no demo offers in this area. Fictional offers cover parts of Guanacaste, Costa Rica.",
  ambiguous: "Several localities have that name. Use Find locality to choose one.",
  unverified: "We couldn’t locate that place. Try another spelling or clear the town to browse by country.",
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
    case "budgetError": return text.budgetError;
    default: return error instanceof Error ? error.message : fallback;
  }
}
