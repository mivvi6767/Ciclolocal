import type { Language } from "@ciclolocal/api-client";

const en = {
  app: "Explore the consumer app",
  market: "Explore market intelligence",
  barrier: "Finding the right product can take too many steps.",
  barrierText: "A product has to fit your budget, be within reach, and work for you. Prices, pack sizes, and pickup options are often scattered across different sources.",
  consumer: "Find care that fits your life",
  consumerText: "Search by location, budget and product type. Compare options and keep a private access plan.",
  business: "Understand where access falls short",
  businessText: "Compare observed supply, affordability and released demand to guide what you investigate next.",
  guide: "Ask the product guide",
  guideText: "Ask about product choices, how to use and care for them, or where to look for affordable options. Reviewed guidance remains available when AI is offline.",
  marketEvidence: "See the evidence behind each market",
  marketEvidenceText: "Explore observed prices, retailer coverage, public indicators and procurement evidence. The market analyst draws on the evidence available for your selection.",
  connection: "How the two platforms connect",
  connectionText: "The app compares documented offers. People can choose to share an anonymous request. The dashboard uses eligible groups of consenting requests and dated supply evidence to help organizations investigate gaps.",
  partners: "Help more people access menstrual care",
  partnersText: "Work with CicloLocal on product data, distribution, material sourcing or funding.",
  partnerAction: "Explore partnerships",
};

const es: typeof en = {
  app: "Explorar la app",
  market: "Explorar el panel de negocios",
  barrier: "Encontrar el producto adecuado puede tomar demasiados pasos.",
  barrierText: "Un producto debe ajustarse a tu presupuesto, estar a tu alcance y servirte. Los precios, tamaños de paquete y opciones de retiro suelen estar dispersos.",
  consumer: "Encuentra opciones que se adapten a ti",
  consumerText: "Busca por ubicación, presupuesto y tipo de producto. Compara opciones y guarda un plan privado.",
  business: "Entiende dónde hay barreras de acceso",
  businessText: "Compara la oferta observada, la asequibilidad y las solicitudes publicadas para orientar tus investigaciones.",
  guide: "Consulta la guía de productos",
  guideText: "Pregunta por tipos de productos, cómo usarlos y cuidarlos, o dónde buscar opciones asequibles. La orientación revisada está disponible cuando falla la IA.",
  marketEvidence: "Consulta la evidencia de cada mercado",
  marketEvidenceText: "Explora precios observados, cobertura comercial, indicadores públicos y datos de compras. El analista usa la evidencia disponible para tu selección.",
  connection: "Cómo se conectan las dos plataformas",
  connectionText: "La app compara ofertas documentadas. Las personas pueden compartir una solicitud anónima si lo desean. El panel usa grupos elegibles de solicitudes consentidas y observaciones de oferta fechadas para investigar barreras.",
  partners: "Ayuda a ampliar el acceso al cuidado menstrual",
  partnersText: "Colabora con CicloLocal en datos de productos, distribución, abastecimiento o financiamiento.",
  partnerAction: "Explorar alianzas",
};

export const landingCopy = (language: Language) => language === "en" ? en : es;
