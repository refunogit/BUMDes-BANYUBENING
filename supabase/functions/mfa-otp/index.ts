// Supabase Edge Function: MFA OTP untuk aplikasi desktop BUMDes.
// Secret yang dibutuhkan: OTP_PEPPER dan kredensial provider email/WhatsApp.
// Jangan pernah menaruh service-role key atau OTP_PEPPER di aplikasi klien.

import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const JSON_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type, x-device-id",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const OTP_TTL_SECONDS = 300;

type Channel = "email" | "whatsapp";

type RequestBody = {
  action?: "send" | "verify";
  channel?: Channel;
  device_id?: string;
  destination?: string;
  challenge_id?: string;
  code?: string;
};

function response(body: Record<string, unknown>, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: JSON_HEADERS });
}

function env(name: string): string {
  return (Deno.env.get(name) || "").trim();
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs = 10_000,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

function randomSixDigits(): string {
  const limit = Math.floor(0x1_0000_0000 / 1_000_000) * 1_000_000;
  const buffer = new Uint32Array(1);
  do {
    crypto.getRandomValues(buffer);
  } while (buffer[0] >= limit);
  return String(buffer[0] % 1_000_000).padStart(6, "0");
}

async function hmacHex(pepper: string, message: string): Promise<string> {
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(pepper),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    encoder.encode(message),
  );
  return Array.from(new Uint8Array(signature))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

function sessionIdFromJwt(token: string): string {
  // getUser() di atas sudah memvalidasi token. Klaim session_id dipakai untuk
  // mengikat OTP ke sesi Auth ini, bukan ke sesi pending/perangkat lain.
  try {
    const parts = token.split(".");
    if (parts.length < 2) return "";
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(Math.ceil(base64.length / 4) * 4, "=");
    const bytes = Uint8Array.from(atob(padded), (char) => char.charCodeAt(0));
    const payload = JSON.parse(new TextDecoder().decode(bytes));
    const sessionId = String(payload.session_id || "");
    return UUID_PATTERN.test(sessionId) ? sessionId : "";
  } catch {
    return "";
  }
}

function maskEmail(email: string): string {
  const [local, domain] = email.split("@");
  if (!domain) return "***";
  const visible = local.length <= 2 ? local.slice(0, 1) : local.slice(0, 2);
  return `${visible}***@${domain}`;
}

function normalizePhone(raw: string): string {
  let digits = raw.replace(/[^0-9+]/g, "");
  if (digits.startsWith("0")) digits = `+62${digits.slice(1)}`;
  if (digits.startsWith("62")) digits = `+${digits}`;
  if (!/^\+[1-9][0-9]{7,14}$/.test(digits)) {
    throw new Error("Nomor WhatsApp tidak valid.");
  }
  return digits;
}

function maskPhone(phone: string): string {
  const digits = phone.replace("+", "");
  return `+${digits.slice(0, 3)}******${digits.slice(-2)}`;
}

type WhatsAppDestination =
  | { status: "OK"; destination: string }
  | {
    status:
      | "INVALID_DESTINATION"
      | "DESTINATION_NOT_ALLOWED"
      | "SERVER_NOT_CONFIGURED";
  };

function resolveWhatsAppDestination(raw: string): WhatsAppDestination {
  // Nomor tujuan adalah bagian dari faktor kedua. Jangan biarkan pembawa sesi
  // pending memilih nomor bebas, karena itu berarti OTP dapat dikirim ke nomor
  // penyerang. Server menentukan satu nomor resmi atau daftar nomor resmi.
  const official = env("OTP_WHATSAPP_TO");
  const allowedList = env("OTP_WHATSAPP_ALLOWED_NUMBERS");
  const allowed: string[] = [];
  try {
    if (official) allowed.push(normalizePhone(official));
    for (const item of allowedList.split(",")) {
      if (item.trim()) allowed.push(normalizePhone(item));
    }
  } catch {
    return { status: "SERVER_NOT_CONFIGURED" };
  }
  const uniqueAllowed = [...new Set(allowed)];
  if (uniqueAllowed.length === 0) return { status: "SERVER_NOT_CONFIGURED" };
  if (!raw.trim()) return { status: "OK", destination: uniqueAllowed[0] };

  let requested: string;
  try {
    requested = normalizePhone(raw);
  } catch {
    return { status: "INVALID_DESTINATION" };
  }
  if (!uniqueAllowed.includes(requested)) {
    return { status: "DESTINATION_NOT_ALLOWED" };
  }
  return { status: "OK", destination: requested };
}

async function sendEmailOtp(destination: string, code: string): Promise<void> {
  const provider = (env("OTP_EMAIL_PROVIDER") || "resend").toLowerCase();
  const fromAddress = env("OTP_EMAIL_FROM");
  const fromName = env("OTP_EMAIL_FROM_NAME") || "BUMDes Banyu Bening";
  if (!fromAddress) throw new Error("OTP_EMAIL_FROM belum diatur.");

  const subject = "Kode OTP BUMDes Banyu Bening";
  const text =
    `Kode OTP Anda: ${code}\n\nBerlaku 5 menit dan hanya dapat dipakai satu kali. ` +
    "Jangan berikan kode ini kepada siapa pun, termasuk petugas yang menghubungi Anda.";

  if (provider === "resend") {
    const token = env("RESEND_API_KEY");
    if (!token) throw new Error("RESEND_API_KEY belum diatur.");
    const result = await fetchWithTimeout("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: `${fromName} <${fromAddress}>`,
        to: [destination],
        subject,
        text,
      }),
    });
    if (!result.ok) throw new Error(`Resend HTTP ${result.status}`);
    return;
  }

  if (provider === "brevo") {
    const token = env("BREVO_API_KEY");
    if (!token) throw new Error("BREVO_API_KEY belum diatur.");
    const result = await fetchWithTimeout(
      "https://api.brevo.com/v3/smtp/email",
      {
        method: "POST",
        headers: {
          "api-key": token,
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          sender: { name: fromName, email: fromAddress },
          to: [{ email: destination }],
          subject,
          textContent: text,
        }),
      },
    );
    if (!result.ok) throw new Error(`Brevo HTTP ${result.status}`);
    return;
  }

  throw new Error("Provider email OTP tidak dikenal.");
}

