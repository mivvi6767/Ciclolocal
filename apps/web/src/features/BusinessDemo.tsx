"use client";

import type { Language } from "@ciclolocal/api-client";
import { useEffect, useState } from "react";
import { useBusiness } from "./useBusiness";
import { useMarket } from "./useMarket";
import type { MarketTab } from "../i18n/market";
import { SourcingWorkspace } from "../ui/BusinessView";
import { MarketView } from "../ui/MarketView";
import "../theme/market.css";

export function BusinessDemo({ language }: { language: Language }) {
  const [tab, setTab] = useState<MarketTab>("overview");
  const market = useMarket(language);
  const sourcing = useBusiness(language);
  useEffect(() => {
    if (tab === "reports") void market.list();
  }, [tab]);
  function select(next: MarketTab) {
    setTab(next);
    if (next !== tab) document.getElementById("contenido")?.scrollIntoView({ block: "start" });
  }
  return <MarketView model={market} tab={tab} go={select}
    sourcing={(view) => <SourcingWorkspace model={sourcing} view={view} />} />;
}
