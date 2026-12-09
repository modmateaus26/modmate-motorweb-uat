import { NextRequest } from "next/server";
import {
  localBuildAdvisor,
  systemPromptForLlm,
  type ChatMessage,
} from "@/lib/advisor";
import { assertSameOriginMutation } from "@/lib/request-guard";

type Body = {
  messages?: ChatMessage[];
  vehicleId?: string | null;
};

async function openAiReply(messages: ChatMessage[], vehicleId?: string | null) {
  const key = process.env.OPENAI_API_KEY;
  if (!key) return null;

  const model = process.env.OPENAI_MODEL || "gpt-4o-mini";
  const payload = {
    model,
    temperature: 0.4,
    messages: [
      { role: "system", content: systemPromptForLlm(vehicleId) },
      ...messages
        .filter((m) => m.role === "user" || m.role === "assistant")
        .slice(-12)
        .map((m) => ({ role: m.role, content: m.content })),
    ],
  };

  const res = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${key}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`OpenAI error ${res.status}: ${detail.slice(0, 200)}`);
  }

  const data = (await res.json()) as {
    choices?: { message?: { content?: string } }[];
  };
  const content = data.choices?.[0]?.message?.content?.trim();
  return content || null;
}

export async function POST(request: NextRequest) {
  const blocked = assertSameOriginMutation(request);
  if (blocked) return blocked;

  let body: Body;
  try {
    body = (await request.json()) as Body;
  } catch {
    return Response.json({ error: "Invalid JSON" }, { status: 400 });
  }

  const messages = Array.isArray(body.messages) ? body.messages : [];
  if (!messages.length || messages.length > 40) {
    return Response.json({ error: "Send 1–40 messages" }, { status: 400 });
  }

  const cleaned: ChatMessage[] = messages
    .filter((m) => m && (m.role === "user" || m.role === "assistant"))
    .map((m) => ({
      role: m.role,
      content: String(m.content || "").slice(0, 4000),
    }));

  if (!cleaned.some((m) => m.role === "user")) {
    return Response.json({ error: "Need a user message" }, { status: 400 });
  }

  try {
    const live = await openAiReply(cleaned, body.vehicleId);
    if (live) {
      return Response.json({
        reply: live,
        mode: "live" as const,
        provider: "openai",
      });
    }
  } catch {
    // Fall through to local advisor so chat stays available.
  }

  const local = localBuildAdvisor({
    messages: cleaned,
    vehicleId: body.vehicleId,
  });

  return Response.json({
    reply: local.reply,
    mode: "local" as const,
    provider: "shopthebuild-advisor",
  });
}
