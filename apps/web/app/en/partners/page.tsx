import type { Metadata } from "next";
import { Partners } from "../../../src/ui/Partners";

export const metadata: Metadata = { title: "Partnerships" };
export default function Page() { return <Partners language="en" />; }
