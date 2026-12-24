import { CheckCircle2, KeyRound, Loader2 } from "lucide-react";
import type { Device } from "../types";

interface Props {
  device: Device;
  pairing: boolean;
  onPair: () => void;
}

export function PairingBanner({ device, pairing, onPair }: Props) {
  if (!device.online || device.paired) return null;

  return (
    <div className="surface-card flex flex-col justify-between gap-4 rounded-2xl border-amber-500/35 bg-amber-500/8 p-4 sm:flex-row sm:items-center">
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-500/20 text-amber-500">
          {pairing ? <Loader2 className="h-5 w-5 animate-spin" /> : <KeyRound className="h-5 w-5" />}
        </div>
        <div>
          <h3 className="text-sm font-semibold">
            {pairing
              ? `Mira la pantalla de ${device.alias || device.name} y acepta el permiso...`
              : `Vincula ${device.alias || device.name} para habilitar el Control Remoto Visual`}
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
            {pairing
              ? "Aparecerá un aviso oficial de Samsung preguntando si permites la conexión de SmartTVManager. Selecciona «Permitir» con el control físico del TV (tienes 35 segundos)."
              : "Abrir y cerrar apps por REST ya funciona, pero para usar el Control Remoto Visual y listar todas las apps del Smart Hub necesitas aprobar esta app una sola vez en la pantalla del TV."}
          </p>
        </div>
      </div>

      <button
        type="button"
        disabled={pairing}
        onClick={onPair}
        className="inline-flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-400 disabled:opacity-60"
      >
        {pairing ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Esperando aprobación...
          </>
        ) : (
          <>
            <CheckCircle2 className="h-4 w-4" />
            Vincular con el TV
          </>
        )}
      </button>
    </div>
  );
}
