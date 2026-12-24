import { useEffect, useId, useRef, useState } from "react";
import { AlertTriangle, Loader2, Trash2, X } from "lucide-react";
import type { Device, TvApp } from "../types";

interface Props {
  device: Device | null;
  app: TvApp | null;
  loading: boolean;
  error: string | null;
  onConfirm: (app: TvApp) => Promise<void>;
  onCancel: () => void;
}

export function UninstallDialog({
  device,
  app,
  loading,
  error,
  onConfirm,
  onCancel,
}: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [checked, setChecked] = useState(false);

  const open = Boolean(device && app);

  useEffect(() => {
    setChecked(false);
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open, app?.app_key]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const onClose = () => {
      dialog.returnValue = "";
      if (!loading) onCancel();
    };
    dialog.addEventListener("close", onClose);
    return () => dialog.removeEventListener("close", onClose);
  }, [loading, onCancel]);

  if (!device || !app || !app.package_id) {
    return <dialog ref={dialogRef} aria-labelledby={titleId} />;
  }

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checked || loading) return;
    await onConfirm(app);
  };

  return (
    <dialog ref={dialogRef} aria-labelledby={titleId}>
      <form onSubmit={handleConfirm} className="p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-red-500/15 text-red-500">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <h1 id={titleId} className="text-base font-semibold">
                Desinstalar {app.name}
              </h1>
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
                Vista previa de acción permanente vía SDB
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => dialogRef.current?.close()}
            aria-label="Cerrar"
            className="remote-btn h-8 w-8 rounded-lg"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <dl className="mt-4 space-y-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3.5 text-xs">
          <div className="flex justify-between gap-3">
            <dt className="text-[var(--text-secondary)]">Dispositivo</dt>
            <dd className="text-right font-semibold">
              {device.alias || device.name} ({device.ip}:26101)
            </dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-[var(--text-secondary)]">Aplicación</dt>
            <dd className="text-right font-semibold">{app.name}</dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-[var(--text-secondary)]">Package ID (10 chars)</dt>
            <dd className="font-mono font-semibold text-amber-500">{app.package_id}</dd>
          </div>
          {app.sdb_app_id && (
            <div className="flex justify-between gap-3">
              <dt className="text-[var(--text-secondary)]">AppID Tizen</dt>
              <dd className="truncate font-mono text-[11px]">{app.sdb_app_id}</dd>
            </div>
          )}
          <div className="border-t border-[var(--border-subtle)] pt-2">
            <dt className="text-[11px] text-[var(--text-secondary)]">Comando SDB exacto</dt>
            <dd className="mt-1 rounded-lg bg-[var(--bg-surface)] px-2.5 py-1.5 font-mono text-[11px]">
              sdb -s {device.ip}:26101 uninstall {app.package_id}
            </dd>
          </div>
        </dl>

        <div className="mt-3.5 rounded-xl border border-red-500/30 bg-red-500/8 p-3 text-xs leading-relaxed text-[var(--text-secondary)]">
          <strong className="text-red-500">Acción no reversible automáticamente:</strong>{" "}
          eliminará el paquete WGT y sus servicios asociados del televisor. Una aplicación antigua
          podría no estar disponible para reinstalarse en la tienda Samsung. Al terminar, se
          verificará el inventario <code className="font-mono">applist</code> automáticamente.
        </div>

        <label className="mt-4 flex cursor-pointer items-start gap-2.5 text-xs">
          <input
            type="checkbox"
            checked={checked}
            disabled={loading}
            onChange={(e) => setChecked(e.target.checked)}
            className="mt-0.5"
          />
          <span>
            Confirmo que deseo desinstalar <strong>{app.name}</strong> (paquete{" "}
            <code className="font-mono">{app.package_id}</code>) en{" "}
            <strong>{device.alias || device.name}</strong>.
          </span>
        </label>

        {error && (
          <div className="mt-3 rounded-xl border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-400">
            {error}
          </div>
        )}

        <div className="mt-5 flex justify-end gap-2.5">
          <button
            type="button"
            autoFocus
            disabled={loading}
            onClick={() => dialogRef.current?.close()}
            className="remote-btn px-4 py-2 text-sm"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={!checked || loading}
            className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-45"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Desinstalando y verificando...
              </>
            ) : (
              <>
                <Trash2 className="h-4 w-4" />
                Desinstalar definitivamente
              </>
            )}
          </button>
        </div>
      </form>
    </dialog>
  );
}
