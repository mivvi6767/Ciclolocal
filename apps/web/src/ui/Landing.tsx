import type { Language } from "@ciclolocal/api-client";
import { demoMobileLink, marketMode } from "../api/demo";
import { appPreviewPath, dashboardPath, siteCopyFor } from "../i18n/copy";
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
          <LinkButton href={appPreviewPath(language)}>{text.open}</LinkButton>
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
    <section className="band" id="como-funciona" aria-labelledby="app-explainer-title">
      <div className="shell">
        <h2 id="app-explainer-title">{text.appHeading}</h2>
        <p className="app-explainer-intro">{text.appIntro}</p>
        <div className="steps">
          {text.steps.map(([title, description]) => <article key={title}>
            <h3>{title}</h3><p>{description}</p>
          </article>)}
        </div>
        <div className="app-explainer-footer">
          <div>
            <p>{live ? text.appLiveCoverage : text.appDemoCoverage}</p>
            <p>{text.businessSummary} <a href={dashboardPath(language)}>{text.dashboard}</a></p>
          </div>
          <LinkButton href={appPreviewPath(language)}>{text.open}</LinkButton>
        </div>
      </div>
    </section>
    <section className="shell evidence" id="fuentes">
      <h2>{text.dignityHeading}</h2>
      <div>
        <p>{text.evidence}</p>
        <p>{text.secondaryGoal}</p>
        <h3>{live ? text.liveLimitsHeading : text.limitsHeading}</h3>
        <p>{live ? text.liveLimits : text.limits}</p>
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
