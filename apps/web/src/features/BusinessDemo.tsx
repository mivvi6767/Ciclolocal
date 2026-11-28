"use client";

import { useBusiness } from "./useBusiness";
import { BusinessView } from "../ui/BusinessView";

export function BusinessDemo() {
  return <BusinessView model={useBusiness()} />;
}
