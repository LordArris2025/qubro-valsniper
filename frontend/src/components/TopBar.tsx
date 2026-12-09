import type { Status } from "../api";

function Logo() {
  return (
    <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="16" cy="16" r="10.5" fill="none" stroke="#2dd4bf" strokeWidth="2.4" />
      <circle cx="16" cy="16" r="2.6" fill="#2dd4bf" />
      <path d="M16 2.5v7M16 22.5v7M2.5 16h7M22.5 16h7" stroke="#2dd4bf" strokeWidth="2.4" strokeLinecap="round" />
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
