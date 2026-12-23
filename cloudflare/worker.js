// ATHENA Evidence Bridge — initial deny-by-default deployment.
// No market data, no credentials, no storage, no trading.
export default {
  async fetch(request, env, ctx) {
    return new Response(JSON.stringify({
      service: "ATHENA Evidence Bridge",
      status: "LOCKED",
      authenticated: false,
      evidence_access: "DENIED",
      trading: "DISABLED"
    }), {
      status: 403,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff"
      }
    });
  }
};
