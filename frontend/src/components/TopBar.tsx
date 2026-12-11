import type { Status } from "../api";

function Logo() {
  // The Qubro ValSniper mark (docs/brand/logo-mark-small.svg): scope ring, crosshair, aim line.
  return (
    <svg width="30" height="30" viewBox="0 0 128 128" aria-hidden="true">
      <circle cx="60" cy="60" r="42" fill="none" stroke="#2fd6c3" strokeWidth="12" />
      <path d="M60 14v30M60 76v30M14 60h30M76 60h30" stroke="#e6edf3" strokeWidth="7" strokeLinecap="round" />
      <path d="M78 78L116 116" stroke="#f5b942" strokeWidth="15" strokeLinecap="round" />
    </svg>
  );
}

export function TopBar({ status }: { status: Status | null }) {
  const demo = status?.mode === "fixtures";
  return (
    <header className="topbar">
      <div className="brand">
        <Logo />
        <span>Qubro ValSniper</span>
        <small>Operator tendency dossier</small>
      </div>
      <div className="spacer" />
      {status && (
        <>
          <span className={`pill ${demo ? "demo" : "live"}`} title={status.note} data-testid="mode-badge">
            <span className="dot" />
            {demo ? "OFFLINE DEMO" : "LIVE DATA"}
          </span>
          <span className="pill ai" title="How the written brief is produced">
            AI: {status.llm}
          </span>
        </>
      )}
    </header>
  );
}
