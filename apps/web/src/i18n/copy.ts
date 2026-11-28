import type { Language } from "@ciclolocal/api-client";

export const siteCopy = {
  title: "CicloLocal · Acceso menstrual",
  description: "Demostración de acceso menstrual y abastecimiento circular con datos ficticios.",
  skip: "Ir al contenido",
  navigation: "Principal",
  heroTitle: "Acceso menstrual,",
  heroEmphasis: "desde lo local.",
  intro: "CicloLocal explora cómo mejorar el acceso a productos menstruales y orientar el abastecimiento con datos agregados.",
  demoContext: "Contexto de la demostración",
  demoHeading: "Una búsqueda.",
  demoEmphasis: "Dos perspectivas.",
  people: "Personas",
  businesses: "Negocios",
  pilot: "Contexto propuesto",
  sample: "Demostración con datos ficticios",
  how: "Cómo funciona",
  education: "Fuentes y límites",
  dashboard: "Panel de negocios",
  open: "Abrir la app",
  consumer: "Encuentra opciones para ti",
  business: "Explora oportunidades de suministro",
  steps: [
    ["Busca por localidad y presupuesto", "Consulta opciones desechables y reutilizables, con precios de muestra, disponibilidad y fechas."],
    ["Guarda un plan de acceso", "Vuelve a consultar tus opciones con el ID y la clave del plan. Compartir una solicitud de muestra es opcional."],
    ["Compara materiales documentados", "El panel muestra solicitudes agrupadas y lotes de muestra con precios, costos pendientes y estado de revisión."],
  ],
  evidence: "El ODS 12, meta 12.5, promueve la prevención, reducción, el reciclaje y la reutilización de residuos.",
  hypothesis: "Guanacaste es el contexto propuesto. El piloto, el acceso local y los beneficios ambientales siguen por validar.",
  limits: "Los precios, las solicitudes, el inventario y los proveedores son ficticios. La demo sirve para evaluar el flujo de trabajo. No realiza pedidos ni certifica materiales.",
  educationLink: "Productos de higiene menstrual · UNICEF",
  goalLink: "Meta 12.5 · Naciones Unidas",
  footer: "Demostración · ODS 12, meta 12.5",
};

const englishSiteCopy: typeof siteCopy = {
  title: "CicloLocal · Menstrual product access",
  description: "A demo of menstrual product access and circular sourcing with fictional data.",
  skip: "Skip to content",
  navigation: "Main navigation",
  heroTitle: "Menstrual product access,",
  heroEmphasis: "close to home.",
  intro: "CicloLocal explores how to improve access to menstrual products and use grouped requests to guide supply.",
  demoContext: "About the demo",
  demoHeading: "One search.",
  demoEmphasis: "Two perspectives.",
  people: "Individuals",
  businesses: "Businesses",
  pilot: "Proposed pilot area",
  sample: "Demo with fictional data",
  how: "How it works",
  education: "Sources and limitations",
  dashboard: "Business dashboard",
  open: "Open the app",
  consumer: "Find options that fit your needs",
  business: "Explore sourcing opportunities",
  steps: [
    ["Search by location and budget", "Browse disposable and reusable options with sample prices, availability, and dates."],
    ["Save an access plan", "Reopen your options with a plan ID and access key. Sharing a sample request is optional."],
    ["Compare documented materials", "The dashboard shows grouped requests and sample material lots with prices, missing costs, and review status."],
  ],
  evidence: "SDG 12, Target 12.5 promotes waste prevention, reduction, recycling, and reuse.",
  hypothesis: "Guanacaste is the proposed pilot area. The pilot approach, local access needs, and environmental benefits still need to be verified.",
  limits: "Prices, requests, stock, and suppliers are fictional. The demo illustrates how the service works. It places no orders and certifies no materials.",
  educationLink: "Menstrual hygiene products · UNICEF",
  goalLink: "Target 12.5 · United Nations",
  footer: "Demo · SDG 12, Target 12.5",
};

export const siteCopyFor = (language: Language) => language === "en" ? englishSiteCopy : siteCopy;
export const homePath = (language: Language) => language === "en" ? "/en/" : "/";
export const dashboardPath = (language: Language) => language === "en" ? "/en/business/" : "/negocios/";

