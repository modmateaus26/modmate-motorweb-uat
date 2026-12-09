"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { MessageCircle, Send, X, Wrench } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useBuild } from "@/components/build-provider";
import { getVehicleById } from "@/lib/data/vehicles";
import { cn } from "@/lib/utils";

type Msg = { id: string; role: "user" | "assistant"; content: string };

const starters = [
  "Help me plan a custom Stage 1 daily build",
  "Which OEM parts should I refresh first?",
  "I have a $5k budget — what order should I build?",
  "Brakes and tyres before a tune — what exactly?",
];

function renderContent(text: string) {
  return text.split("\n").map((line, i) => {
    if (!line) {
      return <div key={`sp-${i}`} className="h-2" />;
    }
    const parts = line.split(/(\*\*.+?\*\*)/g);
    return (
      <p key={`${i}-${line.slice(0, 12)}`} className="text-sm leading-relaxed">
        {parts.map((part, j) => {
          if (part.startsWith("**") && part.endsWith("**")) {
            return <strong key={j}>{part.slice(2, -2)}</strong>;
          }
          return <span key={j}>{part}</span>;
        })}
      </p>
    );
  });
}

export function LiveChat() {
  const { vehicleId } = useBuild();
  const vehicle = vehicleId ? getVehicleById(vehicleId) : undefined;
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<"local" | "live" | null>(null);
  const [messages, setMessages] = useState<Msg[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "G'day — live project chat for custom builds. Tell me your car and goals (daily, tow, track, or full project) and I'll map OEM refreshes plus upgrades in a sensible order.",
    },
  ]);
  const bottomRef = useRef<HTMLDivElement>(null);

  const vehicleLabel = useMemo(() => {
    if (!vehicle) return "No car selected";
    return `${vehicle.make} ${vehicle.model} ${vehicle.generation}`;
  }, [vehicle]);

  useEffect(() => {
    if (open) bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open, busy]);

  async function send(text: string) {
    const content = text.trim();
    if (!content || busy) return;
    const userMsg: Msg = {
      id: `u-${Date.now()}`,
      role: "user",
      content,
    };
    const next = [...messages, userMsg];
    setMessages(next);
    setInput("");
    setBusy(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          vehicleId: vehicleId ?? null,
          messages: next.map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      const data = (await res.json()) as {
        reply?: string;
        mode?: "local" | "live";
        error?: string;
      };
      if (!res.ok) throw new Error(data.error || "Chat failed");
      setMode(data.mode ?? "local");
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: data.reply || "No reply — try again.",
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          content:
            "Chat hit a snag. Try again in a moment, or email hello@shopthebuild.com.au.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className={cn(
          "fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-[3px] bg-lime px-4 py-3 font-bold text-ink shadow-[0_12px_40px_rgba(198,255,0,0.35)] transition-transform hover:scale-[1.02] hover:bg-lime-deep",
          open && "pointer-events-none opacity-0"
        )}
      >
        <MessageCircle className="size-5" />
        <span className="text-sm uppercase tracking-[0.06em]">Build advice chat</span>
      </button>

      {open && (
        <div className="fixed inset-x-3 bottom-3 z-50 mx-auto flex h-[min(640px,85vh)] w-auto max-w-md flex-col overflow-hidden rounded-[3px] border border-border bg-ink shadow-2xl sm:inset-x-auto sm:right-5 sm:bottom-5 sm:w-full">
          <div className="flex items-start justify-between gap-3 border-b border-border bg-panel px-4 py-3">
            <div>
              <p className="flex items-center gap-2 font-display text-lg text-white">
                <Wrench className="size-4 text-lime" />
                Project advisor
              </p>
              <p className="mt-1 text-xs text-silver/80">
                {vehicleLabel}
                {mode ? ` · ${mode === "live" ? "Live AI" : "Catalogue advisor"}` : ""}
              </p>
            </div>
            <button
              type="button"
              aria-label="Close chat"
              onClick={() => setOpen(false)}
              className="rounded-[3px] border border-border p-1.5 text-silver hover:text-lime"
            >
              <X className="size-4" />
            </button>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
            {messages.map((m) => (
              <div
                key={m.id}
                className={cn(
                  "max-w-[92%] rounded-[3px] px-3 py-2",
                  m.role === "user"
                    ? "ml-auto bg-lime text-ink"
                    : "mr-auto border border-border bg-panel text-silver"
                )}
              >
                {m.role === "assistant" ? renderContent(m.content) : (
                  <p className="text-sm font-medium leading-relaxed">{m.content}</p>
                )}
              </div>
            ))}
            {busy && (
              <p className="text-xs font-bold uppercase tracking-[0.08em] text-lime">
                Advisor typing…
              </p>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="border-t border-border bg-panel px-3 py-2">
            <div className="mb-2 flex gap-2 overflow-x-auto pb-1">
              {starters.map((s) => (
                <button
                  key={s}
                  type="button"
                  disabled={busy}
                  onClick={() => send(s)}
                  className="shrink-0 rounded-[3px] border border-border bg-ink px-2.5 py-1.5 text-[0.7rem] font-semibold text-silver hover:border-lime/40 hover:text-lime"
                >
                  {s}
                </button>
              ))}
            </div>
            <form
              className="flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                void send(input);
              }}
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about OEM parts or a custom build…"
                className="h-11 flex-1 rounded-[3px] border border-border bg-ink px-3 text-sm text-white outline-none ring-lime focus:ring-2"
              />
              <Button
                type="submit"
                disabled={busy || !input.trim()}
                className="h-11 rounded-[3px] bg-orange px-3 text-white hover:bg-orange/90"
              >
                <Send className="size-4" />
              </Button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
