const FROM = "Sane Service AB <info@saneserviceab.se>";
const TO = "info@saneserviceab.se";

function clean(value, max) {
  return String(value ?? "")
    .replace(/[\u0000-\u001F\u007F]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, max);
}

function cleanText(value, max) {
  return String(value ?? "")
    .replace(/\r\n/g, "\n")
    .replace(/[^\S\n]+/g, " ")
    .replace(/\n{3,}/g, "\n\n")
    .trim()
    .slice(0, max);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[char]));
}

export function parseSubmission(body) {
  const data = body && typeof body === "object" ? body : {};
  if (clean(data._honey, 200)) return { ok: true, ignored: true };

  const fields = {
    name: clean(data.Namn, 120),
    phone: clean(data.Telefon, 40),
    email: clean(data["E-post"], 200),
    company: clean(data.Företag, 160),
    address: clean(data.Adress, 200),
    message: cleanText(data.Meddelande, 4000),
    service: clean(data.Tjänst, 80),
    page: clean(data._url, 300),
    subject: clean(data._subject, 160) || "Ny förfrågan (saneab.se)",
  };

  if (!fields.name || !fields.phone || !fields.email) {
    return { ok: false, status: 400, message: "Fyll i namn, telefon och e-post." };
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(fields.email)) {
    return { ok: false, status: 400, message: "E-postadressen ser inte giltig ut." };
  }
  return { ok: true, fields };
}

function row(label, value) {
  if (!value) return "";
  return `<tr><td style="padding:6px 16px 6px 0;color:#5c6b7a;vertical-align:top">${label}</td><td style="padding:6px 0">${escapeHtml(value)}</td></tr>`;
}

export function emailContent(fields) {
  const text = [
    fields.subject,
    "",
    `Namn: ${fields.name}`,
    `Telefon: ${fields.phone}`,
    `E-post: ${fields.email}`,
    fields.company && `Företag: ${fields.company}`,
    fields.address && `Adress: ${fields.address}`,
    fields.service && `Tjänst: ${fields.service}`,
    fields.page && `Sida: ${fields.page}`,
    "",
    fields.message || "(inget meddelande)",
  ].filter(Boolean).join("\n");

  const html = `<div style="font-family:Arial,sans-serif;font-size:15px;color:#1b2636">
<p style="margin:0 0 12px">Ny förfrågan från saneab.se</p>
<table style="border-collapse:collapse">${row("Namn", fields.name)}${row("Telefon", fields.phone)}${row("E-post", fields.email)}${row("Företag", fields.company)}${row("Adress", fields.address)}${row("Tjänst", fields.service)}${row("Sida", fields.page)}</table>
${fields.message ? `<p style="white-space:pre-wrap;margin:16px 0 0">${escapeHtml(fields.message)}</p>` : ""}
</div>`;

  return { text, html };
}

function readBody(req) {
  if (req.body && typeof req.body === "object") return req.body;
  if (typeof req.body === "string" && req.body) {
    try {
      return JSON.parse(req.body);
    } catch {
      return Object.fromEntries(new URLSearchParams(req.body));
    }
  }
  return {};
}

function respond(req, res, status, payload) {
  const json = String(req.headers["content-type"] || "").includes("application/json");
  if (json) {
    res.status(status).json(payload);
    return;
  }
  const title = payload.ok ? "Tack" : "Något gick fel";
  const text = payload.ok
    ? "Tack! Vi kontaktar dig inom 24 timmar."
    : escapeHtml(payload.message || "Något gick fel. Ring 073-375 77 82.");
  res.status(status).setHeader("Content-Type", "text/html; charset=utf-8");
  res.send(`<!doctype html><meta charset="utf-8"><title>${title}</title><p>${text}</p><p><a href="/">Tillbaka till saneab.se</a></p>`);
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    respond(req, res, 405, { ok: false, message: "Metoden stöds inte." });
    return;
  }

  const parsed = parseSubmission(readBody(req));
  if (!parsed.ok) {
    respond(req, res, parsed.status, parsed);
    return;
  }
  if (parsed.ignored) {
    respond(req, res, 200, { ok: true });
    return;
  }

  const apiKey = process.env.RESEND_API_KEY;
  if (!apiKey) {
    console.error("RESEND_API_KEY saknas");
    respond(req, res, 500, { ok: false, message: "Formuläret är inte konfigurerat." });
    return;
  }

  const { fields } = parsed;
  const content = emailContent(fields);
  let result;
  try {
    result = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: FROM,
        to: [TO],
        reply_to: fields.email,
        subject: fields.subject,
        html: content.html,
        text: content.text,
      }),
    });
  } catch (error) {
    console.error("Resend gick inte att nå", error);
    respond(req, res, 502, { ok: false, message: "Mejlet kunde inte skickas." });
    return;
  }

  if (!result.ok) {
    const detail = await result.text();
    console.error("Resend avvisade mejlet", result.status, detail);
    respond(req, res, 502, { ok: false, message: "Mejlet kunde inte skickas." });
    return;
  }

  respond(req, res, 200, { ok: true });
}
