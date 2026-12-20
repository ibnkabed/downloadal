// The page is static; this worker only joins the Mac download, which is cut into parts in /_dl/dmg/
// (manifest.json lists them; Pages serves static files of at most 25 MiB each). Built by tools/mac_site.py.
const DOWNLOADS = { "/download/Downloadal-Mac.dmg": ["/_dl/dmg/", "application/x-apple-diskimage"] };

async function parts(request, env, folder, type) {
  const listed = await env.ASSETS.fetch(new Request(new URL(folder + "manifest.json", request.url)));
  if (!listed.ok) return new Response("Not available yet.", { status: 404 });
  const m = await listed.json();
  const { readable, writable } = new TransformStream();
  (async () => {
    try {
      for (const part of m.parts) {
        const reply = await env.ASSETS.fetch(new Request(new URL(folder + part, request.url)));
        if (!reply.ok) throw new Error("missing part " + part);
        await reply.body.pipeTo(writable, { preventClose: true });
      }
      await writable.close();
    } catch (error) {
      await writable.abort(error);
    }
  })().catch(() => {});
  return new Response(readable, { headers: { "content-type": type, "content-length": String(m.size),
    "content-disposition": `attachment; filename="${m.name}"`, "cache-control": "no-store", "x-checksum-sha256": m.sha256 || "" } });
}

export default {
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (DOWNLOADS[path]) return parts(request, env, ...DOWNLOADS[path]);
    return env.ASSETS.fetch(request);
  },
};
