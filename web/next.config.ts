import type { NextConfig } from "next";

// Without an API the site is plain files, built from the bundled demo data.
const config: NextConfig = {
  output: process.env.RECURVE_API_URL ? undefined : "export",
  basePath: process.env.BASE_PATH || undefined,
  trailingSlash: true,
  env: { NEXT_PUBLIC_BASE_PATH: process.env.BASE_PATH ?? "" },
};

export default config;
