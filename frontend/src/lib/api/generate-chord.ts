import type { GenerateRequest, GenerateResponse } from "@/types/api";
import { createMockResponse } from "./mock-response";

// 画面だけ確認したいときは NEXT_PUBLIC_USE_MOCK=1 npm run dev
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK === "1";

export async function generateChord(request: GenerateRequest): Promise<GenerateResponse> {
  if (USE_MOCK) {
    await new Promise((resolve) => window.setTimeout(resolve, 700));
    return createMockResponse(request);
  }
  const response = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request) });
  if (!response.ok) throw new Error("コード進行を作れませんでした。もう一度試してください。");
  return response.json() as Promise<GenerateResponse>;
}
