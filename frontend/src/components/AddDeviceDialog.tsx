import { useEffect, useId, useRef, useState } from "react";
import { Plus, X } from "lucide-react";

interface Props {
  open: boolean;
  loading: boolean;
  error: string | null;
  onClose: () => void;
  onSubmit: (ip: string, alias: string) => Promise<void>;
}

export function AddDeviceDialog({ open, loading, error, onClose, onSubmit }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [ip, setIp] = useState("192.168.1.");
  const [alias, setAlias] = useState("");

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    const onDialogClose = () => {
      dialog.returnValue = "";
      onClose();
    };
    dialog.addEventListener("close", onDialogClose);

    // Light-dismiss fallback where closedby="any" is unsupported
    let pressedOutside = false;
    const isOutside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const onPointerDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onPointerUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) dialog.close();
    };
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      dialog.addEventListener("pointerdown", onPointerDown);
      dialog.addEventListener("pointerup", onPointerUp);
    }

    return () => {
      dialog.removeEventListener("close", onDialogClose);
      dialog.removeEventListener("pointerdown", onPointerDown);
      dialog.removeEventListener("pointerup", onPointerUp);
    };
  }, [onClose]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ip.trim()) return;
    await onSubmit(ip.trim(), alias.trim());
  };

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      <div className="p-6">
        <div className="flex items-center justify-between gap-4">
          <h1 id={titleId} className="text-lg font-semibold">
            Agregar televisor Samsung por IP
          </h1>
          <button
            type="button"
            onClick={() => dialogRef.current?.close()}
            aria-label="Cerrar"
            className="remote-btn h-8 w-8 rounded-lg"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <p className="mt-1.5 text-sm text-[var(--text-secondary)]">
          El televisor debe estar encendido en tu red local. Se consultará su API en el puerto{" "}
          <code className="font-mono text-xs">8001</code>.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="tv-ip" className="block text-xs font-medium text-[var(--text-secondary)]">
              Dirección IP local (IPv4)
            </label>
            <input
              id="tv-ip"
              type="text"
              required
              autoFocus
              value={ip}
              onChange={(e) => setIp(e.target.value)}
              placeholder="192.168.1.14"
              className="mt-1.5 w-full rounded-xl border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-3.5 py-2.5 font-mono text-sm outline-none focus:border-[var(--accent-primary)]"
            />
          </div>

          <div>
            <label htmlFor="tv-alias" className="block text-xs font-medium text-[var(--text-secondary)]">
              Nombre amigable (opcional)
            </label>
            <input
              id="tv-alias"
              type="text"
              value={alias}
              onChange={(e) => setAlias(e.target.value)}
              placeholder="Ej. Sala, Dormitorio, Estudio"
              className="mt-1.5 w-full rounded-xl border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-3.5 py-2.5 text-sm outline-none focus:border-[var(--accent-primary)]"
            />
          </div>

          {error && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-400">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={() => dialogRef.current?.close()}
              className="remote-btn px-4 py-2 text-sm"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
              {loading ? "Verificando..." : "Agregar TV"}
            </button>
          </div>
        </form>
      </div>
    </dialog>
  );
}
