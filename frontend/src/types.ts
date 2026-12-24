export interface Device {
  id: string;
  ip: string;
  name: string;
  alias: string | null;
  brand: string;
  model_name: string | null;
  model_code: string | null;
  os_name: string | null;
  resolution: string | null;
  api_version: string | null;
  online: boolean;
  paired: boolean;
  token_auth_support: boolean;
  remote_available: boolean;
  ime_synced_support: boolean;
  developer_mode: boolean;
  sdb_available: boolean;
  port_8002_open: boolean;
  wol_available: boolean;
  last_seen_at: string | null;
  capabilities: Record<string, unknown>;
}

export interface ScanResult {
  discovered: Device[];
  ssdp_candidates: string[];
  other_lan_media_devices: { ip: string; hint: string }[];
}

export interface TvApp {
  app_key: string;
  name: string;
  rest_id: string | null;
  sdb_app_id: string | null;
  package_id: string | null;
  category: string;
  accent: string;
  monogram: string;
  icon_url?: string | null;
  version: string | null;
  running: boolean;
  visible: boolean;
  installed: boolean;
  is_system: boolean;
  favorite: boolean;
  can_launch: boolean;
  can_close: boolean;
  can_uninstall: boolean;
  source: string;
}

export interface ActionResult {
  ok: boolean;
  message: string;
  method_used: string | null;
  running?: boolean | null;
  visible?: boolean | null;
  details?: Record<string, unknown>;
}

export interface PairResult {
  ok: boolean;
  paired: boolean;
  protocol: string | null;
  message: string;
}

export interface ActionLog {
  id: number;
  device_id: string | null;
  action: string;
  target: string | null;
  method: string | null;
  ok: boolean;
  message: string;
  created_at: string;
}

export interface HealthInfo {
  status: string;
  default_subnet: string;
  client_name: string;
  sdb_installed: boolean;
  pin_required?: boolean;
}

export interface AuthStatus {
  pin_required: boolean;
  authenticated: boolean;
}