const spanishDashboard = {
  title: "Demanda y abastecimiento",
  description: "Explora solicitudes de muestra, compara lotes documentados y guarda un plan de abastecimiento.",
  unknown: "Por confirmar", generic: "No se pudo completar la acción. Intenta de nuevo.",
  loading: "Cargando datos de muestra…", retry: "Intentar de nuevo",
  demand: "Solicitudes agrupadas", region: "Localidad", period: "Mes del informe",
  category: "Categoría", all: "Todas", allRegions: "Todas las localidades", count: "Solicitudes",
  matched: "Con opción", unmatched: "Sin opción", known: "Resultado conocido", action: "Acción",
  suppressed: "Grupo reservado", empty: "No hay grupos con estos filtros.",
  coverage: "Cobertura", synthetic_baseline: "Base ficticia sembrada", published_sample: "Informe de muestra publicado",
  none: "Sin agregado publicado", counts: "Son solicitudes de muestra, no ventas ni estimaciones de la población.",
  details: "Lotes de muestra", lot: "Lote", supplier: "Proveedor", quantity: "Cantidad disponible",
  role: "Función del material", reviewed: "Revisión de muestra", verified: "Verificación de muestra",
  opportunity: "Comparar lotes", noOpportunity: "Elige una oportunidad visible en la tabla de solicitudes.",
  opportunityAction: "Explorar lotes", sourcing: "Plan de abastecimiento", compare: "Comparar materiales",
  comparePending: "Comparando materiales…", production: "Unidades a producir", required: "Cantidad de material",
  unit: "Unidad", budget: "Presupuesto en CRC (opcional)", comparable: "Cumplen los requisitos de muestra",
  verifyFirst: "Pendientes de verificar", excluded: "Excluidos", noneEligible: "No hay lotes elegibles para estos requisitos.",
  unitCost: "Precio por unidad", materialCost: "Costo de material", landed: "Costo total estimado", outcome: "Evaluación",
  transport: "Transporte", handling: "Manipulación", screening: "Revisión", origin: "Origen", composition: "Composición",
  choose: "Seleccionar", save: "Guardar propuesta", saving: "Guardando propuesta…",
  saved: "Propuesta guardada", savedHelp: "Guarda el ID y la clave para abrir la propuesta en otro dispositivo.",
  id: "ID de propuesta", key: "Clave de acceso", reopen: "Abrir una propuesta", open: "Abrir propuesta",
  opening: "Abriendo propuesta…", noOrder: "Propuesta de muestra. No realiza ningún pedido ni aprueba la producción.",
  selectHelp: "Al seleccionar varios lotes, la cantidad se reparte entre ellos y cada lote conserva sus cargos fijos.",
  needKey: "Ingresa el ID y la clave.", invalid: "Revisa la cantidad y el presupuesto ingresados.",
  reset: "Reiniciar la demo en este dispositivo", resetHelp: "Elimina la sesión y la clave guardada en este navegador.",
  resetConfirm: "Reiniciar demo", cancel: "Cancelar", storageWarning: "La propuesta se guardó. Copia su ID y clave para volver a abrirla.",
  supplierList: "Proveedores de muestra", displayRange: "Período",
  cohortMinimum: (minimum: number) => `Se muestran cifras de grupos con al menos ${minimum} solicitudes.`,
  catalogueCoverage: (listings: number, priced: number, current: number) =>
    `Cobertura del catálogo de muestra · ${listings} listados, ${priced} con precio y ${current} con precio vigente.`,
};

const englishDashboard: typeof spanishDashboard = {
  title: "Demand and sourcing",
  description: "Explore sample requests, compare documented lots, and save a sourcing proposal.",
  unknown: "To confirm", generic: "The action could not be completed. Try again.",
  loading: "Loading sample data…", retry: "Try again",
  demand: "Grouped requests", region: "Locality", period: "Report month",
  category: "Category", all: "All categories", allRegions: "All localities", count: "Requests",
  matched: "With an option", unmatched: "Without an option", known: "Known outcomes", action: "Action",
  suppressed: "Group withheld", empty: "No groups match these filters.",
  coverage: "Coverage", synthetic_baseline: "Fictional baseline", published_sample: "Published sample report",
  none: "No published aggregate", counts: "Sample requests illustrate demand. Sales and population estimates are outside this report.",
  details: "Sample lots", lot: "Lot", supplier: "Supplier", quantity: "Available quantity",
  role: "Material role", reviewed: "Sample review", verified: "Sample verification",
  opportunity: "Compare lots", noOpportunity: "Choose an available opportunity from the requests table.",
  opportunityAction: "Explore lots", sourcing: "Sourcing proposal", compare: "Compare materials",
  comparePending: "Comparing materials…", production: "Units to produce", required: "Material quantity",
  unit: "Unit", budget: "Budget in CRC (optional)", comparable: "Meets sample requirements",
  verifyFirst: "Needs verification", excluded: "Excluded", noneEligible: "No lots meet these requirements.",
  unitCost: "Unit price", materialCost: "Material cost", landed: "Estimated total cost", outcome: "Assessment",
  transport: "Transport", handling: "Handling", screening: "Screening", origin: "Origin", composition: "Composition",
  choose: "Select", save: "Save proposal", saving: "Saving proposal…",
  saved: "Proposal saved", savedHelp: "Keep the ID and access key to reopen the proposal on another device.",
  id: "Proposal ID", key: "Access key", reopen: "Reopen a proposal", open: "Reopen proposal",
  opening: "Opening proposal…", noOrder: "Sample proposal only. Orders and production approval are outside this demo.",
  selectHelp: "If you select several lots, the quantity is split among them. Each lot keeps its fixed charges.",
  needKey: "Enter the proposal ID and access key.", invalid: "Check the quantity and budget you entered.",
  reset: "Reset the demo on this device", resetHelp: "Clears the session and saved access key from this browser.",
  resetConfirm: "Reset demo", cancel: "Cancel", storageWarning: "The proposal was saved. Copy its ID and access key to reopen it.",
  supplierList: "Sample suppliers", displayRange: "Period",
  cohortMinimum: (minimum) => `Counts appear for groups with at least ${minimum} requests.`,
  catalogueCoverage: (listings, priced, current) =>
    `Sample catalogue coverage · ${listings} listings, ${priced} with prices, and ${current} with current prices.`,
};

