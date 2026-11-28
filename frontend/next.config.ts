import type { NextConfig } from "next";

// hanamii では Python（FastAPI）が API と画面の両方を配信するので、
// ここでは静的ファイルとして書き出す（out/ → ../static/）。
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // npm run dev のときだけ、/api を手元の Python（uvicorn main:app --reload）へ流す
  ...(process.env.NODE_ENV === "development"
    ? {
        async rewrites() {
          return [{ source: "/api/:path*", destination: "http://127.0.0.1:8000/api/:path*" }];
        },
      }
    : {}),
};

export default nextConfig;
