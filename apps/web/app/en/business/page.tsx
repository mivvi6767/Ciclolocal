import type { Metadata } from "next";
import { BusinessDemo } from "../../../src/features/BusinessDemo";
import { SiteFrame } from "../../../src/ui/SiteFrame";

export const metadata: Metadata = { title: "Business dashboard" };

export default function Page() {
  return <SiteFrame language="en" page="business"><BusinessDemo language="en" /></SiteFrame>;
}
