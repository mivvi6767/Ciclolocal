import type { Language } from "@ciclolocal/api-client";

const en = {
  title: "Try the CicloLocal app",
  intro: "Find menstrual products, ask the product guide, and save an access plan in this interactive preview.",
  frameTitle: "Interactive CicloLocal consumer app",
  fullScreen: "Open the app in a new tab",
  walkthrough: "A quick walkthrough",
  steps: ["Enter Santa Cruz, Guanacaste.", "Choose Disposable pads and set a maximum of CRC 5,000.",
    "Explore your options and save a plan."],
  liveSteps: ["Enter a town you can reach.", "Choose a product type and set your budget.",
    "Explore your options and save a plan."],
  downloads: "App downloads",
  storeNote: "Store links are placeholders for this presentation.",
};

const es: typeof en = {
  title: "Prueba la app de CicloLocal",
  intro: "Encuentra productos menstruales, consulta la guía y guarda un plan de acceso en esta demostración interactiva.",
  frameTitle: "App interactiva de CicloLocal",
  fullScreen: "Abrir la app en otra pestaña",
  walkthrough: "Un recorrido rápido",
  steps: ["Escribe Santa Cruz, Guanacaste.", "Elige Toallas desechables y pon un máximo de CRC 5.000.",
    "Explora tus opciones y guarda un plan."],
  liveSteps: ["Escribe una localidad a la que puedas acceder.", "Elige un tipo de producto y pon tu presupuesto.",
    "Explora tus opciones y guarda un plan."],
  downloads: "Descargas de la app",
  storeNote: "Los enlaces a las tiendas son de muestra para esta presentación.",
};

export const appPreviewCopy = (language: Language) => language === "en" ? en : es;
