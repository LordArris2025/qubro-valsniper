import { useEffect, useState } from "react";

export type Async<T> = { status: "loading" } | { status: "error"; message: string } | { status: "ok"; data: T };

/** Run an async loader when `key` changes; stale answers are dropped. A null key means idle. */
export function useAsync<T>(load: (() => Promise<T>) | null, key: string): Async<T> {
  const [state, setState] = useState<Async<T>>({ status: "loading" });
  useEffect(() => {
    if (!load) return;
    let live = true;
    setState({ status: "loading" });
    load().then(
      (data) => live && setState({ status: "ok", data }),
      (e: unknown) => live && setState({ status: "error", message: e instanceof Error ? e.message : String(e) }),
    );
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state;
}
