import type { Metadata } from "next";
import { BusinessDemo } from "../../../src/features/BusinessDemo";
import { SiteFrame } from "../../../src/ui/SiteFrame";

export const metadata: Metadata = { title: "Panel de negocios" };

export default function Page() {
  return <SiteFrame language="es" page="business"><BusinessDemo language="es" /></SiteFrame>;
}
