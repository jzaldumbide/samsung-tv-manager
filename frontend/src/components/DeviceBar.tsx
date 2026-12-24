import { Plus, Power, Radar, ShieldCheck, Terminal, Tv } from "lucide-react";
import type { Device } from "../types";

interface Props {
  devices: Device[];
  selectedId: string | null;
  scanning: boolean;
  onSelect: (id: string) => void;
  onScan: () => void;
  onOpenAdd: () => void;
  onWake: (device: Device) => void;
}

export function DeviceBar({
  devices,
  selectedId,
  scanning,
  onSelect,
  onScan,
  onOpenAdd,
  onWake,
}: Props) {
  return (
    <section className="surface-card rounded-2xl p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xs font-semibold tracking-wider text-[var(--text-secondary)] uppercase">
            Televisores en tu red local ({devices.length})
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onScan}
            disabled={scanning}
            className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
          >
            <Radar className={`h-3.5 w-3.5 ${scanning ? "animate-spin" : ""}`} />
            {scanning ? "Escaneando LAN..." : "Escanear TVs Samsung"}
          </button>
          <button
            type="button"
            onClick={onOpenAdd}
            className="remote-btn px-3.5 py-2 text-xs"
          >
            <Plus className="h-3.5 w-3.5" />
            Agregar IP
          </button>
        </div>
      </div>

      {devices.length === 0 ? (
        <div className="mt-4 flex flex-col items-center justify-center rounded-xl border border-dashed border-[var(--border-strong)] px-4 py-7 text-center">
          <Tv className="h-8 w-8 text-[var(--text-muted)]" />
          <p className="mt-2 text-sm font-medium">Aún no hay televisores registrados</p>
          <p className="mt-1 max-w-md text-xs text-[var(--text-secondary)]">
            Pulsa <strong>Escanear TVs Samsung</strong> para descubrir automáticamente los televisores encendidos en tu Wi-Fi/LAN, o agrega uno manualmente por su IP.
          </p>
        </div>
      ) : (
        <div className="no-scrollbar -mx-1 mt-3.5 flex snap-x gap-2.5 overflow-x-auto px-1 pb-1 sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 sm:pb-0 lg:grid-cols-3">
          {devices.map((dev) => {
            const selected = dev.id === selectedId;
            return (
              <div
                key={dev.id}
                onClick={() => onSelect(dev.id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(dev.id);
                  }
                }}
                className={`group flex min-w-[240px] shrink-0 snap-start cursor-pointer items-center justify-between gap-3 rounded-xl border p-3 transition sm:min-w-0 sm:shrink ${
                  selected
                    ? "border-blue-500/70 bg-blue-500/10 ring-1 ring-blue-500/30"
                    : "border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[var(--border-strong)]"
                }`}
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div
                    className={`relative flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                      selected
                        ? "bg-blue-600 text-white"
                        : "bg-[var(--bg-subtle)] text-[var(--text-secondary)]"
                    }`}
                  >
                    <Tv className="h-5 w-5" />
                    <span
                      title={dev.online ? "En línea" : "Apagado / Standby"}
                      className={`absolute -right-0.5 -bottom-0.5 h-3 w-3 rounded-full border-2 border-[var(--bg-surface)] ${
                        dev.online ? "bg-emerald-500" : "bg-slate-400"
                      }`}
                    />
                  </div>

                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="truncate text-sm font-semibold">
                        {dev.alias || dev.name}
                      </span>
                    </div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--text-secondary)]">
                      <span className="font-mono">{dev.ip}</span>
                      {dev.model_name && <span>· {dev.model_name}</span>}
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium ${
                          dev.paired
                            ? "bg-emerald-500/15 text-emerald-500"
                            : "bg-amber-500/15 text-amber-500"
                        }`}
                      >
                        <ShieldCheck className="h-3 w-3" />
                        {dev.paired ? "Vinculado" : "Sin vincular"}
                      </span>
                      {dev.sdb_available && (
                        <span className="inline-flex items-center gap-1 rounded-md bg-violet-500/15 px-1.5 py-0.5 text-[10px] font-medium text-violet-400">
                          <Terminal className="h-3 w-3" />
                          SDB
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {!dev.online && dev.wol_available && (
                  <button
                    type="button"
                    title="Intentar encender por Wake-on-LAN"
                    onClick={(e) => {
                      e.stopPropagation();
                      onWake(dev);
                    }}
                    className="remote-btn h-8 shrink-0 px-2.5 text-xs text-emerald-500"
                  >
                    <Power className="h-3.5 w-3.5" />
                    WoL
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