async function sendWhatsAppOtp(
  destination: string,
  code: string,
): Promise<void> {
  const provider = (env("OTP_WHATSAPP_PROVIDER") || "fonnte").toLowerCase();
  const message = `Kode OTP BUMDes Banyu Bening: ${code}\n` +
    "Berlaku 5 menit dan hanya sekali pakai. Jangan bagikan kode ini kepada siapa pun.";

  if (provider === "fonnte") {
    const token = env("FONNTE_TOKEN");
    if (!token) throw new Error("FONNTE_TOKEN belum diatur.");
    // Gateway lokal umumnya menginginkan 628... tanpa tanda plus.
    const body = new URLSearchParams({
      target: destination.replace(/^\+/, ""),
      message,
    });
    const result = await fetchWithTimeout("https://api.fonnte.com/send", {
      method: "POST",
      headers: {
        Authorization: token,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body,
    });
    const payload = await result.json().catch(() => ({}));
    if (!result.ok || payload.status === false || payload.status === "false") {
      throw new Error(`Fonnte HTTP ${result.status}`);
    }
    return;
  }

  if (provider === "wablas") {
    const token = env("WABLAS_TOKEN");
    const baseUrl = env("WABLAS_URL").replace(/\/$/, "");
    if (!token || !baseUrl) {
      throw new Error("WABLAS_TOKEN/WABLAS_URL belum diatur.");
    }
    const body = new URLSearchParams({
      phone: destination.replace(/^\+/, ""),
      message,
    });
    const result = await fetchWithTimeout(`${baseUrl}/api/send-message`, {
      method: "POST",
      headers: {
        Authorization: token,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body,
    });
    const payload = await result.json().catch(() => ({}));
    if (!result.ok || payload.status === false || payload.status === "false") {
      throw new Error(`Wablas HTTP ${result.status}`);
    }
    return;
  }

  if (provider === "cloud") {
    const token = env("WHATSAPP_CLOUD_TOKEN");
    const phoneNumberId = env("WHATSAPP_PHONE_NUMBER_ID");
    if (!token || !phoneNumberId || !apiVersion) {
      throw new Error(
        "WHATSAPP_CLOUD_TOKEN/WHATSAPP_PHONE_NUMBER_ID/" +
          "WHATSAPP_CLOUD_API_VERSION belum diatur.",
      );
    }
    const apiVersion = env("WHATSAPP_CLOUD_API_VERSION");
    const templateName = env("WHATSAPP_CLOUD_TEMPLATE_NAME");
    const templateLanguage = env("WHATSAPP_CLOUD_TEMPLATE_LANGUAGE") || "id";
    const to = destination.replace("+", "");
    // Pesan teks bebas hanya bekerja dalam jendela layanan WhatsApp. Untuk OTP
    // produksi, gunakan template autentikasi yang sudah disetujui Meta.
    const payload = templateName
      ? {
        messaging_product: "whatsapp",
        to,
        type: "template",
        template: {
          name: templateName,
          language: { code: templateLanguage },
          components: [{
            type: "body",
            parameters: [{ type: "text", text: code }],
          }],
        },
      }
      : {
        messaging_product: "whatsapp",
        to,
        type: "text",
        text: { body: message },
      };
    const result = await fetchWithTimeout(
      `https://graph.facebook.com/${apiVersion}/${phoneNumberId}/messages`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      },
    );
    if (!result.ok) throw new Error(`WhatsApp Cloud HTTP ${result.status}`);
    return;
  }

  throw new Error("Provider WhatsApp OTP tidak dikenal.");
}

Deno.serve(async (request) => {
  if (request.method === "OPTIONS") {
    return new Response("ok", { headers: JSON_HEADERS });
  }
  if (request.method !== "POST") {
    return response({ status: "METHOD_NOT_ALLOWED" }, 405);
  }

  const supabaseUrl = env("SUPABASE_URL");
  const anonKey = env("SUPABASE_ANON_KEY");
  const serviceRoleKey = env("SUPABASE_SERVICE_ROLE_KEY");
  const pepper = env("OTP_PEPPER");
  if (!supabaseUrl || !anonKey || !serviceRoleKey || pepper.length < 32) {
    return response({ status: "SERVER_NOT_CONFIGURED" }, 500);
  }

  const authorization = request.headers.get("Authorization") || "";
  if (!authorization.startsWith("Bearer ")) {
    return response({ status: "AUTH_REQUIRED" }, 401);
  }
  const accessToken = authorization.slice(7).trim();
  if (!accessToken) return response({ status: "AUTH_REQUIRED" }, 401);

  let body: RequestBody;
  try {
    body = await request.json();
  } catch {
    return response({ status: "INVALID_REQUEST" }, 400);
  }

  const deviceId = String(body.device_id || "");
  if (!UUID_PATTERN.test(deviceId)) {
    return response({ status: "INVALID_DEVICE" }, 400);
  }
  const headerDeviceId = request.headers.get("x-device-id") || "";
  if (headerDeviceId !== deviceId) {
    return response({ status: "DEVICE_MISMATCH" }, 400);
  }

  const authClient = createClient(supabaseUrl, anonKey, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: userData, error: userError } = await authClient.auth.getUser(
    accessToken,
  );
  const user = userData?.user;
  if (userError || !user) return response({ status: "AUTH_REQUIRED" }, 401);
  const sessionId = sessionIdFromJwt(accessToken);
  if (!sessionId) return response({ status: "AUTH_SESSION_REQUIRED" }, 401);

  const service = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });

  try {
    if (body.action === "send") {
      const requestedChannel = body.channel || "email";
      if (requestedChannel !== "email" && requestedChannel !== "whatsapp") {
        return response({ status: "INVALID_CHANNEL" }, 400);
      }
      const channel: Channel = requestedChannel;
      let destination = "";
      let destinationHint = "";
      if (channel === "email") {
        destination = String(user.email || "").trim().toLowerCase();
        if (!destination) {
          return response({ status: "EMAIL_NOT_AVAILABLE" }, 400);
        }
        destinationHint = maskEmail(destination);
      } else {
        const resolved = resolveWhatsAppDestination(
          String(body.destination || ""),
        );
        if (resolved.status !== "OK") {
          return response({ status: resolved.status }, 200);
        }
        destination = resolved.destination;
        destinationHint = maskPhone(destination);
      }

      const challengeId = crypto.randomUUID();
      const code = randomSixDigits();
      const codeHmac = await hmacHex(
        pepper,
        `${challengeId}:${user.id}:${deviceId}:${code}`,
      );

      const { data, error } = await service.rpc("create_mfa_otp_challenge", {
        p_challenge_id: challengeId,
        p_user_id: user.id,
        p_device_id: deviceId,
        p_session_id: sessionId,
        p_channel: channel,
        p_destination_hint: destinationHint,
        p_code_hmac: codeHmac,
        p_ttl_seconds: OTP_TTL_SECONDS,
      });
      if (error) throw new Error(`create_mfa_otp_challenge: ${error.message}`);
      if (data?.status !== "OK") return response(data, 200);

      try {
        if (channel === "email") {
          await sendEmailOtp(destination, code);
        } else {
          await sendWhatsAppOtp(destination, code);
        }
      } catch (deliveryError) {
        await service.rpc("invalidate_mfa_otp_challenge", {
          p_challenge_id: challengeId,
          p_user_id: user.id,
          p_device_id: deviceId,
        });
        console.error(
          "OTP delivery failed",
          deliveryError instanceof Error ? deliveryError.message : "unknown",
        );
        return response({
          status: "DELIVERY_FAILED",
          retry_after_seconds: 60,
        }, 200);
      }

      return response({
        status: "OK",
        challenge_id: challengeId,
        channel,
        destination_hint: destinationHint,
        expires_at: data.expires_at,
        resend_after_seconds: data.resend_after_seconds,
      });
    }

    if (body.action === "verify") {
      const challengeId = String(body.challenge_id || "");
      const code = String(body.code || "").trim();
      if (!UUID_PATTERN.test(challengeId)) {
        return response({ status: "INVALID_REQUEST" }, 400);
      }
      if (!/^[0-9]{6}$/.test(code)) {
        return response({ status: "INVALID_CODE", attempts_remaining: 3 }, 200);
      }
      const codeHmac = await hmacHex(
        pepper,
        `${challengeId}:${user.id}:${deviceId}:${code}`,
      );
      const { data, error } = await service.rpc("verify_mfa_otp_challenge", {
        p_challenge_id: challengeId,
        p_user_id: user.id,
        p_device_id: deviceId,
        p_session_id: sessionId,
        p_code_hmac: codeHmac,
      });
      if (error) throw new Error(`verify_mfa_otp_challenge: ${error.message}`);
      return response(data, 200);
    }

    return response({ status: "INVALID_ACTION" }, 400);
  } catch (error) {
    console.error(
      "mfa-otp",
      error instanceof Error ? error.message : "unknown",
    );
    return response({ status: "SERVER_ERROR" }, 500);
  }
});
