import type { NextConfig } from "next";

/**
 * The team's Python backend (backend/main.py). /api/* is forwarded to it, so
 * the browser only ever talks to this site. When nothing listens there, the
 * calls fail and the app uses the in-browser engine instead.
 */
const BACKEND_URL = (process.env.BRIEFREADY_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` },
    ];
  },
};

export default nextConfig;
