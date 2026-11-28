import type { Metadata } from "next";
import { Partners } from "../../../src/ui/Partners";

export const metadata: Metadata = { title: "Alianzas" };
export default function Page() { return <Partners language="es" />; }
