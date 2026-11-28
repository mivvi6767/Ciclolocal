import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SiteHeader } from "../src/ui/SiteHeader";
import "../src/theme/globals.css";

export const metadata: Metadata = {
  title: { default: "CicloLocal · Acceso menstrual", template: "%s · CicloLocal" },
  description: "Demostración de acceso menstrual y abastecimiento circular con datos ficticios.",
};

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="es"><body>
    <SiteHeader />
    {children}
    <footer className="site-footer"><div className="shell footer-inner">
      <a className="wordmark" href="/">CicloLocal<span aria-hidden="true">.</span></a>
      <span>Demostración · ODS 12, meta 12.5</span>
      <a href="/#fuentes">Fuentes y límites</a>
    </div></footer>
  </body></html>;
}
