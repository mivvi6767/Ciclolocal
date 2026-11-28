import { mobileUrl } from "../api/demo";
import { siteCopy as text } from "../i18n/copy";
import { Badge, LinkButton } from "./primitives";

export function Landing() {
  return <main id="contenido">
    <section className="hero shell">
      <div className="hero-main">
        <h1>Acceso menstrual, <em>desde lo local.</em></h1>
        <p>{text.intro}</p>
        <div className="actions">
          <LinkButton href={mobileUrl}>{text.open}</LinkButton>
          <LinkButton href="/negocios/" secondary>{text.dashboard}</LinkButton>
        </div>
      </div>
      <aside className="hero-aside" aria-label="Contexto de la demostración">
        <Badge>{text.sample}</Badge>
        <h2>Una búsqueda. <br />Dos perspectivas.</h2>
        <dl>
          <div><dt>Personas</dt><dd>{text.consumer}</dd></div>
          <div><dt>Negocios</dt><dd>{text.business}</dd></div>
          <div><dt>Contexto propuesto</dt><dd>Guanacaste, Costa Rica</dd></div>
        </dl>
      </aside>
    </section>
    <section className="band" id="como-funciona">
      <div className="shell">
        <h2>{text.how}</h2>
        <div className="steps">
          {text.steps.map(([title, description]) => <article key={title}>
            <h3>{title}</h3><p>{description}</p>
          </article>)}
        </div>
      </div>
    </section>
    <section className="shell evidence" id="fuentes">
      <h2>{text.education}</h2>
      <div>
        <p>{text.evidence} {text.hypothesis}</p>
        <p>{text.limits}</p>
        <ul>
          <li><a href="https://sdgs.un.org/goals/goal12">{text.goalLink}</a></li>
          <li><a href="https://www.unicef.org/supply/menstrual-hygiene-products">{text.educationLink}</a></li>
        </ul>
      </div>
    </section>
  </main>;
}
