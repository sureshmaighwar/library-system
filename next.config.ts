import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Dev mein RSC data loaders do baar na chalein
  reactStrictMode: false,
  allowedDevOrigins: [
    "e2b.app",
    "**.e2b.app",
    "agent37.app",
    "**.agent37.app",
    "on.boat.dev",
    "**.on.boat.dev",
  ],
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  skipTrailingSlashRedirect: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;