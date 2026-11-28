import type { Language } from "@ciclolocal/api-client";
import { mobileLink } from "../api/demo";
import { dashboardPath, homePath, siteCopyFor } from "../i18n/copy";
import { partnerCopy, partnerPath } from "../i18n/partners";

export function SiteHeader({ language, page }: { language: Language; page: "home" | "business" | "partners" }) {
  const text = siteCopyFor(language);
  const alternate = language === "en" ? "es" : "en";
  const home = homePath(language);
  const switchPath = page === "business" ? dashboardPath(alternate)
    : page === "partners" ? partnerPath(alternate) : homePath(alternate);
  return <header className="site-header">
    <a className="skip-link" href="#contenido">{text.skip}</a>
    <div className="shell header-inner">
      <a className="wordmark" href={home}>CicloLocal<span aria-hidden="true">.</span></a>
      <nav aria-label={text.navigation}>
        <a href={home + "#como-funciona"}>{text.how}</a>
        <a href={dashboardPath(language)} hrefLang={language} aria-current={page === "business" ? "page" : undefined}>{text.dashboard}</a>
        <a href={partnerPath(language)} aria-current={page === "partners" ? "page" : undefined}>{partnerCopy(language).nav}</a>
        <a className="nav-app" href={mobileLink(language)} hrefLang={language}>{text.open}</a>
        <a className="button button-secondary" href={switchPath}
          hrefLang={alternate} lang={alternate}>{alternate === "en" ? "English" : "Español"}</a>
      </nav>
    </div>
  </header>;
}
