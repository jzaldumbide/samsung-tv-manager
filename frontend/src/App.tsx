import { useCallback, useEffect, useState } from "react";
import { Activity, Gamepad2, LayoutGrid, Lock, Tv } from "lucide-react";
import { api } from "./api";
import { AddDeviceDialog } from "./components/AddDeviceDialog";
import { ConfirmDialog } from "./components/ConfirmDialog";
import { DeviceBar } from "./components/DeviceBar";
import { DiagnosticsPanel } from "./components/DiagnosticsPanel";
import { MediaHub } from "./components/MediaHub";
import { PairingBanner } from "./components/PairingBanner";
import { PinGate } from "./components/PinGate";
import { RemoteControl } from "./components/RemoteControl";
import { ThemeToggle } from "./components/ThemeToggle";
import { UninstallDialog } from "./components/UninstallDialog";
import type { ActionLog, AuthStatus, Device, TvApp } from "./types";

type Tab = "hub" | "remote" | "diagnostics";

interface Toast {
  ok: boolean;
  text: string;
}

export function App() {
  const [auth, setAuth] = useState<AuthStatus | null>(null);
  const [pinLoading, setPinLoading] = useState(false);
  const [pinError, setPinError] = useState<string | null>(null);

  const [devices, setDevices] = useState<Device[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [apps, setApps] = useState<TvApp[]>([]);
  const [logs, setLogs] = useState<ActionLog[]>([]);
  const [tab, setTab] = useState<Tab>("hub");
  const [includeSystem, setIncludeSystem] = useState(false);

  const [scanning, setScanning] = useState(false);
  const [loadingApps, setLoadingApps] = useState(false);
  const [pairing, setPairing] = useState(false);
  const [busyAppKey, setBusyAppKey] = useState<string | null>(null);
  const [sendingKey, setSendingKey] = useState<string | null>(null);

  const [addOpen, setAddOpen] = useState(false);
  const [addLoading, setAddLoading] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  const [uninstallTarget, setUninstallTarget] = useState<TvApp | null>(null);
  const [uninstalling, setUninstalling] = useState(false);
  const [uninstallError, setUninstallError] = useState<string | null>(null);

  const [confirmState, setConfirmState] = useState<{
    title: string;
    description: string;
    confirmLabel: string;
    action: () => Promise<void>;
  } | null>(null);

  const [toast, setToast] = useState<Toast | null>(null);

  const showToast = useCallback((text: string, ok = true) => {
    setToast({ text, ok });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4200);
    return () => clearTimeout(t);
  }, [toast]);

  // Verifica si el servidor LAN tiene PIN habilitado
  useEffect(() => {
    void api
      .authStatus()
      .then((status) => setAuth(status))
      .catch(() => setAuth({ pin_required: false, authenticated: true }));
  }, []);

  const isUnlocked = auth !== null && (!auth.pin_required || auth.authenticated);

  const selectedDevice = devices.find((d) => d.id === selectedId) ?? null;

  const refreshDevices = useCallback(async () => {
    if (!isUnlocked) return;
    try {
      const list = await api.listDevices(true);
      setDevices(list);
      setSelectedId((prev) =>
        prev && list.some((d) => d.id === prev) ? prev : list[0]?.id ?? null
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error cargando televisores.", false);
    }
  }, [isUnlocked, showToast]);

  const refreshAppsAndLogs = useCallback(
    async (deviceId: string, sys = includeSystem) => {
      if (!isUnlocked) return;
      setLoadingApps(true);
      try {
        const [appList, logList] = await Promise.all([
          api.listApps(deviceId, sys, true),
          api.listLogs(deviceId, 40),
        ]);
        setApps(appList);
        setLogs(logList);
      } catch (err) {
        showToast(err instanceof Error ? err.message : "No se pudieron cargar las apps.", false);
      } finally {
        setLoadingApps(false);
      }
    },
    [includeSystem, isUnlocked, showToast]
  );

  useEffect(() => {
    if (isUnlocked) void refreshDevices();
  }, [isUnlocked, refreshDevices]);

  useEffect(() => {
    if (!isUnlocked || !selectedId) {
      setApps([]);
      return;
    }
    void refreshAppsAndLogs(selectedId, includeSystem);
  }, [isUnlocked, selectedId, includeSystem, refreshAppsAndLogs]);

  // Refresco suave de estado cada 10s en el Media Hub
  useEffect(() => {
    if (!isUnlocked || !selectedId || !selectedDevice?.online || tab !== "hub") return;
    const timer = setInterval(() => {
      void api
        .listApps(selectedId, false, false)
        .then((fresh) => {
          setApps((prev) => {
            if (prev.length === 0) return fresh;
            const byKey = new Map(fresh.map((a) => [a.app_key, a]));
            return prev.map((item) => {
              const updated = byKey.get(item.app_key);
              return updated
                ? { ...item, running: updated.running, visible: updated.visible }
                : item;
            });
          });
        })
        .catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
  }, [isUnlocked, selectedId, selectedDevice?.online, tab]);

  const handlePinSubmit = async (pin: string) => {
    setPinLoading(true);
    setPinError(null);
    try {
      const next = await api.authLogin(pin);
      setAuth(next);
    } catch (err) {
      setPinError(err instanceof Error ? err.message : "PIN incorrecto.");
    } finally {
      setPinLoading(false);
    }
  };

  const handleLogout = async () => {
    const next = await api.authLogout();
    setAuth(next);
    setDevices([]);
    setApps([]);
  };

  if (auth === null) {
    return (
      <div className="flex min-h-dvh items-center justify-center text-sm text-[var(--text-secondary)]">
        Conectando con Smart TV Manager...
      </div>
    );
  }

  if (auth.pin_required && !auth.authenticated) {
    return <PinGate loading={pinLoading} error={pinError} onSubmit={handlePinSubmit} />;
  }

  const handleScan = async () => {
    setScanning(true);
    try {
      const res = await api.scanLan();
      await refreshDevices();
      const extra =
        res.other_lan_media_devices.length > 0
          ? ` (también detectados ${res.other_lan_media_devices.length} otros dispositivos DIAL/SSDP en LAN)`
          : "";
      showToast(
        `Escaneo completado: ${res.discovered.length} TV(s) Samsung en línea${extra}.`,
        true
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error escaneando la red.", false);
    } finally {
      setScanning(false);
    }
  };

  const handleAddDevice = async (ip: string, alias: string) => {
    setAddLoading(true);
    setAddError(null);
    try {
      const dev = await api.addDevice(ip, alias || undefined);
      await refreshDevices();
      setSelectedId(dev.id);
      setAddOpen(false);
      showToast(`Televisor ${dev.alias || dev.name} agregado correctamente.`);
    } catch (err) {
      setAddError(err instanceof Error ? err.message : "No se pudo agregar el televisor.");
    } finally {
      setAddLoading(false);
    }
  };

  const handlePair = async (forceNewToken = false) => {
    if (!selectedDevice) return;
    setPairing(true);
    try {
      const res = await api.pairDevice(selectedDevice.id, forceNewToken);
      showToast(res.message, res.ok);
      await refreshDevices();
      await refreshAppsAndLogs(selectedDevice.id, includeSystem);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al vincular con el TV.", false);
    } finally {
      setPairing(false);
    }
  };

  const handleLaunch = async (app: TvApp) => {
    if (!selectedDevice) return;
    setBusyAppKey(app.app_key);
    try {
      const res = await api.launchApp(selectedDevice.id, {
        app_key: app.app_key,
        rest_id: app.rest_id,
        sdb_app_id: app.sdb_app_id,
      });
      showToast(res.ok ? `Abriendo ${app.name} (${res.method_used})` : res.message, res.ok);
      await refreshAppsAndLogs(selectedDevice.id, includeSystem);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error abriendo app.", false);
    } finally {
      setBusyAppKey(null);
    }
  };

  const handleClose = async (app: TvApp) => {
    if (!selectedDevice) return;
    setBusyAppKey(app.app_key);
    try {
      const res = await api.closeApp(selectedDevice.id, {
        app_key: app.app_key,
        rest_id: app.rest_id,
        sdb_app_id: app.sdb_app_id,
      });
      showToast(res.message, res.ok);
      await refreshAppsAndLogs(selectedDevice.id, includeSystem);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error cerrando app.", false);
    } finally {
      setBusyAppKey(null);
    }
  };

  const handleCloseBackground = async () => {
    if (!selectedDevice) return;
    setBusyAppKey("__bg__");
    try {
      const res = await api.closeBackgroundApps(selectedDevice.id);
      showToast(res.message, res.ok);
      await refreshAppsAndLogs(selectedDevice.id, includeSystem);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error limpiando segundo plano.", false);
    } finally {
      setBusyAppKey(null);
    }
  };

  const handleUninstall = async (app: TvApp) => {
    if (!selectedDevice || !app.package_id) return;
    setUninstalling(true);
    setUninstallError(null);
    try {
      const res = await api.uninstallApp(selectedDevice.id, {
        package_id: app.package_id,
        sdb_app_id: app.sdb_app_id,
        app_name: app.name,
        confirm: true,
      });
      if (res.ok) {
        setUninstallTarget(null);
        showToast(res.message, true);
        await refreshAppsAndLogs(selectedDevice.id, includeSystem);
      } else {
        setUninstallError(res.message);
        showToast(res.message, false);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Error desinstalando aplicación.";
      setUninstallError(msg);
      showToast(msg, false);
    } finally {
      setUninstalling(false);
    }
  };

  const handleToggleFavorite = async (app: TvApp) => {
    if (!selectedDevice) return;
    const nextVal = !app.favorite;
    setApps((prev) =>
      prev.map((item) => (item.app_key === app.app_key ? { ...item, favorite: nextVal } : item))
    );
    try {
      await api.updateAppPrefs(selectedDevice.id, app.app_key, { favorite: nextVal });
    } catch {
      await refreshAppsAndLogs(selectedDevice.id, includeSystem);
    }
  };

  const handleSendKey = async (key: string) => {
    if (!selectedDevice) return;
    setSendingKey(key);
    try {
      const res = await api.sendRemoteKey(selectedDevice.id, key);
      if (!res.ok) showToast(res.message, false);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error enviando tecla.", false);
    } finally {
      setSendingKey(null);
    }
  };

  const handleSendText = async (text: string) => {
    if (!selectedDevice) return;
    const res = await api.sendRemoteText(selectedDevice.id, text);
    showToast(res.message, res.ok);
  };

  const handleWake = async (dev: Device) => {
    try {
      const res = await api.wakeDevice(dev.id);
      showToast(res.message, res.ok);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error enviando WoL.", false);
    }
  };

  const remoteNode = selectedDevice && (
    <RemoteControl
      device={selectedDevice}
      sendingKey={sendingKey}
      onSendKey={(k) => void handleSendKey(k)}
      onSendText={handleSendText}
      onPair={() => void handlePair(false)}
      onRequestPower={() =>
        setConfirmState({
          title: `¿Apagar ${selectedDevice.alias || selectedDevice.name}?`,
          description: "Se enviará el comando KEY_POWER al televisor seleccionado.",
          confirmLabel: "Apagar TV",
          action: async () => {
            await handleSendKey("KEY_POWER");
            showToast("Comando de apagado enviado.");
          },
        })
      }
    />
  );

  return (
    <div className="mx-auto max-w-7xl px-3.5 pt-4 pb-[calc(5.5rem+env(safe-area-inset-bottom))] sm:px-6 lg:px-8 lg:py-6">
      {/* Encabezado */}
      <header className="mb-4 flex items-center justify-between gap-3 sm:mb-5">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-600/25 sm:h-11 sm:w-11">
            <Tv className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <h1 className="truncate text-base font-bold tracking-tight sm:text-lg">
              Samsung TV Manager
            </h1>
            <p className="truncate text-[11px] text-[var(--text-secondary)] sm:text-xs">
              Smart Home Media Hub &amp; Control Remoto Visual
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {/* Navegación superior visible en desktop/tablet grande */}
          {selectedDevice && (
            <nav
              aria-label="Vistas principales"
              className="hidden rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-1 text-xs lg:inline-flex"
            >
              <button
                type="button"
                onClick={() => setTab("hub")}
                className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition ${
                  tab !== "diagnostics"
                    ? "bg-blue-600 text-white"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
                Media Hub
              </button>
              <button
                type="button"
                onClick={() => setTab("diagnostics")}
                className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition ${
                  tab === "diagnostics"
                    ? "bg-blue-600 text-white"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
                Diagnóstico
              </button>
            </nav>
          )}
          {auth.pin_required && (
            <button
              type="button"
              onClick={() => void handleLogout()}
              title="Bloquear sesión"
              aria-label="Bloquear sesión"
              className="remote-btn h-9 w-9 rounded-xl"
            >
              <Lock className="h-4 w-4" />
            </button>
          )}
          <ThemeToggle />
        </div>
      </header>

      {/* Selector multi-TV */}
      <DeviceBar
        devices={devices}
        selectedId={selectedId}
        scanning={scanning}
        onSelect={setSelectedId}
        onScan={handleScan}
        onOpenAdd={() => {
          setAddError(null);
          setAddOpen(true);
        }}
        onWake={handleWake}
      />

      {/* Contenido del televisor seleccionado */}
      {selectedDevice && (
        <main className="mt-4 space-y-4 sm:mt-5 sm:space-y-5">
          <PairingBanner
            device={selectedDevice}
            pairing={pairing}
            onPair={() => void handlePair(false)}
          />

          {tab === "diagnostics" ? (
            <DiagnosticsPanel
              device={selectedDevice}
              apps={apps}
              logs={logs}
              includeSystem={includeSystem}
              onToggleSystem={setIncludeSystem}
              onUpdateAlias={async (alias) => {
                await api.updateAlias(selectedDevice.id, alias || null);
                await refreshDevices();
                showToast("Alias actualizado.");
              }}
              onPairForce={() => void handlePair(true)}
              onRequestUnpair={() =>
                setConfirmState({
                  title: "Desvincular televisor",
                  description:
                    "Se borrará el token local guardado. La próxima vez que vincules este TV deberás aprobarlo nuevamente en pantalla.",
                  confirmLabel: "Desvincular",
                  action: async () => {
                    await api.unpairDevice(selectedDevice.id);
                    await refreshDevices();
                    showToast("Token local eliminado.");
                  },
                })
              }
              onRequestDelete={() =>
                setConfirmState({
                  title: `Eliminar ${selectedDevice.alias || selectedDevice.name}`,
                  description:
                    "Se eliminará de la base de datos local de Smart TV Manager (no afecta nada en el televisor).",
                  confirmLabel: "Eliminar",
                  action: async () => {
                    await api.deleteDevice(selectedDevice.id);
                    await refreshDevices();
                    showToast("Televisor eliminado de la lista local.");
                  },
                })
              }
              onRequestUninstall={(app) => {
                setUninstallError(null);
                setUninstallTarget(app);
              }}
            />
          ) : (
            <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_310px]">
              {/* En móvil se oculta MediaHub si está en pestaña 'remote'; en desktop siempre se ve */}
              <div className={tab === "remote" ? "hidden lg:block" : "block"}>
                <MediaHub
                  device={selectedDevice}
                  apps={apps}
                  loading={loadingApps}
                  busyAppKey={busyAppKey}
                  onRefresh={() => void refreshAppsAndLogs(selectedDevice.id, includeSystem)}
                  onLaunch={(app) => void handleLaunch(app)}
                  onClose={(app) => void handleClose(app)}
                  onCloseBackground={() => void handleCloseBackground()}
                  onToggleFavorite={(app) => void handleToggleFavorite(app)}
                  onRequestUninstall={(app) => {
                    setUninstallError(null);
                    setUninstallTarget(app);
                  }}
                />
              </div>

              {/* En móvil el control remoto tiene su propia pestaña full-width; en desktop es sidebar sticky */}
              <div
                className={
                  tab === "remote"
                    ? "mx-auto w-full max-w-md lg:sticky lg:top-5 lg:max-w-none lg:self-start"
                    : "hidden lg:sticky lg:top-5 lg:block lg:self-start"
                }
              >
                {remoteNode}
              </div>
            </div>
          )}
        </main>
      )}

      {/* Barra inferior táctil en móvil/tablet (< lg) */}
      {selectedDevice && (
        <nav
          aria-label="Navegación móvil"
          className="mobile-nav-glass fixed inset-x-0 bottom-0 z-40 grid grid-cols-3 lg:hidden"
        >
          {(
            [
              ["hub", "Apps", LayoutGrid],
              ["remote", "Control", Gamepad2],
              ["diagnostics", "Diagnóstico", Activity],
            ] as const
          ).map(([id, label, Icon]) => {
            const active = tab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setTab(id)}
                className={`flex cursor-pointer touch-manipulation flex-col items-center justify-center gap-1 py-2.5 text-[11px] font-semibold transition ${
                  active ? "text-blue-500" : "text-[var(--text-secondary)]"
                }`}
              >
                <Icon className="h-5 w-5" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      )}

      {/* Toast flotante (por encima de la barra móvil) */}
      {toast && (
        <div
          role="status"
          aria-live="polite"
          className={`fixed right-4 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] left-4 z-50 mx-auto max-w-md rounded-xl border px-4 py-3 text-xs font-medium shadow-xl backdrop-blur-md lg:right-5 lg:bottom-5 lg:left-auto ${
            toast.ok
              ? "border-emerald-500/40 bg-slate-900/92 text-emerald-300"
              : "border-red-500/40 bg-slate-900/92 text-red-300"
          }`}
        >
          {toast.text}
        </div>
      )}

      <AddDeviceDialog
        open={addOpen}
        loading={addLoading}
        error={addError}
        onClose={() => setAddOpen(false)}
        onSubmit={handleAddDevice}
      />

      <ConfirmDialog
        open={confirmState !== null}
        title={confirmState?.title ?? ""}
        description={confirmState?.description ?? ""}
        confirmLabel={confirmState?.confirmLabel ?? "Confirmar"}
        onCancel={() => setConfirmState(null)}
        onConfirm={() => {
          const act = confirmState?.action;
          setConfirmState(null);
          if (act) void act();
        }}
      />

      <UninstallDialog
        device={selectedDevice}
        app={uninstallTarget}
        loading={uninstalling}
        error={uninstallError}
        onCancel={() => {
          if (!uninstalling) {
            setUninstallTarget(null);
            setUninstallError(null);
          }
        }}
        onConfirm={handleUninstall}
      />
    </div>
  );
}

export default App;
