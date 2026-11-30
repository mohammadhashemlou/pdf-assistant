import type { NextConfig } from "next";

// The API runs as a separate process (uvicorn on :8000). Proxying it through
// Next keeps the browser on one origin, so there is no CORS preflight and the
// SSE stream is not blocked by a cross-origin rule.
const API_ORIGIN = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // the floating dev badge sits on top of the composer
  devIndicators: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${API_ORIGIN}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
