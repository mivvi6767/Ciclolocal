import type { Metadata } from "next";
import type { ReactNode } from "react";
import { siteCopy } from "../../src/i18n/copy";
import "../../src/theme/globals.css";

export const metadata: Metadata = {
  title: { default: siteCopy.title, template: "%s · CicloLocal" },
  description: siteCopy.description,
};

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="es"><body>{children}</body></html>;
}