export const dashboardCopyFor = (language: Language) => language === "en" ? englishDashboard : spanishDashboard;

export const regions: Record<string, string> = {
  "sample-santa-cruz": "Santa Cruz", "sample-nicoya": "Nicoya", "sample-liberia": "Liberia", "sample-tamarindo": "Tamarindo",
};

const spanishTerms = {
  disposable_pad: "Toallas desechables", reusable_pad: "Toallas reutilizables", other: "Otros productos",
  tampon: "Tampones", menstrual_cup: "Copas menstruales", menstrual_disc: "Discos menstruales",
  period_underwear: "Ropa interior menstrual", pantyliner: "Protectores diarios",
  either: "Cualquier tipo", unsure: "Sin preferencia definida",
  absorbent_core: "Núcleo absorbente", skin_contact: "Capa de contacto", barrier: "Barrera",
  pre_consumer_surplus: "Excedente preconsumo", new: "Nuevo", recycled: "Reciclado", unknown: "Por confirmar",
  eligible: "Elegible de muestra", pending: "Pendiente", rejected: "Rechazado",
  within: "Dentro del presupuesto", over: "Sobre el presupuesto",
  documentation_missing: "Documentación incompleta", review_pending: "Revisión pendiente",
  review_rejected: "Revisión rechazada", origin_unknown: "Origen sin confirmar",
  verification_unknown: "Sin fecha de verificación", outdated: "Verificación vencida",
  quantity_unknown: "Cantidad o unidad por confirmar", quantity_insufficient: "Cantidad insuficiente",
  incompatible_unit: "Unidad incompatible", role_mismatch: "Función del material incompatible",
  landed_cost_unknown: "Costo total incompleto", g: "g", kg: "kg", m2: "m²", cm2: "cm²",
};

const englishTerms: typeof spanishTerms = {
  disposable_pad: "Disposable pads", reusable_pad: "Reusable pads", other: "Other products",
  tampon: "Tampons", menstrual_cup: "Menstrual cups", menstrual_disc: "Menstrual discs",
  period_underwear: "Period underwear", pantyliner: "Pantyliners",
  either: "Any product type", unsure: "No preference selected",
  absorbent_core: "Absorbent core", skin_contact: "Skin-contact layer", barrier: "Barrier",
  pre_consumer_surplus: "Pre-consumer surplus", new: "New", recycled: "Recycled", unknown: "To confirm",
  eligible: "Sample eligible", pending: "Pending", rejected: "Rejected",
  within: "Within budget", over: "Over budget",
  documentation_missing: "Incomplete documentation", review_pending: "Review pending",
  review_rejected: "Review rejected", origin_unknown: "Origin unconfirmed",
  verification_unknown: "Verification date unknown", outdated: "Verification outdated",
  quantity_unknown: "Quantity or unit unconfirmed", quantity_insufficient: "Insufficient quantity",
  incompatible_unit: "Incompatible unit", role_mismatch: "Incompatible material role",
  landed_cost_unknown: "Incomplete total cost", g: "g", kg: "kg", m2: "m²", cm2: "cm²",
};

export function dashboardTerm(language: Language, value: string | null | undefined) {
  if (!value) return dashboardCopyFor(language).unknown;
  const terms: Record<string, string> = language === "en" ? englishTerms : spanishTerms;
  return Object.hasOwn(terms, value) ? terms[value] : value;
}
