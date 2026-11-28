"use client";

import type { Language } from "@ciclolocal/api-client";
import { useBusiness } from "./useBusiness";
import { BusinessView } from "../ui/BusinessView";

export function BusinessDemo({ language }: { language: Language }) {
  return <BusinessView model={useBusiness(language)} />;
}
