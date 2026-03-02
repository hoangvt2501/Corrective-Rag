import { useState, useRef, useEffect, useCallback } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

const GLOBAL_CSS = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=DM+Sans:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg:#07090f; --bg2:#0d1117; --bg3:#131922;
    --border:rgba(255,255,255,.07); --border2:rgba(255,255,255,.12);
    --text:#d4dae8; --text2:#6b7a99; --text3:#3a4560;
    --accent:#4f8ef7; --accent2:#7eb8ff;
    --green:#3dd68c; --amber:#f59e0b; --red:#f87171;
    --sw:260px;
  }
  body { background:var(--bg); font-family:'DM Sans',sans-serif; color:var(--text); height:100vh; overflow:hidden; }
  ::-webkit-scrollbar { width:3px; }
  ::-webkit-scrollbar-thumb { background:rgba(255,255,255,.08); border-radius:3px; }
  textarea { font-family:'DM Sans',sans-serif; resize:none; outline:none; }
  button { font-family:'DM Sans',sans-serif; }
  .sbtn { display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:8px;border:none;background:transparent;color:var(--text2);cursor:pointer;font-size:13px;font-weight:500;transition:all .15s;width:100%;text-align:left; }
  .sbtn:hover { background:rgba(255,255,255,.05);color:var(--text); }
  .sbtn.p { background:rgba(79,142,247,.1);color:var(--accent2);border:1px solid rgba(79,142,247,.2); }
  .sbtn.p:hover { background:rgba(79,142,247,.18); }
  .ibtn { display:flex;align-items:center;justify-content:center;border:none;background:transparent;cursor:pointer;color:var(--text2);border-radius:6px;padding:5px;transition:all .15s; }
  .ibtn:hover { background:rgba(255,255,255,.06);color:var(--text); }
  @keyframes fadeUp { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
  @keyframes fadeIn { from{opacity:0} to{opacity:1} }
  @keyframes blink  { 0%,100%{opacity:.2} 50%{opacity:1} }
  @keyframes pulse  { 0%,100%{opacity:.5;transform:scale(1)} 50%{opacity:1;transform:scale(1.2)} }
  @keyframes scaleIn{ from{transform:scale(.95);opacity:0} to{transform:scale(1);opacity:1} }
  @keyframes slideIn{ from{transform:translateX(-6px);opacity:0} to{transform:translateX(0);opacity:1} }
  @media(max-width:640px){:root{--sw:100vw}}
`;

const ROUTES = {
  rag: {
    label: "RAG",
    color: "#7eb8ff",
    bg: "rgba(79,142,247,.1)",
    border: "rgba(79,142,247,.2)",
  },
  web: {
    label: "Web",
    color: "#f59e0b",
    bg: "rgba(245,158,11,.1)",
    border: "rgba(245,158,11,.2)",
  },
  direct: {
    label: "Direct",
    color: "#3dd68c",
    bg: "rgba(61,214,140,.1)",
    border: "rgba(61,214,140,.2)",
  },
};

const Ico = {
  Send: () => (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
    >
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  ),
  Up: () => (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <polyline points="16 16 12 12 8 16" />
      <line x1="12" y1="12" x2="12" y2="21" />
      <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3" />
    </svg>
  ),
  Trash: () => (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <polyline points="3 6 5 6 21 6" />
      <path d="M19 6l-1 14H6L5 6" />
      <path d="M10 11v6M14 11v6" />
    </svg>
  ),
  Globe: () => (
    <svg
      width="11"
      height="11"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <circle cx="12" cy="12" r="10" />
      <line x1="2" y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  ),
  Doc: () => (
    <svg
      width="11"
      height="11"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  ),
  Bot: () => (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <rect x="3" y="11" width="18" height="10" rx="2" />
      <circle cx="12" cy="5" r="2" />
      <path d="M12 7v4M8 15h.01M16 15h.01" />
    </svg>
  ),
  X: () => (
    <svg
      width="13"
      height="13"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
    >
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  ),
  Menu: () => (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <line x1="3" y1="6" x2="21" y2="6" />
      <line x1="3" y1="12" x2="21" y2="12" />
      <line x1="3" y1="18" x2="21" y2="18" />
    </svg>
  ),
  Chev: () => (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
    >
      <polyline points="15 18 9 12 15 6" />
    </svg>
  ),
  File: () => (
    <svg
      width="13"
      height="13"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
    </svg>
  ),
  Warn: () => (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
      <line x1="12" y1="9" x2="12" y2="13" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  ),
};

function Confirm({ message, onOk, onCancel }) {
  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,.72)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 100,
        backdropFilter: "blur(6px)",
        animation: "fadeIn .15s ease",
      }}
    >
      <div
        style={{
          background: "var(--bg2)",
          border: "1px solid var(--border2)",
          borderRadius: 14,
          padding: "24px 26px",
          width: "min(340px,90vw)",
          boxShadow: "0 32px 64px rgba(0,0,0,.6)",
          animation: "scaleIn .2s ease",
        }}
      >
        <div
          style={{
            display: "flex",
            gap: 12,
            alignItems: "flex-start",
            marginBottom: 20,
          }}
        >
          <div style={{ color: "var(--amber)", flexShrink: 0, marginTop: 1 }}>
            <Ico.Warn />
          </div>
          <p style={{ fontSize: 14, color: "var(--text)", lineHeight: 1.6 }}>
            {message}
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            onClick={onCancel}
            className="sbtn"
            style={{
              flex: 1,
              border: "1px solid var(--border2)",
              justifyContent: "center",
            }}
          >
            Huỷ
          </button>
          <button
            onClick={onOk}
            style={{
              flex: 1,
              padding: "9px",
              borderRadius: 8,
              border: "none",
              background: "rgba(248,113,113,.15)",
              color: "var(--red)",
              cursor: "pointer",
              fontSize: 13,
              fontWeight: 600,
            }}
          >
            Xác nhận
          </button>
        </div>
      </div>
    </div>
  );
}

function UploadModal({ onClose, onSuccess, sessionId }) {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [drag, setDrag] = useState(false);
  const ref = useRef();

  async function upload() {
    if (!file) return;
    setLoading(true);
    setStatus("Đang xử lý…");
    const form = new FormData();
    form.append("file", file);
    const h = {};
    if (sessionId) h["x-session-id"] = sessionId;
    try {
      const res = await fetch(`${API}/upload`, {
        method: "POST",
        headers: h,
        body: form,
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.detail);
      setStatus(`✓ ${d.chunks} chunks`);
      onSuccess(d.session_id, file.name);
      setTimeout(onClose, 1200);
    } catch (e) {
      setStatus(`✗ ${e.message}`);
      setLoading(false);
    }
  }

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,.72)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 50,
        backdropFilter: "blur(6px)",
        animation: "fadeIn .15s ease",
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "var(--bg2)",
          border: "1px solid var(--border2)",
          borderRadius: 16,
          padding: 28,
          width: "min(420px,90vw)",
          boxShadow: "0 32px 64px rgba(0,0,0,.5)",
          animation: "scaleIn .2s ease",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 20,
          }}
        >
          <div>
            <h3
              style={{
                fontSize: 17,
                fontFamily: "'Syne',sans-serif",
                fontWeight: 700,
                color: "var(--text)",
              }}
            >
              Upload tài liệu
            </h3>
            <p style={{ fontSize: 11, color: "var(--text3)", marginTop: 3 }}>
              PDF · TXT · MD · HTML
            </p>
          </div>
          <button className="ibtn" onClick={onClose}>
            <Ico.X />
          </button>
        </div>

        <div
          onClick={() => ref.current.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            const f = e.dataTransfer.files[0];
            if (f) {
              setFile(f);
              setStatus("");
            }
          }}
          style={{
            border: `2px dashed ${drag ? "var(--accent)" : "rgba(255,255,255,.1)"}`,
            borderRadius: 12,
            padding: "30px 20px",
            textAlign: "center",
            cursor: "pointer",
            transition: "all .2s",
            background: drag
              ? "rgba(79,142,247,.06)"
              : file
                ? "rgba(61,214,140,.04)"
                : "transparent",
          }}
        >
          <input
            ref={ref}
            type="file"
            accept=".pdf,.txt,.md,.html,.htm"
            style={{ display: "none" }}
            onChange={(e) => {
              setFile(e.target.files[0]);
              setStatus("");
            }}
          />
          <div style={{ fontSize: 28, marginBottom: 10 }}>
            {file ? "📄" : drag ? "📂" : "⬆️"}
          </div>
          <p
            style={{
              fontSize: 13,
              color: file ? "var(--green)" : "var(--text2)",
              fontWeight: 500,
            }}
          >
            {file ? file.name : "Kéo thả hoặc click để chọn"}
          </p>
          {file && (
            <p style={{ fontSize: 11, color: "var(--text3)", marginTop: 4 }}>
              {(file.size / 1024).toFixed(1)} KB
            </p>
          )}
        </div>

        {status && (
          <div
            style={{
              marginTop: 12,
              padding: "8px 12px",
              borderRadius: 8,
              fontSize: 13,
              textAlign: "center",
              background: status.startsWith("✓")
                ? "rgba(61,214,140,.08)"
                : "rgba(248,113,113,.08)",
              border: `1px solid ${status.startsWith("✓") ? "rgba(61,214,140,.2)" : "rgba(248,113,113,.2)"}`,
              color: status.startsWith("✓") ? "var(--green)" : "var(--red)",
            }}
          >
            {status}
          </div>
        )}

        <div style={{ display: "flex", gap: 10, marginTop: 20 }}>
          <button
            onClick={onClose}
            className="sbtn"
            style={{
              flex: 1,
              border: "1px solid var(--border2)",
              justifyContent: "center",
            }}
          >
            Đóng
          </button>
          <button
            onClick={upload}
            disabled={!file || loading}
            style={{
              flex: 1,
              padding: "10px",
              borderRadius: 8,
              border: "none",
              background:
                file && !loading ? "var(--accent)" : "rgba(255,255,255,.05)",
              color: file && !loading ? "#fff" : "var(--text3)",
              cursor: file && !loading ? "pointer" : "not-allowed",
              fontSize: 13,
              fontWeight: 600,
              opacity: loading ? 0.7 : 1,
            }}
          >
            {loading ? "Đang xử lý…" : "Upload"}
          </button>
        </div>
      </div>
    </div>
  );
}

function SourceBadge({ src }) {
  const web = src?.startsWith("http");
  const label = web
    ? src.replace(/^https?:\/\//, "").slice(0, 45) + "…"
    : src.split(/[/\\]/).pop();
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 4,
        background: web ? "rgba(245,158,11,.08)" : "rgba(79,142,247,.08)",
        color: web ? "var(--amber)" : "var(--accent2)",
        border: `1px solid ${web ? "rgba(245,158,11,.18)" : "rgba(79,142,247,.18)"}`,
        borderRadius: 5,
        padding: "2px 8px",
        fontSize: 11,
        fontFamily: "'JetBrains Mono',monospace",
      }}
    >
      {web ? <Ico.Globe /> : <Ico.Doc />} {label}
    </span>
  );
}

function Message({ msg }) {
  const isUser = msg.role === "user";
  const route = ROUTES[msg.route];
  return (
    <div
      style={{
        display: "flex",
        flexDirection: isUser ? "row-reverse" : "row",
        gap: 10,
        alignItems: "flex-start",
        marginBottom: 22,
        animation: "fadeUp .25s ease",
      }}
    >
      {!isUser && (
        <div
          style={{
            width: 30,
            height: 30,
            borderRadius: 8,
            flexShrink: 0,
            background: "linear-gradient(135deg,#0d2040,#1a3a6e)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "var(--accent2)",
            border: "1px solid rgba(79,142,247,.2)",
          }}
        >
          <Ico.Bot />
        </div>
      )}
      <div
        style={{
          maxWidth: "min(72%,640px)",
          display: "flex",
          flexDirection: "column",
          gap: 6,
          alignItems: isUser ? "flex-end" : "flex-start",
        }}
      >
        <div
          style={{
            background: isUser
              ? "linear-gradient(135deg,#1e3a6e,#152d57)"
              : "rgba(255,255,255,.03)",
            border: isUser
              ? "1px solid rgba(79,142,247,.15)"
              : "1px solid var(--border)",
            borderRadius: isUser ? "14px 14px 3px 14px" : "3px 14px 14px 14px",
            padding: "11px 15px",
            fontSize: 14,
            lineHeight: 1.72,
            color: isUser ? "#c8d8f0" : "var(--text)",
            whiteSpace: "pre-wrap",
            wordBreak: "break-word",
          }}
        >
          {msg.content}
        </div>
        {route && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 6,
              flexWrap: "wrap",
            }}
          >
            <span
              style={{
                fontSize: 10,
                fontWeight: 700,
                letterSpacing: ".8px",
                textTransform: "uppercase",
                fontFamily: "'JetBrains Mono',monospace",
                padding: "2px 7px",
                borderRadius: 4,
                color: route.color,
                background: route.bg,
                border: `1px solid ${route.border}`,
              }}
            >
              {route.label}
            </span>
            {msg.used_web_search && (
              <span
                style={{
                  fontSize: 11,
                  color: "var(--amber)",
                  display: "flex",
                  alignItems: "center",
                  gap: 3,
                }}
              >
                <Ico.Globe /> Web search
              </span>
            )}
          </div>
        )}
        {msg.sources?.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {msg.sources.map((s, i) => (
              <SourceBadge key={i} src={s} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function Sidebar({
  collapsed,
  onToggle,
  messages,
  docName,
  onUpload,
  onClearHistory,
  onClearDoc,
}) {
  return (
    <div
      style={{
        width: collapsed ? 52 : "var(--sw)",
        minWidth: collapsed ? 52 : "var(--sw)",
        background: "var(--bg2)",
        borderRight: "1px solid var(--border)",
        display: "flex",
        flexDirection: "column",
        transition: "width .25s ease,min-width .25s ease",
        overflow: "hidden",
        flexShrink: 0,
      }}
    >
      {/* Logo */}
      <div
        style={{
          padding: collapsed ? "16px 11px" : "16px",
          borderBottom: "1px solid var(--border)",
          display: "flex",
          alignItems: "center",
          justifyContent: collapsed ? "center" : "space-between",
          gap: 8,
        }}
      >
        {!collapsed && (
          <div style={{ animation: "slideIn .2s ease" }}>
            <h1
              style={{
                fontFamily: "'Syne',sans-serif",
                fontSize: 17,
                fontWeight: 800,
                color: "var(--text)",
                letterSpacing: "-.3px",
                whiteSpace: "nowrap",
              }}
            >
              RAG Studio
            </h1>
            <p
              style={{
                fontSize: 10,
                color: "var(--text3)",
                marginTop: 2,
                letterSpacing: ".5px",
                textTransform: "uppercase",
              }}
            >
              Corrective Retrieval
            </p>
          </div>
        )}
        <button
          className="ibtn"
          onClick={onToggle}
          title={collapsed ? "Mở rộng" : "Thu nhỏ"}
        >
          {collapsed ? <Ico.Menu /> : <Ico.Chev />}
        </button>
      </div>

      {/* Actions */}
      <div
        style={{
          padding: collapsed ? "10px 8px" : "10px",
          display: "flex",
          flexDirection: "column",
          gap: 4,
        }}
      >
        <button
          className="sbtn p"
          onClick={onUpload}
          title="Upload tài liệu"
          style={{
            justifyContent: collapsed ? "center" : "flex-start",
            padding: collapsed ? "9px" : "9px 12px",
          }}
        >
          <Ico.Up />
          {!collapsed && (
            <span style={{ animation: "slideIn .2s ease" }}>
              Upload tài liệu
            </span>
          )}
        </button>
        <button
          className="sbtn"
          onClick={onClearHistory}
          title="Xóa lịch sử"
          style={{
            justifyContent: collapsed ? "center" : "flex-start",
            padding: collapsed ? "9px" : "9px 12px",
          }}
        >
          <Ico.Trash />
          {!collapsed && (
            <span style={{ animation: "slideIn .2s ease" }}>Xóa lịch sử</span>
          )}
        </button>
      </div>

      {/* Doc status */}
      {!collapsed && docName && (
        <div
          style={{
            margin: "2px 10px",
            padding: "8px 11px",
            background: "rgba(61,214,140,.06)",
            border: "1px solid rgba(61,214,140,.15)",
            borderRadius: 8,
            display: "flex",
            alignItems: "center",
            gap: 8,
            animation: "fadeIn .2s ease",
          }}
        >
          <div style={{ color: "var(--green)", flexShrink: 0 }}>
            <Ico.File />
          </div>
          <span
            style={{
              flex: 1,
              fontSize: 12,
              color: "var(--green)",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {docName}
          </span>
          <button className="ibtn" onClick={onClearDoc} style={{ padding: 2 }}>
            <Ico.X />
          </button>
        </div>
      )}

      {/* Stats */}
      {!collapsed && (
        <div
          style={{
            marginTop: "auto",
            padding: "14px 16px",
            borderTop: "1px solid var(--border)",
            animation: "fadeIn .2s ease",
          }}
        >
          <p
            style={{
              fontSize: 10,
              color: "var(--text3)",
              marginBottom: 10,
              textTransform: "uppercase",
              letterSpacing: ".6px",
            }}
          >
            Thống kê
          </p>
          {Object.entries(ROUTES).map(([k, r]) => {
            const n = messages.filter((m) => m.route === k).length;
            return (
              <div
                key={k}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginBottom: 7,
                }}
              >
                <span
                  style={{
                    fontSize: 10,
                    fontWeight: 700,
                    letterSpacing: ".6px",
                    textTransform: "uppercase",
                    fontFamily: "'JetBrains Mono',monospace",
                    padding: "2px 7px",
                    borderRadius: 4,
                    color: r.color,
                    background: r.bg,
                    border: `1px solid ${r.border}`,
                  }}
                >
                  {r.label}
                </span>
                <span
                  style={{
                    fontSize: 15,
                    color: "var(--text)",
                    fontWeight: 600,
                  }}
                >
                  {n}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [collapsed, setCollapsed] = useState(false);
  const [sessionId, setSessionId] = useState(
    () => localStorage.getItem("rs") || null,
  );
  const [docName, setDocName] = useState(
    () => localStorage.getItem("rd") || null,
  );
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Xin chào! Tôi là RAG Assistant.\n\n• Upload tài liệu → hỏi đáp về nội dung\n• Hoặc hỏi tự do — tôi tìm web nếu cần",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [confirm, setConfirm] = useState(null);
  const bottomRef = useRef();
  const taRef = useRef();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    const mq = window.matchMedia("(max-width:640px)");
    if (mq.matches) setCollapsed(true);
    const h = (e) => {
      if (e.matches) setCollapsed(true);
    };
    mq.addEventListener("change", h);
    return () => mq.removeEventListener("change", h);
  }, []);

  function ask(msg, cb) {
    setConfirm({ msg, cb });
  }

  const handleUploadSuccess = useCallback((sid, name) => {
    setSessionId(sid);
    setDocName(name);
    localStorage.setItem("rs", sid);
    localStorage.setItem("rd", name);
    setMessages((p) => [
      ...p,
      {
        role: "assistant",
        content: `✓ Đã tải lên "${name}". Hỏi gì về tài liệu này đi!`,
      },
    ]);
  }, []);

  const handleClearDoc = useCallback(() => {
    ask("Xóa tài liệu hiện tại?", async () => {
      if (sessionId) {
        try {
          await fetch(`${API}/session`, {
            method: "DELETE",
            headers: { "x-session-id": sessionId },
          });
        } catch (_) {}
      }
      setSessionId(null);
      setDocName(null);
      localStorage.removeItem("rs");
      localStorage.removeItem("rd");
      setMessages((p) => [
        ...p,
        { role: "assistant", content: "Đã xóa tài liệu." },
      ]);
    });
  }, [sessionId]);

  const handleClearHistory = useCallback(() => {
    ask("Xóa toàn bộ lịch sử hội thoại?", async () => {
      const h = {};
      if (sessionId) h["x-session-id"] = sessionId;
      await fetch(`${API}/clear`, { method: "POST", headers: h });
      setMessages([
        { role: "assistant", content: "Đã xóa lịch sử. Hãy đặt câu hỏi mới." },
      ]);
    });
  }, [sessionId]);

  async function sendMessage() {
    const q = input.trim();
    if (!q || loading) return;
    setInput("");
    if (taRef.current) taRef.current.style.height = "auto";
    setMessages((p) => [...p, { role: "user", content: q }]);
    setLoading(true);
    try {
      const h = { "Content-Type": "application/json" };
      if (sessionId) h["x-session-id"] = sessionId;
      const res = await fetch(`${API}/query`, {
        method: "POST",
        headers: h,
        body: JSON.stringify({ query: q }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.detail);
      setMessages((p) => [
        ...p,
        {
          role: "assistant",
          content: d.answer,
          sources: d.sources,
          used_web_search: d.used_web_search,
          route: d.route,
        },
      ]);
    } catch (e) {
      setMessages((p) => [
        ...p,
        { role: "assistant", content: `Lỗi: ${e.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <style>{GLOBAL_CSS}</style>
      <div style={{ display: "flex", height: "100vh" }}>
        <Sidebar
          collapsed={collapsed}
          onToggle={() => setCollapsed((v) => !v)}
          messages={messages}
          docName={docName}
          onUpload={() => setShowUpload(true)}
          onClearHistory={handleClearHistory}
          onClearDoc={handleClearDoc}
        />

        <div
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            minWidth: 0,
          }}
        >
          {/* Header */}
          <div
            style={{
              padding: "13px 22px",
              borderBottom: "1px solid var(--border)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              background: "rgba(255,255,255,.01)",
              flexShrink: 0,
            }}
          >
            <div>
              <h2
                style={{
                  fontSize: 14,
                  fontWeight: 600,
                  color: "var(--text)",
                  fontFamily: "'Syne',sans-serif",
                }}
              >
                Chat
              </h2>
              <p style={{ fontSize: 11, color: "var(--text3)", marginTop: 2 }}>
                {docName ? `📄 ${docName}` : "Hỏi tự do hoặc upload tài liệu"}
              </p>
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 5,
                fontSize: 11,
                color: "var(--green)",
              }}
            >
              <div
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: "50%",
                  background: "var(--green)",
                  animation: "pulse 2.5s ease infinite",
                }}
              />
              Online
            </div>
          </div>

          {/* Messages */}
          <div style={{ flex: 1, overflowY: "auto", padding: "22px 22px 8px" }}>
            {messages.map((m, i) => (
              <Message key={i} msg={m} />
            ))}
            {loading && (
              <div
                style={{
                  display: "flex",
                  gap: 10,
                  alignItems: "flex-start",
                  marginBottom: 22,
                  animation: "fadeUp .2s ease",
                }}
              >
                <div
                  style={{
                    width: 30,
                    height: 30,
                    borderRadius: 8,
                    flexShrink: 0,
                    background: "linear-gradient(135deg,#0d2040,#1a3a6e)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    color: "var(--accent2)",
                    border: "1px solid rgba(79,142,247,.2)",
                  }}
                >
                  <Ico.Bot />
                </div>
                <div
                  style={{
                    padding: "12px 16px",
                    background: "rgba(255,255,255,.03)",
                    border: "1px solid var(--border)",
                    borderRadius: "3px 14px 14px 14px",
                    display: "flex",
                    gap: 4,
                    alignItems: "center",
                  }}
                >
                  {[0, 1, 2].map((i) => (
                    <div
                      key={i}
                      style={{
                        width: 5,
                        height: 5,
                        borderRadius: "50%",
                        background: "var(--text3)",
                        animation: `blink 1.3s ${i * 0.22}s ease infinite`,
                      }}
                    />
                  ))}
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <div
            style={{
              padding: "12px 22px 16px",
              borderTop: "1px solid var(--border)",
              flexShrink: 0,
            }}
          >
            <div
              style={{
                display: "flex",
                gap: 10,
                alignItems: "flex-end",
                background: "var(--bg3)",
                border: "1px solid var(--border2)",
                borderRadius: 12,
                padding: "10px 10px 10px 16px",
                transition: "border-color .2s",
              }}
              onFocusCapture={(e) =>
                (e.currentTarget.style.borderColor = "rgba(79,142,247,.35)")
              }
              onBlurCapture={(e) =>
                (e.currentTarget.style.borderColor = "var(--border2)")
              }
            >
              <textarea
                ref={taRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage();
                  }
                }}
                onInput={(e) => {
                  e.target.style.height = "auto";
                  e.target.style.height =
                    Math.min(e.target.scrollHeight, 130) + "px";
                }}
                placeholder="Nhập câu hỏi… (Enter gửi · Shift+Enter xuống dòng)"
                rows={1}
                style={{
                  flex: 1,
                  background: "transparent",
                  border: "none",
                  color: "var(--text)",
                  fontSize: 14,
                  lineHeight: 1.65,
                  maxHeight: 130,
                  minHeight: 22,
                }}
              />
              <button
                onClick={sendMessage}
                disabled={!input.trim() || loading}
                style={{
                  width: 34,
                  height: 34,
                  borderRadius: 8,
                  border: "none",
                  flexShrink: 0,
                  background:
                    input.trim() && !loading
                      ? "var(--accent)"
                      : "rgba(255,255,255,.05)",
                  color: input.trim() && !loading ? "#fff" : "var(--text3)",
                  cursor: input.trim() && !loading ? "pointer" : "not-allowed",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  transition: "all .2s",
                  boxShadow:
                    input.trim() && !loading
                      ? "0 2px 12px rgba(79,142,247,.3)"
                      : "none",
                }}
              >
                <Ico.Send />
              </button>
            </div>
            <p
              style={{
                fontSize: 10,
                color: "var(--text3)",
                textAlign: "center",
                marginTop: 7,
                letterSpacing: ".3px",
              }}
            >
              Powered by Corrective RAG · Gemini
            </p>
          </div>
        </div>
      </div>

      {showUpload && (
        <UploadModal
          onClose={() => setShowUpload(false)}
          onSuccess={handleUploadSuccess}
          sessionId={sessionId}
        />
      )}
      {confirm && (
        <Confirm
          message={confirm.msg}
          onOk={() => {
            confirm.cb();
            setConfirm(null);
          }}
          onCancel={() => setConfirm(null)}
        />
      )}
    </>
  );
}
