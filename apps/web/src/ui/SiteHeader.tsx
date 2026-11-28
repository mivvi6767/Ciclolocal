import { mobileUrl } from "../api/demo";
import { siteCopy as text } from "../i18n/copy";

export function SiteHeader() {
  return <header className="site-header">
    <a className="skip-link" href="#contenido">Ir al contenido</a>
    <div className="shell header-inner">
      <a className="wordmark" href="/">CicloLocal<span aria-hidden="true">.</span></a>
      <nav aria-label="Principal">
        <a href="/#como-funciona">{text.how}</a>
        <a href="/negocios/">{text.dashboard}</a>
        <a className="nav-app" href={mobileUrl}>{text.open}</a>
      </nav>
    </div>
  </header>;
}
