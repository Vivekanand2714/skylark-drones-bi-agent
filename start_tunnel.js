const fs = require("fs");
const path = require("path");
const localtunnel = require("localtunnel");

async function main() {
  const logPath = path.join(__dirname, "public_url.txt");
  const tunnel = await localtunnel({ port: 8000 });
  fs.writeFileSync(logPath, `${tunnel.url}\n`, "utf8");
  console.log(tunnel.url);
  tunnel.on("close", () => {
    fs.writeFileSync(logPath, "Tunnel closed\n", "utf8");
  });
}

main().catch((error) => {
  const logPath = path.join(__dirname, "public_url.txt");
  fs.writeFileSync(logPath, `ERROR: ${error.message}\n`, "utf8");
  console.error(error);
  process.exit(1);
});
