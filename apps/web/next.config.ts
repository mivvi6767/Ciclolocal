import type { NextConfig } from "next";

const config: NextConfig = {
  output: "export",
  ...(process.env.CICLOLOCAL_BUILD_REGIONAL_DEMO === "true" ? { distDir: "build/fictional-web" } : {}),
  trailingSlash: true,
  transpilePackages: ["@ciclolocal/api-client"],
};

export default config;
