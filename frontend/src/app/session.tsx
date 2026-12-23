import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { useLocation } from "react-router";
import { toast } from "../components/feedback";
import type { Me } from "../model/user";
import { ApiError, get, onChanged, onExpired, post } from "../services/api";

interface Session {
  me: Me | null | undefined;
  error: string | undefined;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const SessionContext = createContext<Session | null>(null);

function isSame(current: Me | undefined, next: Me): boolean {
  return JSON.stringify(current) === JSON.stringify(next);
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>();
  const [error, setError] = useState<string>();
  const signedIn = useRef(false);
  const { pathname } = useLocation();

  useEffect(() => {
    signedIn.current = Boolean(me);
  }, [me]);

  const refresh = useCallback(() => {
    get<Me>("auth/me")
      .then((next) => setMe((current) => (current === null || isSame(current, next) ? current : next)))
      .catch((reason: ApiError) => {
        if (reason.status === 401) {
          setMe(null);
        } else if (!signedIn.current) {
          setError(reason.message);
        }
      });
  }, []);

  useEffect(refresh, [pathname]);
  useEffect(() => onChanged(refresh), []);

  useEffect(
    () =>
      onExpired(() => {
        if (signedIn.current) {
          signedIn.current = false;
          toast.error("Phiên đăng nhập đã hết. Hãy đăng nhập lại.");
        }
        setMe(null);
      }),
    [],
  );

  const login = useCallback(async (email: string, password: string) => {
    setMe(await post<Me>("auth/login", { email, password }));
  }, []);
  const logout = useCallback(async () => {
    await post<void>("auth/logout");
    setMe(null);
  }, []);

  const session = useMemo(() => ({ me, error, login, logout }), [me, error, login, logout]);
  return <SessionContext value={session}>{children}</SessionContext>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) {
    throw new Error("Thiếu SessionProvider");
  }
  return session;
}

export function useMe(): Me {
  const { me } = useSession();
  if (!me) {
    throw new Error("Chưa đăng nhập");
  }
  return me;
}
