import type { Metadata } from "next";
import type { ReactNode } from "react";
import { siteCopyFor } from "../../src/i18n/copy";
import "../../src/theme/globals.css";

const text = siteCopyFor("en");

export const metadata: Metadata = { title: text.title, description: text.description };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
