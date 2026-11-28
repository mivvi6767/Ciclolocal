import type { Language } from "@ciclolocal/api-client";
import { demoMobileLink, marketMode, mobileLink } from "../api/demo";
import { dashboardPath, siteCopyFor } from "../i18n/copy";
import { SiteFrame } from "./SiteFrame";
import { Badge, LinkButton } from "./primitives";

export function Landing({ language }: { language: Language }) {
  const text = siteCopyFor(language);
  const sample = demoMobileLink(language);
  const live = marketMode === "live";
  return <SiteFrame language={language}><main id="contenido">
    <section className="hero shell">
      <div className="hero-main">
        <h1>{text.heroTitle} <em>{text.heroEmphasis}</em></h1>
        <p>{text.intro}</p>
        <div className="actions">
          <LinkButton href={mobileLink(language)}>{text.open}</LinkButton>
          <LinkButton href={dashboardPath(language)} secondary>{text.dashboard}</LinkButton>
          {sample && <LinkButton href={sample} secondary>{language === "en" ? "Try the fictional demo" : "Probar la demo ficticia"}</LinkButton>}
        </div>
      </div>
      <aside className="hero-aside" aria-label={text.demoContext}>
        {!live && <Badge>{text.sample}</Badge>}
        <h2>{text.demoHeading} <br />{text.demoEmphasis}</h2>
        <dl>
          <div><dt>{text.people}</dt><dd>{text.consumer}</dd></div>
          <div><dt>{text.businesses}</dt><dd>{text.business}</dd></div>
          <div><dt>{text.pilot}</dt><dd>Guanacaste, Costa Rica</dd></div>
        </dl>
      </aside>
    </section>
    <section className="band" id="como-funciona">
      <div className="shell">
        <h2>{text.how}</h2>
        <div className="steps">
          {(live ? language === "en" ? [
            ["Look up menstrual products", "Choose where you can shop and compare published offers and dates."],
            ["Save your options", "Reopen an access plan with its ID and private recovery key."],
            ["Explore local evidence", "Review supply observations and available aggregate market reports."],
          ] : [
            ["Busca productos menstruales", "Elige dónde puedes comprar y compara ofertas publicadas y fechas."],
            ["Guarda tus opciones", "Reabre un plan con su identificador y clave privada."],
            ["Explora la evidencia local", "Consulta observaciones de oferta e informes agregados disponibles."],
          ] : text.steps).map(([title, description]) => <article key={title}>
            <h3>{title}</h3><p>{description}</p>
          </article>)}
        </div>
      </div>
    </section>
    <section className="shell evidence" id="fuentes">
      <h2>{text.dignityHeading}</h2>
      <div>
        <p>{text.evidence}</p>
        <p>{text.secondaryGoal}</p>
        <h3>{text.limitsHeading}</h3>
        <p>{text.limits}</p>
        <p>{text.indicator}</p>
        <p>{text.hypothesis}</p>
        <ul>
          <li><a href="https://sdgs.un.org/goals/goal6">{text.goalLink}</a></li>
          <li><a href="https://sdgs.un.org/goals/goal12">{text.secondaryGoalLink}</a></li>
          <li><a href="https://www.unicef.org/supply/menstrual-hygiene-products">{text.educationLink}</a></li>
        </ul>
      </div>
    </section>
  </main></SiteFrame>;
}
