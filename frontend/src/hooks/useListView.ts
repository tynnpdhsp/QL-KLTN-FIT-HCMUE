import { useState } from "react";
import { useLocation, useNavigate } from "react-router";

export function useListView<T extends { page: number }>(path: string, start: T) {
  const navigate = useNavigate();
  const { state } = useLocation();
  const [view, setView] = useState<T>({ ...start, ...(state as Partial<T> | null) });

  function show(part: Partial<T>) {
    setView((current) => ({ ...current, page: 1, ...part }));
  }

  function open(id: number) {
    void navigate(path, { replace: true, state: view });
    void navigate(`${path}/${id}`, { state: view });
  }

  return { view, show, open };
}
