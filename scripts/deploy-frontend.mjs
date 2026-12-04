import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const frontendDir = path.join(rootDir, "frontend");
const distDir = path.join(frontendDir, "dist");

const [bucketName, distributionId] = process.argv.slice(2);
if (!bucketName || !distributionId) {
  console.error(
    "Usage: node scripts/deploy-frontend.mjs <FrontendBucketName> <CloudFrontDistributionId>"
  );
  process.exit(1);
}

function run(cmd, args, cwd = rootDir) {
  const res = spawnSync(cmd, args, { cwd, stdio: "inherit", shell: process.platform === "win32" });
  if (res.status !== 0) {
    process.exit(res.status ?? 1);
  }
}

run("npm", ["run", "build"], frontendDir);
run("aws", ["s3", "sync", distDir, `s3://${bucketName}`, "--delete", "--exclude", "index.html", "--cache-control", "public,max-age=31536000,immutable"]);
run("aws", ["s3", "cp", path.join(distDir, "index.html"), `s3://${bucketName}/index.html`, "--cache-control", "no-cache,no-store,must-revalidate"]);
run("aws", ["cloudfront", "create-invalidation", "--distribution-id", distributionId, "--paths", "/*"]);
