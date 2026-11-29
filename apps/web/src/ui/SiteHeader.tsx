import type { Language } from "@ciclolocal/api-client";
import { appPreviewPath, dashboardPath, homePath, siteCopyFor } from "../i18n/copy";
import { partnerCopy, partnerPath } from "../i18n/partners";

export type SitePage = "home" | "business" | "partners" | "app";

export function SiteHeader({ language, page }: { language: Language; page: SitePage }) {
  const text = siteCopyFor(language);
  const alternate = language === "en" ? "es" : "en";
  const home = homePath(language);
  const switchPath = page === "business" ? dashboardPath(alternate)
    : page === "partners" ? partnerPath(alternate) : page === "app" ? appPreviewPath(alternate) : homePath(alternate);
  const links = <>
    <a href={home + "#como-funciona"}>{text.how}</a>
    <a href={dashboardPath(language)} hrefLang={language} aria-current={page === "business" ? "page" : undefined}>{text.dashboard}</a>
    <a href={partnerPath(language)} aria-current={page === "partners" ? "page" : undefined}>{partnerCopy(language).nav}</a>
    <a className="button nav-app" href={appPreviewPath(language)} hrefLang={language} aria-current={page === "app" ? "page" : undefined}>{text.open}</a>
  </>;
  return <header className="site-header">
    <a className="skip-link" href="#contenido">{text.skip}</a>
    <div className="shell header-inner">
      <a className="wordmark" href={home}>CicloLocal<span aria-hidden="true">.</span></a>
      <nav className="site-nav-wide" aria-label={text.navigation}>{links}</nav>
      <div className="site-header-tools">
        <a className="button button-secondary site-language" href={switchPath}
          hrefLang={alternate} lang={alternate}>{alternate === "en" ? "English" : "Español"}</a>
        <details className="site-menu">
          <summary className="button button-secondary">{language === "en" ? "Menu" : "Menú"}</summary>
          <nav aria-label={text.navigation}>{links}</nav>
        </details>
      </div>
    </div>
  </header>;
}
