// next build の出力（out/）を、Python が配信する ../static/ にコピーする
import { cpSync, rmSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const out = join(root, "out");
const target = join(root, "..", "static");

if (!existsSync(join(out, "index.html"))) {
  console.error("out/index.html がありません。先に next build を実行してください。");
  process.exit(1);
}
rmSync(target, { recursive: true, force: true });
cpSync(out, target, { recursive: true });
console.log(`コピーしました: ${out} → ${target}`);
