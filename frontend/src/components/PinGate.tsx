import { useState } from "react";
import { Lock, Tv } from "lucide-react";

interface Props {
  loading: boolean;
  error: string | null;
  onSubmit: (pin: string) => Promise<void>;
}

export function PinGate({ loading, error, onSubmit }: Props) {
  const [pin, setPin] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pin.trim() || loading) return;
    await onSubmit(pin.trim());
  };

  return (
    <div className="flex min-h-dvh items-center justify-center px-4 py-8">
      <div className="surface-card w-full max-w-sm rounded-3xl p-6">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-600/25">
            <Tv className="h-7 w-7" />
          </div>
          <h1 className="mt-4 text-lg font-bold">Smart TV Manager</h1>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            Ingresa el PIN de red local para controlar los televisores de casa.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="lan-pin" className="sr-only">
              PIN de acceso
            </label>
            <input
              id="lan-pin"
              type="password"
              inputMode="numeric"
              autoComplete="current-password"
              autoFocus
              value={pin}
              onChange={(e) => setPin(e.target.value)}
              placeholder="••••"
              className="w-full rounded-2xl border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-4 py-3.5 text-center font-mono text-xl tracking-[0.4em] outline-none focus:border-[var(--accent-primary)]"
            />
          </div>

          {error && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-center text-xs text-red-400">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !pin.trim()}
            className="inline-flex w-full cursor-pointer items-center justify-center gap-2 rounded-2xl bg-blue-600 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-50"
          >
            <Lock className="h-4 w-4" />
            {loading ? "Verificando..." : "Desbloquear"}
          </button>
        </form>
      </div>
    </div>
  );
}
