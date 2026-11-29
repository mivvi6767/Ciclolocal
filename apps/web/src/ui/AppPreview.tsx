import type { Language } from "@ciclolocal/api-client";
import { marketMode, mobileLink } from "../api/demo";
import { appPreviewCopy } from "../i18n/app-preview";
import { siteCopyFor } from "../i18n/copy";
import { SiteFrame } from "./SiteFrame";
import "../theme/app-preview.css";

export function PhonePreview({ language, className = "" }: { language: Language; className?: string }) {
  const copy = appPreviewCopy(language);
  const app = mobileLink(language);
  return <figure className={`app-preview-stage ${className}`}>
    <div className="app-preview-phone">
      <iframe src={app} title={copy.frameTitle} allow="geolocation" />
    </div>
    <figcaption><a href={app} target="_blank" rel="noreferrer">{copy.fullScreen}</a></figcaption>
  </figure>;
}

export function AppPreview({ language }: { language: Language }) {
  const copy = appPreviewCopy(language);
  const demo = marketMode === "demo";
  return <SiteFrame language={language} page="app">
    <main className="shell app-preview" id="contenido">
      <header className="app-preview-intro">
        <h1>{copy.title}</h1>
        <p>{copy.intro}</p>
        {demo && <span className="badge">{siteCopyFor(language).sample}</span>}
      </header>
      <PhonePreview language={language} />
      <section className="app-preview-walkthrough" aria-labelledby="preview-walkthrough">
        <h2 id="preview-walkthrough">{copy.walkthrough}</h2>
        <ol>
          {(demo ? copy.steps : copy.liveSteps).map((step) => <li key={step}>{step}</li>)}
        </ol>
      </section>
      <section className="app-preview-downloads" aria-labelledby="app-downloads">
        <h2 id="app-downloads">{copy.downloads}</h2>
        <p id="download-status" tabIndex={-1}>{copy.storeNote}</p>
        <div className="actions">
          <a className="button button-secondary" href="#download-status" aria-describedby="download-status">App Store</a>
          <a className="button button-secondary" href="#download-status" aria-describedby="download-status">Google Play</a>
        </div>
      </section>
    </main>
  </SiteFrame>;
}
