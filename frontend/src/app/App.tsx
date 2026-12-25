import { lazy, Suspense, useEffect } from "react";
import { matchPath, Navigate, Route, Routes, useLocation } from "react-router";
import { LoadError } from "../components/LoadError";
import { AppLayout } from "../layout/AppLayout";
import { ForgotPassword } from "../pages/ForgotPassword";
import { Login } from "../pages/Login";
import { PhoneSign } from "../pages/PhoneSign";
import { SetPassword } from "../pages/SetPassword";
import { pagesFor } from "./routes";
import { useSession } from "./session";

const APP = "Quản lý khóa luận tốt nghiệp";
const Showcase = import.meta.env.DEV ? lazy(() => import("../pages/Showcase")) : null;

export function App() {
  const { me, error } = useSession();
  const { pathname } = useLocation();
  const pages = me ? pagesFor(me) : [];
  const active = pages.findLast((page) => pathname === page.path || pathname.startsWith(`${page.path}/`));

  useEffect(() => {
    document.title = me && active && active.path !== "/" ? `${active.label} | ${APP}` : APP;
    window.scrollTo(0, 0);
  }, [me, active, pathname]);

  const signing = matchPath("/sign/:code", pathname);
  if (signing?.params.code) {
    return <PhoneSign code={signing.params.code} />;
  }
  if (pathname === "/set-password") {
    return <SetPassword />;
  }
  if (error) {
    return <LoadError message={error} onRetry={() => location.reload()} />;
  }
  if (me === undefined) {
    return null;
  }
  if (me === null) {
    return pathname === "/forgot-password" ? <ForgotPassword /> : <Login />;
  }
  return (
    <AppLayout pages={pages.filter((page) => !page.unlisted)} active={active?.path}>
      <Suspense>
        <Routes>
          {pages.map((page) => (
            <Route key={page.path} path={page.path} element={page.element} />
          ))}
          {pages.map((page) => page.detail && <Route key={page.path} path={`${page.path}/:id`} element={page.detail} />)}
          {Showcase && <Route path="/components" element={<Showcase />} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </AppLayout>
  );
}
