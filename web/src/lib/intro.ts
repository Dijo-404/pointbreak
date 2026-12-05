import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-intro"] });
  return () => observer.disconnect();
}

export function useIntroWaiting() {
  return useSyncExternalStore(
    subscribe,
    () => document.documentElement.dataset.intro === "on",
    () => false,
  );
}
