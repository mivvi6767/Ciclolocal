import type { Metadata } from "next";
import { appPreviewCopy } from "../../../src/i18n/app-preview";
import { AppPreview } from "../../../src/ui/AppPreview";

const copy = appPreviewCopy("en");
export const metadata: Metadata = { title: copy.title, description: copy.intro };

export default function Page() {
  return <AppPreview language="en" />;
}
