import type { Language } from "@ciclolocal/api-client";
import { mobileLink } from "../api/demo";
import { homePath, siteCopyFor } from "../i18n/copy";

export function SiteHeader({ language, showLanguageSwitch }: { language: Language; showLanguageSwitch: boolean }) {
  const text = siteCopyFor(language);
  const alternate = language === "en" ? "es" : "en";
  const home = homePath(language);
  return <header className="site-header">
    <a className="skip-link" href="#contenido">{text.skip}</a>
    <div className="shell header-inner">
      <a className="wordmark" href={home}>CicloLocal<span aria-hidden="true">.</span></a>
      <nav aria-label={text.navigation}>
        <a href={home + "#como-funciona"}>{text.how}</a>
        <a href="/negocios/" hrefLang="es">{text.dashboard}</a>
        <a className="nav-app" href={mobileLink(language)} hrefLang={language}>{text.open}</a>
        {showLanguageSwitch && <a className="button button-secondary" href={homePath(alternate)}
          hrefLang={alternate} lang={alternate}>{alternate === "en" ? "English" : "Español"}</a>}
      </nav>
    </div>
  </header>;
}
