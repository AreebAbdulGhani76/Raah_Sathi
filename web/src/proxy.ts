import { NextResponse, type NextRequest } from "next/server";

/**
 * Pass every /api request on to the FastAPI backend. The website never talks to the database.
 * This is not a rewrite in next.config.ts because those are fixed when the website is built.
 */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const backend = process.env.API_URL ?? "http://127.0.0.1:8000";
  return NextResponse.rewrite(new URL(pathname + search, backend));
}

export const config = { matcher: "/api/:path*" };
