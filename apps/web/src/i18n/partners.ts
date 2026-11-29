import type { Language } from "@ciclolocal/api-client";
import { sitePath } from "./copy";

const en = {
  nav: "Partnerships", title: "Improve access with us",
  intro: "Help more people find affordable menstrual products and verified places to get them.",
  opportunities: [
    ["Fund access", "Support distribution with local organizations and help lower the cost of menstrual products."],
    ["Share verified programs", "Tell us about an active free or subsidized product program and how people can access it."],
    ["Contribute product data", "Offer a permissioned catalogue or confirm pack prices, locations and pickup details."],
    ["Support supply and distribution", "Explore documented sourcing and help products reach communities."],
    ["Document material lots", "Share details about supplier lots and surplus materials, including available specifications and traceability."],
  ],
  form: "Send an inquiry", name: "Your name", organization: "Organization", email: "Work email", country: "Country",
  demoForm: "This fictional demo shows the inquiry form. Submission is available in the live workspace.",
  type: "Partner type", select: "Select an option", message: "How would you like to help?",
  messageHint: "Describe your proposal without sharing health or personal information about other people.",
  consent: "I agree that CicloLocal can use this information to review my inquiry and contact me about it.",
  send: "Send inquiry", sending: "Sending…", received: "Inquiry received. Thank you for getting in touch.",
  retry: "We couldn’t send your inquiry. Please try again.",
  types: { sponsor: "Sponsor", ngo: "NGO or charity", retailer: "Retailer", manufacturer: "Manufacturer",
    distributor: "Distribution partner", other: "Other" },
};

const es: typeof en = {
  nav: "Alianzas", title: "Mejoremos el acceso menstrual",
  intro: "Ayúdanos a que más personas encuentren productos menstruales asequibles y lugares verificados para conseguirlos.",
  opportunities: [
    ["Financia el acceso", "Apoya la distribución con organizaciones locales y ayuda a reducir el costo de los productos menstruales."],
    ["Comparte programas verificados", "Cuéntanos sobre un programa activo de productos gratuitos o subsidiados y cómo participar."],
    ["Aporta datos de productos", "Ofrece un catálogo autorizado o confirma precios por paquete, ubicaciones y opciones de retiro."],
    ["Apoya el suministro y la distribución", "Explora el abastecimiento documentado y ayuda a que los productos lleguen a las comunidades."],
    ["Documenta lotes de materiales", "Comparte detalles sobre lotes y excedentes de materiales, con sus especificaciones y trazabilidad cuando estén disponibles."],
  ],
  form: "Envía una consulta", name: "Tu nombre", organization: "Organización", email: "Correo de trabajo", country: "País",
  demoForm: "Esta demo ficticia muestra el formulario. Puedes enviar consultas en la versión en vivo.",
  type: "Tipo de organización", select: "Selecciona una opción", message: "¿Cómo te gustaría colaborar?",
  messageHint: "Describe tu propuesta sin compartir información de salud ni datos personales de otras personas.",
  consent: "Acepto que CicloLocal use estos datos para revisar mi consulta y contactarme al respecto.",
  send: "Enviar consulta", sending: "Enviando…", received: "Recibimos tu consulta. Gracias por escribirnos.",
  retry: "No pudimos enviar la consulta. Inténtalo de nuevo.",
  types: { sponsor: "Patrocinador", ngo: "ONG u organización benéfica", retailer: "Comercio",
    manufacturer: "Fabricante", distributor: "Distribuidor", other: "Otro" },
};

export const partnerCopy = (language: Language) => language === "en" ? en : es;
export const partnerPath = (language: Language) => sitePath(language === "en" ? "/en/partners/" : "/partners/");
