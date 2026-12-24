import { useMemo, useState } from "react";
import {
  Loader2,
  Play,
  RefreshCw,
  Search,
  Sparkles,
  Square,
  Star,
  Trash2,
  Tv2,
} from "lucide-react";
import type { Device, TvApp } from "../types";
import { AppIcon } from "./AppIcon";

interface Props {
  device: Device;
  apps: TvApp[];
  loading: boolean;
  busyAppKey: string | null;
  onRefresh: () => void;
  onLaunch: (app: TvApp) => void;
  onClose: (app: TvApp) => void;
  onCloseBackground: () => void;
  onToggleFavorite: (app: TvApp) => void;
  onRequestUninstall: (app: TvApp) => void;
}

type FilterMode = "all" | "running" | "favorites";

export function MediaHub({
  device,
  apps,
  loading,
  busyAppKey,
  onRefresh,
  onLaunch,
  onClose,
  onCloseBackground,
  onToggleFavorite,
  onRequestUninstall,
}: Props) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<FilterMode>("all");

  const existingUserApps = useMemo(() => apps.filter((a) => !a.is_system), [apps]);
  const activeVisible = useMemo(() => apps.find((a) => a.visible), [apps]);
  const backgroundApps = useMemo(
    () => apps.filter((a) => a.running && !a.visible),
    [apps]
  );

  const filteredApps = useMemo(() => {
    const q = query.trim().toLowerCase();
    return existingUserApps.filter((app) => {
      if (filter === "running" && !app.running) return false;
      if (filter === "favorites" && !app.favorite) return false;
      if (
        q &&
        !app.name.toLowerCase().includes(q) &&
        !app.category.toLowerCase().includes(q) &&
        !(app.package_id && app.package_id.toLowerCase().includes(q)) &&
        !(app.sdb_app_id && app.sdb_app_id.toLowerCase().includes(q))
      ) {
        return false;
      }
      return true;
    });
  }, [existingUserApps, filter, query]);

  return (
    <div className="space-y-4">
      {/* Barra en vivo: Ahora en pantalla + Segundo plano */}
      <div className="surface-card rounded-2xl p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            {activeVisible ? (
              <AppIcon app={activeVisible} size="md" />
            ) : (
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <Tv2 className="h-5 w-5" />
              </div>
            )}
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] font-semibold tracking-wider text-[var(--text-secondary)] uppercase">
                  Ahora en pantalla
                </span>
                {activeVisible && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-500">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-500" />
                    Activa
                  </span>
                )}
              </div>
              <p className="text-base font-semibold">
                {activeVisible
                  ? activeVisible.name
                  : device.online
                    ? "Ninguna app detectada en primer plano (TV / HDMI / Home)"
                    : "Televisor apagado o en standby"}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {activeVisible && activeVisible.can_close && (
              <button
                type="button"
                disabled={busyAppKey === activeVisible.app_key}
                onClick={() => onClose(activeVisible)}
                className="inline-flex cursor-pointer touch-manipulation items-center gap-1.5 rounded-xl bg-red-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-red-500 disabled:opacity-50"
              >
                {busyAppKey === activeVisible.app_key ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Square className="h-3.5 w-3.5 fill-current" />
                )}
                Cerrar {activeVisible.name}
              </button>
            )}

            {backgroundApps.length > 0 && (
              <button
                type="button"
                disabled={busyAppKey === "__bg__"}
                onClick={onCloseBackground}
                className="remote-btn px-3 py-2 text-xs"
                title={backgroundApps.map((a) => a.name).join(", ")}
              >
                {busyAppKey === "__bg__" ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5 text-amber-500" />
                )}
                Limpiar {backgroundApps.length} en 2.º plano
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Aplicaciones existentes + filtros */}
      <div className="surface-card rounded-2xl p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] pb-3">
          <div>
            <h2 className="text-sm font-semibold">
              Aplicaciones Samsung instaladas ({filteredApps.length}
              {filteredApps.length !== existingUserApps.length
                ? ` de ${existingUserApps.length}`
                : ""}
              )
            </h2>
            <p className="text-[11px] text-[var(--text-secondary)]">
              {device.sdb_available
                ? "Inventario real verificado por SDB + estado en vivo REST. Abre, cierra o desinstala paquetes WGT."
                : "Estado en vivo vía Samsung REST/WebSocket. Activa Developer Mode (SDB) hacia tu servidor Docker para desinstalar."}
            </p>
          </div>
        </div>

        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="inline-flex w-fit rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-0.5 text-xs">
            {(
              [
                ["all", "Todas"],
                ["favorites", "Favoritas"],
                ["running", "Abiertas"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFilter(key)}
                className={`cursor-pointer touch-manipulation rounded-lg px-3.5 py-1.5 font-medium transition ${
                  filter === key
                    ? "bg-blue-600 text-white"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <div className="relative flex-1 md:w-56">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Buscar app o package ID..."
                className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] py-2 pr-3 pl-8 text-xs outline-none focus:border-[var(--accent-primary)]"
              />
            </div>

            <button
              type="button"
              onClick={onRefresh}
              disabled={loading}
              title="Actualizar estado de aplicaciones"
              className="remote-btn h-9 px-3 text-xs"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </div>

        {/* Grid de tarjetas visuales */}
        {loading && apps.length === 0 ? (
          <div className="mt-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div
                key={idx}
                className="h-36 animate-pulse rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)]"
              />
            ))}
          </div>
        ) : filteredApps.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-[var(--border-strong)] px-4 py-8 text-center text-sm text-[var(--text-secondary)]">
            No se encontraron aplicaciones con ese filtro.
          </div>
        ) : (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {filteredApps.map((app) => {
              const isBusy = busyAppKey === app.app_key;
              return (
                <article
                  key={app.app_key}
                  className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border p-4 transition hover:border-[var(--border-strong)]"
                  style={{
                    background: "var(--bg-elevated)",
                    borderColor: app.visible
                      ? `${app.accent}88`
                      : app.running
                        ? "rgba(245, 158, 11, 0.45)"
                        : "var(--border-subtle)",
                    boxShadow: app.visible ? `0 10px 30px -16px ${app.accent}` : undefined,
                  }}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-3">
                      <AppIcon app={app} size="md" />

                      <div className="min-w-0">
                        <h3 className="truncate text-sm font-bold">{app.name}</h3>
                        <p className="text-[11px] text-[var(--text-secondary)]">
                          {app.category}
                          {app.version ? ` · v${app.version}` : ""}
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => onToggleFavorite(app)}
                      title={app.favorite ? "Quitar de favoritas" : "Marcar como favorita"}
                      aria-label={app.favorite ? `Quitar ${app.name} de favoritas` : `Marcar ${app.name} como favorita`}
                      className={`flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-lg transition ${
                        app.favorite
                          ? "bg-amber-500/15 text-amber-500"
                          : "text-[var(--text-muted)] hover:bg-[var(--bg-subtle)]"
                      }`}
                    >
                      <Star className={`h-3.5 w-3.5 ${app.favorite ? "fill-current" : ""}`} />
                    </button>
                  </div>

                  {/* Estado en vivo + acciones */}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                        app.visible
                          ? "bg-emerald-500/15 text-emerald-500"
                          : app.running
                            ? "bg-amber-500/15 text-amber-500"
                            : "bg-[var(--bg-subtle)] text-[var(--text-secondary)]"
                      }`}
                    >
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${
                          app.visible
                            ? "animate-pulse bg-emerald-500"
                            : app.running
                              ? "bg-amber-500"
                              : "bg-slate-400"
                        }`}
                      />
                      {app.visible
                        ? "En pantalla"
                        : app.running
                          ? "En 2.º plano"
                          : "Cerrada"}
                    </span>

                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={!device.online || isBusy || !app.can_launch}
                        onClick={() => onLaunch(app)}
                        className="inline-flex cursor-pointer touch-manipulation items-center gap-1 rounded-xl bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-45"
                      >
                        {isBusy ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Play className="h-3.5 w-3.5 fill-current" />
                        )}
                        Abrir
                      </button>

                      {app.can_close && (
                        <button
                          type="button"
                          disabled={!device.online || isBusy}
                          onClick={() => onClose(app)}
                          title="Cerrar aplicación en el TV"
                          className={`inline-flex cursor-pointer touch-manipulation items-center gap-1 rounded-xl border px-2.5 py-1.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-45 ${
                            app.running
                              ? "border-amber-500/45 bg-amber-500/15 text-amber-500 hover:bg-amber-500/25"
                              : "border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                          }`}
                        >
                          <Square className="h-3 w-3 fill-current" />
                          Cerrar
                        </button>
                      )}

                      <button
                        type="button"
                        disabled={!device.online || isBusy || !app.can_uninstall || !app.package_id}
                        onClick={() => onRequestUninstall(app)}
                        title={
                          app.can_uninstall && app.package_id
                            ? `Desinstalar ${app.name} (paquete ${app.package_id})`
                            : !device.sdb_available
                              ? "Requiere Developer Mode (SDB :26101) apuntando a este servidor"
                              : "Aplicación protegida del sistema (org.tizen.*)"
                        }
                        aria-label={`Desinstalar ${app.name}`}
                        className={`inline-flex h-8 w-8 cursor-pointer touch-manipulation items-center justify-center rounded-xl border transition disabled:cursor-not-allowed disabled:opacity-35 ${
                          app.can_uninstall && app.package_id
                            ? "border-red-500/35 bg-red-500/10 text-red-500 hover:bg-red-500/20"
                            : "border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-muted)]"
                        }`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
