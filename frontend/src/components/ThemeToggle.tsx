import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

function getSystemScheme(): "light" | "dark" {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function getEffectiveScheme(): "light" | "dark" {
  try {
    const saved = localStorage.getItem("color-scheme");
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    // ignore storage errors
  }
  return getSystemScheme();
}

function applyMeta(value: string) {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="color-scheme"]');
  if (meta) meta.content = value;
}

export function ThemeToggle() {
  const [effective, setEffective] = useState<"light" | "dark">(() => getEffectiveScheme());

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onMediaChange = () => setEffective(getEffectiveScheme());
    const onStorage = (e: StorageEvent) => {
      if (e.key === "color-scheme") {
        applyMeta(e.newValue ?? "light dark");
        setEffective(getEffectiveScheme());
      }
    };
    mq.addEventListener("change", onMediaChange);
    window.addEventListener("storage", onStorage);
    return () => {
      mq.removeEventListener("change", onMediaChange);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  const toggle = () => {
    const target: "light" | "dark" = effective === "dark" ? "light" : "dark";
    const system = getSystemScheme();
    try {
      if (target === system) {
        localStorage.removeItem("color-scheme");
        applyMeta("light dark");
      } else {
        localStorage.setItem("color-scheme", target);
        applyMeta(target);
      }
    } catch {
      applyMeta(target);
    }
    setEffective(target);
  };

  return (
    <button
      type="button"
      onClick={toggle}
      title={effective === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
      aria-label={effective === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
      className="remote-btn h-9 w-9 rounded-xl"
    >
      {effective === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
    </button>
  );
}
