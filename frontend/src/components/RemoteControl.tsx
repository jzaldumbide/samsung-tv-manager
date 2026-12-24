import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  FastForward,
  Home,
  Keyboard,
  KeyRound,
  LogOut,
  Pause,
  Play,
  Power,
  Rewind,
  Send,
  Square,
  Tv,
  Volume1,
  Volume2,
  VolumeX,
} from "lucide-react";
import type { Device } from "../types";

interface Props {
  device: Device;
  sendingKey: string | null;
  onSendKey: (key: string) => void;
  onSendText: (text: string) => Promise<void>;
  onRequestPower: () => void;
  onPair: () => void;
}

export function RemoteControl({
  device,
  sendingKey,
  onSendKey,
  onSendText,
  onRequestPower,
  onPair,
}: Props) {
  const [keyboardNav, setKeyboardNav] = useState(false);
  const [textInput, setTextInput] = useState("");
  const [sendingText, setSendingText] = useState(false);

  const disabled = !device.online || !device.paired;

  useEffect(() => {
    if (!keyboardNav || disabled) return;

    const map: Record<string, string> = {
      ArrowUp: "KEY_UP",
      ArrowDown: "KEY_DOWN",
      ArrowLeft: "KEY_LEFT",
      ArrowRight: "KEY_RIGHT",
      Enter: "KEY_ENTER",
      Backspace: "KEY_RETURN",
      Escape: "KEY_RETURN",
      "+": "KEY_VOLUP",
      "=": "KEY_VOLUP",
      "-": "KEY_VOLDOWN",
      m: "KEY_MUTE",
      h: "KEY_HOME",
    };

    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const mapped = map[e.key];
      if (!mapped) return;
      e.preventDefault();
      onSendKey(mapped);
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [keyboardNav, disabled, onSendKey]);

  const handleTextSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!textInput.trim() || disabled) return;
    setSendingText(true);
    try {
      await onSendText(textInput.trim());
      setTextInput("");
    } finally {
      setSendingText(false);
    }
  };

  return (
    <aside className="surface-card relative rounded-2xl p-4">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold">Control Remoto Visual</h2>
          <p className="text-[11px] text-[var(--text-secondary)]">
            {device.alias || device.name}
          </p>
        </div>

        <button
          type="button"
          disabled={disabled}
          onClick={() => setKeyboardNav((v) => !v)}
          title="Usar flechas, Enter y Esc del Mac para controlar el TV"
          className={`inline-flex cursor-pointer items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-[11px] font-semibold transition disabled:opacity-45 ${
            keyboardNav
              ? "border-blue-500 bg-blue-600 text-white"
              : "border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)]"
          }`}
        >
          <Keyboard className="h-3.5 w-3.5" />
          Teclado {keyboardNav ? "ON" : "OFF"}
        </button>
      </div>

      {!device.paired && device.online && (
        <div className="mt-3 flex items-center justify-between gap-2 rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-xs">
          <span className="text-amber-500">Vincula el TV para activar las teclas.</span>
          <button
            type="button"
            onClick={onPair}
            className="inline-flex cursor-pointer items-center gap-1 rounded-lg bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-amber-400"
          >
            <KeyRound className="h-3 w-3" />
            Vincular
          </button>
        </div>
      )}

      {/* Fila superior: Power / Source / Home / Exit */}
      <div className="mt-4 grid grid-cols-4 gap-2.5 sm:gap-2">
        <button
          type="button"
          disabled={disabled}
          onClick={onRequestPower}
          title="Apagar televisor (pide confirmación)"
          className="remote-btn h-12 text-red-500 lg:h-10"
        >
          <Power className="h-4 w-4" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_SOURCE")}
          title="Cambiar entrada HDMI / Fuente"
          className="remote-btn h-12 text-xs lg:h-10"
        >
          <Tv className="h-3.5 w-3.5" />
          HDMI
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_HOME")}
          title="Smart Hub / Inicio"
          className="remote-btn h-12 lg:h-10"
        >
          <Home className="h-4 w-4" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_EXIT")}
          title="Salir de la app actual"
          className="remote-btn h-12 text-xs lg:h-10"
        >
          <LogOut className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* D-Pad circular (más amplio en móvil para pulgar) */}
      <div className="mx-auto mt-5 grid w-60 grid-cols-3 gap-2.5 lg:mt-4 lg:w-48 lg:gap-2">
        <div />
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_UP")}
          aria-label="Arriba"
          className="remote-btn h-14 lg:h-12"
        >
          <ChevronUp className="h-5 w-5" />
        </button>
        <div />

        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_LEFT")}
          aria-label="Izquierda"
          className="remote-btn h-14 lg:h-12"
        >
          <ChevronLeft className="h-5 w-5" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_ENTER")}
          aria-label="Aceptar / OK"
          className="inline-flex h-14 cursor-pointer touch-manipulation items-center justify-center rounded-full bg-blue-600 text-sm font-bold text-white shadow-md transition hover:bg-blue-500 active:scale-95 disabled:cursor-not-allowed disabled:opacity-45 lg:h-12 lg:text-xs"
        >
          OK
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_RIGHT")}
          aria-label="Derecha"
          className="remote-btn h-14 lg:h-12"
        >
          <ChevronRight className="h-5 w-5" />
        </button>

        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_RETURN")}
          title="Atrás"
          className="remote-btn h-12 text-xs lg:h-11"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_DOWN")}
          aria-label="Abajo"
          className="remote-btn h-14 lg:h-12"
        >
          <ChevronDown className="h-5 w-5" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_INFO")}
          title="Información"
          className="remote-btn h-12 text-xs lg:h-11"
        >
          Info
        </button>
      </div>

      {/* Volumen y Canales */}
      <div className="mt-5 grid grid-cols-3 gap-2.5 lg:mt-4 lg:gap-2">
        <div className="flex flex-col gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-1.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_VOLUP")}
            className="remote-btn h-11 border-0 bg-transparent text-xs lg:h-9"
            title="Subir volumen"
          >
            <Volume2 className="h-4 w-4" />+
          </button>
          <span className="text-center text-[10px] font-semibold text-[var(--text-muted)]">
            VOL
          </span>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_VOLDOWN")}
            className="remote-btn h-11 border-0 bg-transparent text-xs lg:h-9"
            title="Bajar volumen"
          >
            <Volume1 className="h-4 w-4" />-
          </button>
        </div>

        <div className="flex flex-col justify-between gap-2">
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_MUTE")}
            className="remote-btn flex-1 text-xs"
            title="Silenciar"
          >
            <VolumeX className="h-4 w-4" />
            Mute
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_MENU")}
            className="remote-btn flex-1 text-xs"
            title="Ajustes del TV"
          >
            Ajustes
          </button>
        </div>

        <div className="flex flex-col gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-1.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_CHUP")}
            className="remote-btn h-11 border-0 bg-transparent text-xs lg:h-9"
            title="Canal siguiente"
          >
            <ChevronUp className="h-4 w-4" />
          </button>
          <span className="text-center text-[10px] font-semibold text-[var(--text-muted)]">
            CH
          </span>
          <button
            type="button"
            disabled={disabled}
            onClick={() => onSendKey("KEY_CHDOWN")}
            className="remote-btn h-11 border-0 bg-transparent text-xs lg:h-9"
            title="Canal anterior"
          >
            <ChevronDown className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Controles multimedia */}
      <div className="mt-3.5 grid grid-cols-5 gap-2 lg:mt-3 lg:gap-1.5">
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_REWIND")}
          title="Retroceder"
          className="remote-btn h-11 lg:h-9"
        >
          <Rewind className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_PLAY")}
          title="Reproducir"
          className="remote-btn h-11 lg:h-9"
        >
          <Play className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_PAUSE")}
          title="Pausar"
          className="remote-btn h-11 lg:h-9"
        >
          <Pause className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_STOP")}
          title="Detener"
          className="remote-btn h-11 lg:h-9"
        >
          <Square className="h-3 w-3" />
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onSendKey("KEY_FF")}
          title="Avanzar"
          className="remote-btn h-11 lg:h-9"
        >
          <FastForward className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Envío de texto si el TV reporta ImeSyncedSupport */}
      {device.ime_synced_support && (
        <form onSubmit={handleTextSubmit} className="mt-4 flex gap-1.5">
          <input
            type="text"
            disabled={disabled || sendingText}
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder="Escribir al teclado del TV..."
            className="min-w-0 flex-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-xs outline-none focus:border-[var(--accent-primary)] disabled:opacity-45"
          />
          <button
            type="submit"
            disabled={disabled || sendingText || !textInput.trim()}
            title="Enviar texto al campo activo del TV"
            className="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-xl bg-blue-600 text-white transition hover:bg-blue-500 disabled:opacity-45"
          >
            <Send className="h-3.5 w-3.5" />
          </button>
        </form>
      )}

      {sendingKey && (
        <p className="mt-2 text-center font-mono text-[10px] text-[var(--text-muted)]">
          Enviando {sendingKey}...
        </p>
      )}
    </aside>
  );
}
