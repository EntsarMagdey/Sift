import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { getStats, reloadCollection } from "../services/searchService.js";

const StatsContext = createContext(null);

/** The server's state and figures. Keeps asking while the server is loading or unreachable. */
export function StatsProvider({ children }) {
  const [stats, setStats] = useState(null);
  const [unreachable, setUnreachable] = useState(false);
  const [round, setRound] = useState(0);
  const refresh = useCallback(() => setRound((count) => count + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function ask() {
      let wait = 3000;
      try {
        const answer = await getStats(controller.signal);
        setStats(answer);
        setUnreachable(false);
        wait = answer.state === "loading" ? 700 : 0;
      } catch {
        if (controller.signal.aborted) return;
        setUnreachable(true);
      }
      if (wait && !controller.signal.aborted) timer = setTimeout(ask, wait);
    }
    void ask();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [round]);

  const reload = useCallback(async () => {
    await reloadCollection().catch(() => undefined); // an unreachable server shows up in the next round
    refresh();
  }, [refresh]);

  const value = useMemo(() => {
    const stopWords = new Set(stats?.stop_words);
    return { stats, stopWords, unreachable, refresh, reload };
  }, [stats, unreachable, refresh, reload]);
  return <StatsContext value={value}>{children}</StatsContext>;
}

export const useStats = () => useContext(StatsContext);
