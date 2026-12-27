import type { NextConfig } from "next";

const config: NextConfig = {
  devIndicators: false,
  async rewrites() {
    const api = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";
    return [{ source: "/api/v1/:path*", destination: api.replace(/\/$/, "") + "/api/v1/:path*" }];
  },
};

export default config;
