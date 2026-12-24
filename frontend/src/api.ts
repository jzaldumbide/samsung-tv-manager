import type {
  ActionLog,
  ActionResult,
  AuthStatus,
  Device,
  HealthInfo,
  PairResult,
  ScanResult,
  TvApp,
} from "./types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-Requested-With": "SmartTVManager",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `Error HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>("/health"),

  authStatus: () => request<AuthStatus>("/auth/status"),

  authLogin: (pin: string) =>
    request<AuthStatus>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ pin }),
    }),

  authLogout: () => request<AuthStatus>("/auth/logout", { method: "POST" }),

  listDevices: (checkOnline = true) =>
    request<Device[]>(`/devices?check_online=${checkOnline ? "true" : "false"}`),

  scanLan: (subnet?: string, includeSubnetProbe = true) =>
    request<ScanResult>("/devices/scan", {
      method: "POST",
      body: JSON.stringify({
        subnet: subnet || null,
        include_subnet_probe: includeSubnetProbe,
      }),
    }),

  addDevice: (ip: string, alias?: string) =>
    request<Device>("/devices", {
      method: "POST",
      body: JSON.stringify({ ip, alias: alias || null }),
    }),

  updateAlias: (deviceId: string, alias: string | null) =>
    request<Device>(`/devices/${deviceId}`, {
      method: "PATCH",
      body: JSON.stringify({ alias }),
    }),

  deleteDevice: (deviceId: string) =>
    request<{ deleted: boolean }>(`/devices/${deviceId}`, { method: "DELETE" }),

  pairDevice: (deviceId: string, forceNewToken = false) =>
    request<PairResult>(`/devices/${deviceId}/pair`, {
      method: "POST",
      body: JSON.stringify({ timeout_seconds: 35, force_new_token: forceNewToken }),
    }),

  unpairDevice: (deviceId: string) =>
    request<{ unpaired: boolean }>(`/devices/${deviceId}/pair`, {
      method: "DELETE",
    }),

  wakeDevice: (deviceId: string) =>
    request<ActionResult>(`/devices/${deviceId}/wake`, { method: "POST" }),

  listApps: (deviceId: string, includeSystem = false, includeSdb = true) =>
    request<TvApp[]>(
      `/devices/${deviceId}/apps?include_system=${includeSystem}&include_sdb=${includeSdb}`
    ),

  updateAppPrefs: (
    deviceId: string,
    appKey: string,
    prefs: { favorite?: boolean }
  ) =>
    request<{ app_key: string; favorite: boolean }>(
      `/devices/${deviceId}/apps/${encodeURIComponent(appKey)}/prefs`,
      {
        method: "PATCH",
        body: JSON.stringify(prefs),
      }
    ),

  launchApp: (
    deviceId: string,
    payload: { app_key?: string; rest_id?: string | null; sdb_app_id?: string | null }
  ) =>
    request<ActionResult>(`/devices/${deviceId}/apps/launch`, {
      method: "POST",
      body: JSON.stringify({ ...payload, method: "auto" }),
    }),

  closeApp: (
    deviceId: string,
    payload: { app_key?: string; rest_id?: string | null; sdb_app_id?: string | null }
  ) =>
    request<ActionResult>(`/devices/${deviceId}/apps/close`, {
      method: "POST",
      body: JSON.stringify({ ...payload, method: "auto" }),
    }),

  closeBackgroundApps: (deviceId: string) =>
    request<ActionResult>(`/devices/${deviceId}/apps/close-background`, {
      method: "POST",
    }),

  uninstallApp: (
    deviceId: string,
    payload: {
      package_id: string;
      sdb_app_id?: string | null;
      app_name?: string;
      confirm: boolean;
    }
  ) =>
    request<ActionResult>(`/devices/${deviceId}/apps/uninstall`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  sendRemoteKey: (deviceId: string, key: string, times = 1) =>
    request<ActionResult>(`/devices/${deviceId}/remote/key`, {
      method: "POST",
      body: JSON.stringify({ key, times }),
    }),

  sendRemoteText: (deviceId: string, text: string) =>
    request<ActionResult>(`/devices/${deviceId}/remote/text`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),

  listLogs: (deviceId?: string, limit = 40) =>
    request<ActionLog[]>(
      `/logs?limit=${limit}${deviceId ? `&device_id=${encodeURIComponent(deviceId)}` : ""}`
    ),
};
