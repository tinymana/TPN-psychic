// The question box on Miss Linda's website. Two callers:
//   the website   { name, text }              puts one question in, if it's clean and the visitor hasn't just asked
//   the studio PC { take: true } + x-linda-key  collects what's waiting. The key is the LINDA_WEB_KEY secret
import { createClient } from "npm:@supabase/supabase-js@2";
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!), KEY = Deno.env.get("LINDA_WEB_KEY") ?? "", SITES = (Deno.env.get("LINDA_SITES") ?? "https://tinymana.github.io,https://www.thepuppet.network").split(",");
const hash = async (s: string) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(KEY + s)))].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
const same = (a: string, b: string) => { if (!a || a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
const LINK = /https?:|www\.|\S+@\S+\.\w|(?:\+?\d[\s().-]*){7,}/i;
Deno.serve(async (req) => {
  const origin = req.headers.get("origin") ?? "", cors = { "access-control-allow-origin": SITES.includes(origin) ? origin : SITES[0], "access-control-allow-headers": "content-type", vary: "origin" }, say = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { ...cors, "content-type": "application/json" } });
  if (req.method === "OPTIONS") return new Response(null, { headers: cors });
  if (req.method !== "POST") return say(405, { error: "post only" });
  let d: Record<string, unknown>; try { d = JSON.parse((await req.text()).slice(0, 2000)); } catch { return say(400, { error: "That didn't arrive in one piece. Try again." }); }
  if (d.take) {
    if (!KEY || !same(req.headers.get("x-linda-key") ?? "", KEY)) return say(403, { error: "no" });
    await db.from("linda_questions").delete().lt("created_at", new Date(Date.now() - 86400e3).toISOString());                                  // nothing is kept longer than a day
    const { data, error } = await db.from("linda_questions").update({ taken_at: new Date().toISOString() }).is("taken_at", null).gt("created_at", new Date(Date.now() - 3 * 3600e3).toISOString()).select("who,name,body"); if (error) return say(500, { error: "try again" });
    return say(200, { questions: (data ?? []).map((q) => ({ who: q.who, name: q.name, text: q.body })) });
  }
  if (!SITES.includes(origin)) return say(403, { error: "no" });
  const name = String(d.name ?? "").replace(/\s+/g, " ").trim().slice(0, 40), body = String(d.text ?? "").replace(/\s+/g, " ").trim().slice(0, 220);
  if (body.length < 3) return say(400, { error: "She needs a question to work with." });
  if (LINK.test(body + " " + name)) return say(400, { error: "Please leave out links, numbers and addresses." });
  const who = await hash((req.headers.get("x-forwarded-for") ?? "").split(",")[0]), since = (m: number) => new Date(Date.now() - m * 60e3).toISOString();
  const mine = await db.from("linda_questions").select("id", { count: "exact", head: true }).eq("who", who).gt("created_at", since(20)), all = await db.from("linda_questions").select("id", { count: "exact", head: true }).is("taken_at", null).gt("created_at", since(180));
  if ((mine.count ?? 0) > 0) return say(429, { error: "She heard you. Give her twenty minutes before the next one." });
  if ((all.count ?? 0) >= 40) return say(429, { error: "The waiting room is full right now. Try a little later." });
  const { error } = await db.from("linda_questions").insert({ who, name, body }); return error ? say(500, { error: "The line dropped. Try again." }) : say(200, { ok: true });
});
