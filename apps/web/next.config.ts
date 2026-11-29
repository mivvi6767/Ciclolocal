import type { NextConfig } from "next";

const basePath = (process.env.NEXT_PUBLIC_BASE_PATH || process.env.NEXT_BASE_PATH || "").replace(/\/$/, "");

const config: NextConfig = {
  output: "export",
  ...(process.env.CICLOLOCAL_BUILD_REGIONAL_DEMO === "true" ? { distDir: "build/fictional-web" } : {}),
  ...(process.env.CICLOLOCAL_BUILD_PUBLIC_DEMO === "true" ? { distDir: "build/public-demo-web" } : {}),
  trailingSlash: true,
  transpilePackages: ["@ciclolocal/api-client"],
  ...(basePath ? { basePath, env: { NEXT_PUBLIC_BASE_PATH: basePath } } : {}),
};

export default config;
