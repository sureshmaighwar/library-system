import type { NextConfig } from "next";

const nextConfig: NextConfig = {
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
  // The Django API routes end in a slash. Without this, Next answers every
  // `/api/.../` call with a redirect before the request reaches the
  // pass-through, which costs a round trip on every write.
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
