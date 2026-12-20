import { useEffect, useMemo, useState } from "react";
import type { ChartPack } from "../kp/chart";
import { answerOffline } from "./offlineQa";

const KEY_STORAGE = "astrogen.openai.key";
const MODEL_STORAGE = "astrogen.openai.model";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

interface Props {
  pack: ChartPack | null;
  open: boolean;
  onToggle: () => void;
}

export function ChatDrawer({ pack, open, onToggle }: Props) {
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "assistant",
      content:
        "Ask in plain language — for example, “What is the running dasha?” or “How does the chart look for marriage?” Answers stay with this chart. An OpenAI key is optional.",
    },
  ]);
  const [input, setInput] = useState("");
  const [apiKey, setApiKey] = useState(() => localStorage.getItem(KEY_STORAGE) || "");
  const [model, setModel] = useState(
    () => localStorage.getItem(MODEL_STORAGE) || "gpt-4o-mini",
  );
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    localStorage.setItem(KEY_STORAGE, apiKey);
  }, [apiKey]);
  useEffect(() => {
    localStorage.setItem(MODEL_STORAGE, model);
  }, [model]);

  const grounded = useMemo(() => {
    if (!pack) return "";
    return JSON.stringify(
      {
        birth: pack.birth,
        dasha: { md: pack.dasha.md, ad: pack.dasha.ad, pd: pack.dasha.pd },
        significators: pack.significators,
        cuspalSublords: pack.cuspalSublords,
        rulingPlanets: pack.rulingPlanets,
        promise: pack.promise,
        planets: Object.fromEntries(
          Object.entries(pack.planets).map(([k, v]) => [
            k,
            {
              sign: v.sign,
              nakshatra: v.nakshatra,
              starLord: v.starLord,
              subLord: v.subLord,
              house: v.house,
            },
          ]),
        ),
      },
      null,
      2,
    );
  }, [pack]);

  async function send() {
    const q = input.trim();
    if (!q || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: q }]);
    setBusy(true);
    try {
      if (!apiKey.trim()) {
        const reply = answerOffline(q, pack);
        setMessages((m) => [...m, { role: "assistant", content: reply }]);
        return;
      }
      if (!pack) {
        setMessages((m) => [
          ...m,
          {
            role: "assistant",
            content: "Generate a chart first so I can ground the answer in KP evidence.",
          },
        ]);
        return;
      }
      const res = await fetch("https://api.openai.com/v1/chat/completions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiKey.trim()}`,
        },
        body: JSON.stringify({
          model,
          temperature: 0.5,
          max_tokens: 900,
          messages: [
            {
              role: "system",
              content:
                "You are AstroGen, a KP Vedic astrology assistant. Use ONLY the supplied KP pack JSON as evidence. Cite houses, CSL, significators, and dasha. No medical/legal/financial guarantees. Prefer bullets.",
            },
            {
              role: "user",
              content: `KP PACK JSON:\n${grounded}\n\nQUESTION:\n${q}`,
            },
          ],
        }),
      });
      if (!res.ok) {
        const err = await res.text();
        throw new Error(err.slice(0, 240) || res.statusText);
      }
      const data = await res.json();
      const reply =
        data.choices?.[0]?.message?.content?.trim() ||
        "No response from the model.";
      setMessages((m) => [...m, { role: "assistant", content: reply }]);
    } catch (e) {
      const offline = answerOffline(q, pack);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: `OpenAI call failed (${e instanceof Error ? e.message : "error"}). Offline answer:\n\n${offline}`,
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
        className={`chat-fab ${open ? "open" : ""}`}
        onClick={onToggle}
        aria-expanded={open}
      >
        {open ? "Close" : "Ask about this chart"}
      </button>
      <aside className={`chat-drawer ${open ? "open" : ""}`} aria-hidden={!open}>
        <header className="chat-head">
          <div>
            <h2>Consultation notes</h2>
            <p>
              {pack
                ? `${pack.birth.name} · running ${pack.dasha.md.lord} / ${pack.dasha.ad.lord} / ${pack.dasha.pd.lord}`
                : "Prepare a birth chart first"}
            </p>
          </div>
          <button type="button" className="ghost" onClick={onToggle}>
            Collapse
          </button>
        </header>

        <div className="chat-settings">
          <label>
            Optional OpenAI key (stays on this device)
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Leave blank to use the built-in answers"
              autoComplete="off"
            />
          </label>
          <label>
            Model
            <select value={model} onChange={(e) => setModel(e.target.value)}>
              <option value="gpt-4o-mini">gpt-4o-mini</option>
              <option value="gpt-4o">gpt-4o</option>
              <option value="gpt-4.1-mini">gpt-4.1-mini</option>
            </select>
          </label>
        </div>

        <div className="chat-log">
          {messages.map((m, i) => (
            <div key={i} className={`bubble ${m.role}`}>
              {m.content.split("\n").map((line, j) => (
                <p key={j}>
                  {line.split(/(\*\*[^*]+\*\*)/g).map((part, k) =>
                    part.startsWith("**") && part.endsWith("**") ? (
                      <strong key={k}>{part.slice(2, -2)}</strong>
                    ) : (
                      <span key={k}>{part}</span>
                    ),
                  )}
                </p>
              ))}
            </div>
          ))}
        </div>

        <form
          className="chat-input"
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about dasha, career, marriage…"
            disabled={busy}
          />
          <button type="submit" disabled={busy || !input.trim()}>
            {busy ? "…" : "Send"}
          </button>
        </form>
      </aside>
    </>
  );
}
