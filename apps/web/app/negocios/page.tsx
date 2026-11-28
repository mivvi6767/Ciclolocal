import type { Metadata } from "next";
import { BusinessDemo } from "../../src/features/BusinessDemo";

export const metadata: Metadata = { title: "Panel de negocios" };

export default function Page() {
  return <BusinessDemo />;
}
