import type { Language } from "@ciclolocal/api-client";
import { PartnerInquiry } from "../features/PartnerInquiry";
import { partnerCopy } from "../i18n/partners";
import { SiteFrame } from "./SiteFrame";

export function Partners({ language }: { language: Language }) {
  const text = partnerCopy(language);
  return <SiteFrame language={language} page="partners">
    <main id="contenido" className="shell partner-page">
      <header>
        <h1>{text.title}</h1>
        <p>{text.intro}</p>
      </header>
      <div className="partner-columns">
        <dl className="partner-opportunities">
          {text.opportunities.map(([title, description]) => <div key={title}>
            <dt>{title}</dt><dd>{description}</dd>
          </div>)}
        </dl>
        <PartnerInquiry language={language} />
      </div>
    </main>
  </SiteFrame>;
}
