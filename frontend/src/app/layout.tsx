import type { Metadata } from "next";
import "./globals.css";
import "./typography.css";
import "./production.css";
export const metadata: Metadata = { title: "Personal Chord | あなたの響きをつくる", description: "15の質問から、あなたをイメージしたコード進行をつくります。" };
export default function RootLayout({ children }: LayoutProps<"/">) {
  return <html lang="ja"><body>{children}</body></html>;
}
