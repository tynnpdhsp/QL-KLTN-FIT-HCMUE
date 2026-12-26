import { useEffect } from "react";

let locks = 0;

function lock() {
  const { documentElement: page, body } = document;
  if (locks === 0) {
    body.style.paddingRight = `${window.innerWidth - page.clientWidth}px`;
    page.style.overflow = "hidden";
  }
  locks += 1;
}

function unlock() {
  locks -= 1;
  if (locks === 0) {
    document.body.style.paddingRight = "";
    document.documentElement.style.overflow = "";
  }
}

export function useScrollLock(active: boolean) {
  useEffect(() => {
    if (!active) {
      return;
    }
    lock();
    return unlock;
  }, [active]);
}
