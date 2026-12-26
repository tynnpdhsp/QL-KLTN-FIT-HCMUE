import { useLocation } from "react-router";
import { Button } from "./Button";

export function BackButton({ to, children }: { to: string; children: string }) {
  const { state } = useLocation();
  return (
    <Button to={to} state={state}>
      {children}
    </Button>
  );
}
