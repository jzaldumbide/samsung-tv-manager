import { useState } from "react";
import {
  Check,
  Download,
  KeyRound,
  Save,
  Trash2,
  Unlink,
} from "lucide-react";
import type { ActionLog, Device, TvApp } from "../types";
import { AppIcon } from "./AppIcon";

interface Props {
  device: Device;
  apps: TvApp[];
  logs: ActionLog[];
  includeSystem: boolean;
  onToggleSystem: (val: boolean) => void;
  onUpdateAlias: (alias: string) => Promise<void>;
  onPairForce: () => void;
  onRequestUnpair: () => void;
  onRequestDelete: () => void;
  onRequestUninstall: (app: TvApp) => void;
}

function downloadFile(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function DiagnosticsPanel({
  device,
  apps,
  logs,
  includeSystem,
  onToggleSystem,
  onUpdateAlias,
  onPairForce,
  onRequestUnpair,
  onRequestDelete,
  onRequestUninstall,
}: Props) {
  const [alias, setAlias] = useState(device.alias || "");
  const [savedAlias, setSavedAlias] = useState(false);

  const handleAliasSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await onUpdateAlias(alias);
    setSavedAlias(true);
    setTimeout(() => setSavedAlias(false), 1800);
  };

  const exportJson = () => {
    const payload = {
      exported_at: new Date().toISOString(),
      device: {
        name: device.alias || device.name,
        ip: device.ip,
        model_name: device.model_name,
        os_name: device.os_name,
        resolution: device.resolution,
        api_version: device.api_version,
        sdb_available: device.sdb_available,
      },
      apps,
    };
    downloadFile(
      `inventario-${device.model_name || device.ip}.json`,
      JSON.stringify(payload, null, 2),
      "application/json"
    );
  };

  const exportCsv = () => {
    const header =
      "name,app_key,package_id,rest_id,sdb_app_id,category,running,visible,is_system,can_uninstall,source";
    const rows = apps.map((a) =>
      [
        `"${a.name.replaceAll('"', '""')}"`,
        a.app_key,
        a.package_id || "",
        a.rest_id || "",
        a.sdb_app_id || "",
        `"${a.category}"`,
        a.running,
        a.visible,
        a.is_system,
        a.can_uninstall,
        a.source,
      ].join(",")
    );
    downloadFile(
      `inventario-${device.model_name || device.ip}.csv`,
      [header, ...rows].join("\n"),
      "text/csv;charset=utf-8"
    );
  };

  const specs = [
    ["Modelo", device.model_name || "No reportado"],
    ["Sistema", device.os_name || "Tizen"],
    ["Resolución", device.resolution || "No reportada"],
    ["API REST", device.api_version ? `v${device.api_version} (:8001)` : "No disponible"],
    ["WebSocket TLS :8002", device.port_8002_open ? "Abierto" : "Cerrado / N/D"],
    ["Token Auth", device.token_auth_support ? "Soportado" : "Legacy WS :8001"],
    ["Developer Mode / SDB", device.sdb_available ? "Activo (:26101)" : "No activo"],
    ["Wake-on-LAN", device.wol_available ? "MAC local lista" : "No disponible"],
    ["CPU / RAM / Disco", "No expuesto por firmware comercial Tizen"],
  ];

  return (
    <div className="space-y-4">
      {/* Ficha técnica + gestión del dispositivo */}
      <div className="surface-card rounded-2xl p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold">Diagnóstico y Capacidades</h2>
            <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
              Datos verificados directamente desde la API local del televisor (sin registrar DUID ni secretos en exportación).
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onPairForce}
              disabled={!device.online}
              className="remote-btn px-3 py-1.5 text-xs"
            >
              <KeyRound className="h-3.5 w-3.5" />
              Re-vincular
            </button>
            {device.paired && (
              <button
                type="button"
                onClick={onRequestUnpair}
                className="remote-btn px-3 py-1.5 text-xs text-amber-500"
              >
                <Unlink className="h-3.5 w-3.5" />
                Desvincular
              </button>
            )}
            <button
              type="button"
              onClick={onRequestDelete}
              className="remote-btn px-3 py-1.5 text-xs text-red-500"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Eliminar TV
            </button>
          </div>
        </div>

        <form onSubmit={handleAliasSave} className="mt-4 flex max-w-md gap-2">
          <input
            type="text"
            value={alias}
            onChange={(e) => setAlias(e.target.value)}
            placeholder={`Alias para ${device.name} (ej. Dormitorio)`}
            className="flex-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-xs outline-none focus:border-[var(--accent-primary)]"
          />
          <button
            type="submit"
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-500"
          >
            {savedAlias ? <Check className="h-3.5 w-3.5" /> : <Save className="h-3.5 w-3.5" />}
            {savedAlias ? "Guardado" : "Guardar alias"}
          </button>
        </form>

        <dl className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {specs.map(([label, val]) => (
            <div
              key={label}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3.5 py-2.5"
            >
              <dt className="text-[11px] font-medium text-[var(--text-secondary)]">{label}</dt>
              <dd className="mt-0.5 text-xs font-semibold">{val}</dd>
            </div>
          ))}
        </dl>
      </div>

      {/* Tabla técnica de aplicaciones */}
      <div className="surface-card rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold">Inventario de Aplicaciones ({apps.length})</h3>
            <p className="text-xs text-[var(--text-secondary)]">
              Mapeo entre REST ID (API :8001 / WebSocket) y AppID de Tizen (SDB).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {device.sdb_available && (
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-1.5 text-xs">
                <input
                  type="checkbox"
                  checked={includeSystem}
                  onChange={(e) => onToggleSystem(e.target.checked)}
                />
                Incluir servicios de sistema SDB
              </label>
            )}
            <button type="button" onClick={exportJson} className="remote-btn px-3 py-1.5 text-xs">
              <Download className="h-3.5 w-3.5" />
              JSON
            </button>
            <button type="button" onClick={exportCsv} className="remote-btn px-3 py-1.5 text-xs">
              <Download className="h-3.5 w-3.5" />
              CSV
            </button>
          </div>
        </div>

        {/* Vista móvil en tarjetas (sm:hidden) */}
        <div className="mt-4 space-y-2 sm:hidden">
          {apps.map((app) => (
            <div
              key={app.app_key}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <AppIcon app={app} size="sm" />
                  <span className="truncate font-semibold">{app.name}</span>
                </div>
                {app.can_uninstall && app.package_id ? (
                  <button
                    type="button"
                    disabled={!device.online}
                    onClick={() => onRequestUninstall(app)}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-red-500/35 bg-red-500/10 px-2.5 py-1 text-[11px] font-semibold text-red-500 disabled:opacity-40"
                  >
                    <Trash2 className="h-3 w-3" />
                    Desinstalar
                  </button>
                ) : (
                  <span className="text-[11px] text-[var(--text-muted)]">
                    {app.is_system ? "Protegido" : "No SDB"}
                  </span>
                )}
              </div>
              <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[11px] text-[var(--text-secondary)]">
                {app.package_id && <span className="text-amber-500">pkg: {app.package_id}</span>}
                {app.rest_id && <span>rest: {app.rest_id}</span>}
                <span>src: {app.source}</span>
              </div>
            </div>
          ))}
        </div>

        {/* Vista tabla desktop/tablet */}
        <div className="mt-4 hidden max-h-96 overflow-auto rounded-xl border border-[var(--border-subtle)] sm:block">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="sticky top-0 bg-[var(--bg-elevated)] text-[var(--text-secondary)]">
              <tr>
                <th className="px-3 py-2 font-semibold">Nombre</th>
                <th className="px-3 py-2 font-semibold">Package ID</th>
                <th className="px-3 py-2 font-semibold">REST ID</th>
                <th className="px-3 py-2 font-semibold">SDB AppID</th>
                <th className="px-3 py-2 font-semibold">Fuente</th>
                <th className="px-3 py-2 font-semibold">Estado</th>
                <th className="px-3 py-2 text-right font-semibold">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {apps.map((app) => (
                <tr key={app.app_key} className="hover:bg-[var(--bg-elevated)]/60">
                  <td className="px-3 py-2 font-medium">
                    <div className="flex items-center gap-2.5">
                      <AppIcon app={app} size="sm" />
                      <span>{app.name}</span>
                    </div>
                  </td>
                  <td className="px-3 py-2 font-mono text-[11px] text-amber-500">
                    {app.package_id || "—"}
                  </td>
                  <td className="px-3 py-2 font-mono text-[11px] text-[var(--text-secondary)]">
                    {app.rest_id || "—"}
                  </td>
                  <td className="px-3 py-2 font-mono text-[11px] text-[var(--text-secondary)]">
                    {app.sdb_app_id || "—"}
                  </td>
                  <td className="px-3 py-2">{app.source}</td>
                  <td className="px-3 py-2">
                    {app.visible
                      ? "En pantalla"
                      : app.running
                        ? "2.º plano"
                        : app.is_system
                          ? "Sistema"
                          : "Cerrada"}
                  </td>
                  <td className="px-3 py-2 text-right">
                    {app.can_uninstall && app.package_id ? (
                      <button
                        type="button"
                        disabled={!device.online}
                        onClick={() => onRequestUninstall(app)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-red-500/35 bg-red-500/10 px-2 py-1 text-[11px] font-semibold text-red-500 transition hover:bg-red-500/20 disabled:opacity-40"
                      >
                        <Trash2 className="h-3 w-3" />
                        Desinstalar
                      </button>
                    ) : (
                      <span className="text-[11px] text-[var(--text-muted)]">
                        {app.is_system ? "Protegido" : "No SDB"}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Registro reciente de acciones */}
      <div className="surface-card rounded-2xl p-5">
        <h3 className="text-sm font-semibold">Historial reciente de comandos</h3>
        <div className="mt-3 max-h-60 space-y-1.5 overflow-auto">
          {logs.length === 0 ? (
            <p className="text-xs text-[var(--text-secondary)]">Sin eventos registrados todavía.</p>
          ) : (
            logs.map((log) => (
              <div
                key={log.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-xs"
              >
                <div className="flex items-center gap-2">
                  <span
                    className={`h-2 w-2 rounded-full ${log.ok ? "bg-emerald-500" : "bg-red-500"}`}
                  />
                  <span className="font-mono font-semibold">{log.action}</span>
                  {log.target && (
                    <span className="text-[var(--text-secondary)]">({log.target})</span>
                  )}
                  <span className="text-[var(--text-secondary)]">— {log.message}</span>
                </div>
                <span className="font-mono text-[10px] text-[var(--text-muted)]">
                  {new Date(log.created_at).toLocaleTimeString()}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
