// ATHENA read-only review bridge. No background jobs, no trading, fail closed.
// Secrets READ_TOKEN and UPLOAD_TOKEN must be set privately in Cloudflare.
// Never commit credentials or evidence to GitHub.
const ORIGIN = "https://celosmj-stack.github.io";
const KEY = "snapshot:v1";
const MAX_BYTES = 900000; // Cloudflare KV single-value limit is larger; cap deliberately.
const headers = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Vary": "Origin"
};
function reply(body, status, origin) {
  const h = { ...headers };
  if (origin === ORIGIN) h["Access-Control-Allow-Origin"] = ORIGIN;
  return new Response(JSON.stringify(body), { status, headers: h });
}
async function matches(received, expected) {
  if (typeof received !== "string" || typeof expected !== "string" ||
      !received || !expected || received.length > 512 || expected.length < 32) return false;
  const digest = async v => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(v)));
  const [a, b] = await Promise.all([digest(received), digest(expected)]);
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i];
  return diff === 0;
}
function validSnapshot(data) {
  if (!data || typeof data !== "object" || Array.isArray(data) ||
      data.schema !== "athena-site-bridge-0.2" || !Array.isArray(data.candles) ||
      !data.exported_at || !Number.isFinite(Date.parse(data.exported_at))) return false;
  const markets = new Set("BTC-USD ETH-USD SOL-USD ENA-USD USELESS-USD VVV-USD WLD-USD ONDO-USD AERO-USD CGLD-USD ALGO-USD SUI-USD NEAR-USD TAO-USD SKY-USD XLM-USD".split(" "));
  const frames = new Set(["1D", "1H", "15m"]);
  if (data.candles.length > 6000) return false;
  const seen = new Set();
  for (const c of data.candles) {
    if (!c || !markets.has(c.market) || !frames.has(c.timeframe) ||
        !Number.isFinite(Date.parse(c.timestamp)) ||
        !Number.isFinite(c.close) || c.close <= 0 ||
        !["VALID", "DEGRADED"].includes(c.status)) return false;
    const key = c.market + "|" + c.timeframe + "|" + c.timestamp;
    if (seen.has(key)) return false;
    seen.add(key);
  }
  for (const k of ["research", "reviews", "audits", "replays", "issues", "legacy1m", "revisions"]) {
    if (data[k] !== undefined && !Array.isArray(data[k])) return false;
  }
  return true;
}
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get("Origin");
    if (request.method === "OPTIONS") {
      // Only the public website's origin is allowed to send authenticated GET.
      if (origin !== ORIGIN || url.pathname !== "/evidence") return reply({ status: "DENIED" }, 403);
      return new Response(null, {
        status: 204,
        headers: {
          "Access-Control-Allow-Origin": ORIGIN,
          "Access-Control-Allow-Methods": "GET",
          "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept",
          "Access-Control-Max-Age": "300",
          "Cache-Control": "no-store",
          "Vary": "Origin"
        }
      });
    }
    if (url.pathname !== "/evidence") return reply({
      service: "ATHENA Evidence Bridge", status: "LOCKED",
      authenticated: false, evidence_access: "DENIED", trading: "DISABLED"
    }, 403, origin);
    if (!env.ATHENA_EVIDENCE_PRIVATE || !env.READ_TOKEN || !env.UPLOAD_TOKEN ||
        env.READ_TOKEN === env.UPLOAD_TOKEN) {
      return reply({ status: "LOCKED", reason: "NOT_CONFIGURED" }, 503, origin);
    }
    const auth = request.headers.get("Authorization") || "";
    const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
    if (request.method === "GET") {
      if (!(await matches(token, env.READ_TOKEN))) return reply({ status: "DENIED" }, 403, origin);
      const snapshot = await env.ATHENA_EVIDENCE_PRIVATE.get(KEY);
      if (!snapshot) return reply({ status: "UNAVAILABLE", reason: "NO_PUBLISHED_SNAPSHOT" }, 404, origin);
      return new Response(snapshot, { status: 200, headers: {
        ...headers, ...(origin === ORIGIN ? { "Access-Control-Allow-Origin": ORIGIN } : {})
      } });
    }
    if (request.method === "PUT") {
      if (!(await matches(token, env.UPLOAD_TOKEN))) return reply({ status: "DENIED" }, 403, origin);
      if (request.headers.get("Content-Type")?.split(";")[0].trim() !== "application/json")
        return reply({ status: "INVALID", reason: "CONTENT_TYPE" }, 415, origin);
      if (Number(request.headers.get("Content-Length") || 0) > MAX_BYTES)
        return reply({ status: "INVALID", reason: "TOO_LARGE" }, 413, origin);
      let raw = "";
      try {
        const reader = request.body?.getReader();
        if (!reader) return reply({ status: "INVALID", reason: "EMPTY_BODY" }, 400, origin);
        const parts = [];
        let size = 0;
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          size += value.byteLength;
          if (size > MAX_BYTES) { await reader.cancel(); return reply({ status: "INVALID", reason: "TOO_LARGE" }, 413, origin); }
          parts.push(value);
        }
        const merged = new Uint8Array(size);
        let offset = 0;
        for (const part of parts) { merged.set(part, offset); offset += part.length; }
        raw = new TextDecoder("utf-8", { fatal: true }).decode(merged);
      } catch { return reply({ status: "INVALID", reason: "BAD_ENCODING" }, 400, origin); }
      let data;
      try { data = JSON.parse(raw); } catch { return reply({ status: "INVALID", reason: "BAD_JSON" }, 400, origin); }
      if (!validSnapshot(data)) return reply({ status: "INVALID", reason: "SCHEMA" }, 422, origin);
      // Reject older exports, including future-dated snapshots outside clock tolerance.
      const t = Date.parse(data.exported_at);
      if (t > Date.now() + 300000) return reply({ status: "INVALID", reason: "FUTURE_TIMESTAMP" }, 422, origin);
      const previous = await env.ATHENA_EVIDENCE_PRIVATE.get(KEY, "json");
      if (previous && Date.parse(previous.exported_at) >= t)
        return reply({ status: "CONFLICT", reason: "NOT_NEWER" }, 409, origin);
      await env.ATHENA_EVIDENCE_PRIVATE.put(KEY, raw);
      return reply({ status: "ACCEPTED", exported_at: data.exported_at, candles: data.candles.length }, 200, origin);
    }
    return reply({ status: "DENIED", reason: "METHOD" }, 405, origin);
  }
};
