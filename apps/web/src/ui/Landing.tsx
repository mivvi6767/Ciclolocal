import type { Language } from "@ciclolocal/api-client";
import { demoMobileLink, marketMode } from "../api/demo";
import { appPreviewPath, dashboardPath, siteCopyFor } from "../i18n/copy";
import { landingCopy } from "../i18n/landing";
import { partnerPath } from "../i18n/partners";
import { PhonePreview } from "./AppPreview";
import { SiteFrame } from "./SiteFrame";
import { Badge, LinkButton } from "./primitives";

export function Landing({ language }: { language: Language }) {
  const text = siteCopyFor(language);
  const landing = landingCopy(language);
  const sample = demoMobileLink(language);
  const live = marketMode === "live";
  return <SiteFrame language={language}><main id="contenido">
    <section className="landing-hero">
      <div className="hero shell">
        <div className="hero-main">
          <h1>{text.heroTitle} <span>{text.heroEmphasis}</span></h1>
          <p>{text.intro}</p>
          <div className="actions">
            <LinkButton href={appPreviewPath(language)}>{landing.app}</LinkButton>
            <LinkButton href={dashboardPath(language)} secondary>{landing.market}</LinkButton>
            {sample && <LinkButton href={sample} secondary>{language === "en" ? "Try the fictional demo" : "Probar la demo ficticia"}</LinkButton>}
          </div>
          {!live && <Badge>{text.sample}</Badge>}
        </div>
        <PhonePreview language={language} className="landing-phone" />
      </div>
    </section>
    <section className="shell landing-story">
      <h2>{landing.barrier}</h2>
      <p>{landing.barrierText}</p>
      <div className="landing-paths">
        <article><h3>{landing.consumer}</h3><p>{landing.consumerText}</p>
          <a href={appPreviewPath(language)}>{landing.app}</a></article>
        <article><h3>{landing.business}</h3><p>{landing.businessText}</p>
          <a href={dashboardPath(language)}>{landing.market}</a></article>
      </div>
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
    <section className="shell landing-story landing-connection">
      <article><h2>{landing.guide}</h2><p>{landing.guideText}</p><a href={appPreviewPath(language)}>{text.open}</a></article>
      <article><h2>{landing.marketEvidence}</h2><p>{landing.marketEvidenceText}</p><a href={dashboardPath(language)}>{text.dashboard}</a></article>
      <article className="landing-technology"><h2>{landing.connection}</h2><p>{landing.connectionText}</p></article>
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
    <section className="landing-partners">
      <div className="shell">
        <h2>{landing.partners}</h2><p>{landing.partnersText}</p>
        <LinkButton href={partnerPath(language)}>{landing.partnerAction}</LinkButton>
      </div>
    </section>
  </main></SiteFrame>;
}
