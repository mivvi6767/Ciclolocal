"use client";

import { useRef, useState, type FormEvent } from "react";
import type { API, Language } from "@ciclolocal/api-client";
import { marketMode, websiteApi } from "../api/demo";
import { partnerCopy } from "../i18n/partners";
import { countryNames } from "../i18n/market";
import { Button, Input, Notice, Select } from "../ui/primitives";

export function PartnerInquiry({ language }: { language: Language }) {
  const text = partnerCopy(language);
  const [state, setState] = useState<"idle" | "sending" | "sent">("idle");
  const [error, setError] = useState("");
  const sending = useRef(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (sending.current || state === "sent") return;
    const form = event.currentTarget;
    const data = new FormData(form);
    if (data.get("consent") !== "on") return;
    const get = (name: string) => String(data.get(name) ?? "");
    setError("");
    setState("sending");
    sending.current = true;
    try {
      await websiteApi(language).partnership({
        name: get("name"), organization: get("organization"), email: get("email"),
        country: get("country") as API["PartnershipRequest"]["country"],
        partner_type: get("partner_type") as API["PartnershipRequest"]["partner_type"],
        message: get("message"), consent: true, website: get("website"),
      });
      form.reset();
      setState("sent");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : text.retry);
      setState("idle");
    } finally {
      sending.current = false;
    }
  }

  return <form id="partner-inquiry" className="form partner-form" onSubmit={(event) => void submit(event)}>
    <h2>{text.form}</h2>
    {marketMode === "demo" && <p className="meta">{text.demoForm}</p>}
    {state === "sent" ? <Notice>{text.received}</Notice> : <>
      <fieldset disabled={state === "sending"} className="form">
        <div className="field-grid">
          <Input label={text.name} name="name" autoComplete="name" maxLength={100} required />
          <Input label={text.organization} name="organization" autoComplete="organization" maxLength={150} required />
        </div>
        <Input label={text.email} name="email" type="email" autoComplete="email" maxLength={254} required />
        <div className="field-grid">
          <Select label={text.country} name="country" defaultValue="" required>
            <option value="" disabled>{text.select}</option>
            {Object.entries(countryNames).map(([id, name]) => <option key={id} value={id}>{name[language]}</option>)}
          </Select>
          <Select label={text.type} name="partner_type" defaultValue="" required>
            <option value="" disabled>{text.select}</option>
            {Object.entries(text.types).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </Select>
        </div>
        <label className="field">
          {text.message}
          <textarea name="message" rows={5} minLength={10} maxLength={2000} required aria-describedby="partner-message" />
        </label>
        <p className="meta" id="partner-message">{text.messageHint}</p>
        <label className="partner-consent">
          <input type="checkbox" name="consent" required />
          <span>{text.consent}</span>
        </label>
        <label className="partner-trap" aria-hidden="true">
          Website<input name="website" tabIndex={-1} autoComplete="off" />
        </label>
        <div className="actions"><Button type="submit">{state === "sending" ? text.sending : text.send}</Button></div>
      </fieldset>
      {error && <Notice error>{error}</Notice>}
    </>}
  </form>;
}
