import type { ReactNode } from "react";
import type { Language } from "@ciclolocal/api-client";
import { homePath, siteCopyFor } from "../i18n/copy";
import { SiteHeader } from "./SiteHeader";

export function SiteFrame({ children, language, showLanguageSwitch = false }: {
  children: ReactNode; language: Language; showLanguageSwitch?: boolean;
}) {
  const text = siteCopyFor(language);
  const home = homePath(language);
  return <>
    <SiteHeader language={language} showLanguageSwitch={showLanguageSwitch} />
    {children}
    <footer className="site-footer"><div className="shell footer-inner">
      <a className="wordmark" href={home}>CicloLocal<span aria-hidden="true">.</span></a>
      <span>{text.footer}</span>
      <a href={home + "#fuentes"}>{text.education}</a>
    </div></footer>
  </>;
}
