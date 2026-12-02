/* eslint-disable */
// GENERADO por contracts/ts/scripts/gen.mjs desde contracts/schema/v1. No editar.

/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskOutcome".
 */
export type TaskOutcome = "completed" | "failed" | "cancelled";
/**
 * Niveles del blueprint (sec. 7.2).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Risk".
 */
export type Risk = "R0" | "R1" | "R2" | "R3";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "P0" | "P1" | "P2" | "P3";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Decision".
 */
export type Decision = "approved" | "denied" | "expired";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ModuleState".
 */
export type ModuleState = "starting" | "ready" | "degraded" | "failed" | "disabled";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PolicyDecision".
 */
export type PolicyDecision = "allow" | "ask" | "deny";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ReasoningLevel".
 */
export type ReasoningLevel = "low" | "medium" | "high";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Source".
 */
export type Source = "core" | "kernel" | "voice" | "bridge" | "hud" | "agent";
/**
 * Estados del blueprint (sec. 4.2) más paused y cancelling, que pide la
 * autorización de construcción (pausar, reanudar y cancelar tareas largas).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskState".
 */
export type TaskState =
  | "received"
  | "interpreting"
  | "planning"
  | "awaiting_approval"
  | "running"
  | "waiting_input"
  | "paused"
  | "cancelling"
  | "completed"
  | "failed"
  | "cancelled";
/**
 * Estado real de una herramienta según el Tool Registry del núcleo. Nunca se inventa.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolStatus".
 */
export type ToolStatus = "available" | "partial" | "in_development" | "unavailable";
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Kind".
 */
export type Kind = "event" | "request" | "response" | "error";

export interface AllContracts {
  AgendaAdd?: AgendaAdd;
  AgendaEvent?: AgendaEvent;
  AgendaItemRef?: AgendaItemRef;
  AgendaSnapshot?: AgendaSnapshot;
  AgendaTodo?: AgendaTodo;
  AgentEnd?: AgentEnd;
  AgentStart?: AgentStart;
  AmbientWeather?: AmbientWeather;
  AppInfo?: AppInfo;
  AppLaunch?: AppLaunch;
  AudioLevel?: AudioLevel;
  AudioSet?: AudioSet;
  AudioState?: AudioState;
  BridgeAppsList?: BridgeAppsList;
  BridgeDiagnosis?: BridgeDiagnosis;
  BridgeDisplayList?: BridgeDisplayList;
  BridgeDisplays?: BridgeDisplays;
  BridgeFullscreen?: BridgeFullscreen;
  BridgeProcessList?: BridgeProcessList;
  BridgeSecurityStatus?: BridgeSecurityStatus;
  BridgeServicesList?: BridgeServicesList;
  BridgeStartupList?: BridgeStartupList;
  BridgeSystemHistory?: BridgeSystemHistory;
  BridgeSystemInfo?: BridgeSystemInfo;
  BridgeUpdatesList?: BridgeUpdatesList;
  BridgeWindows?: BridgeWindows;
  BridgeWindowsList?: BridgeWindowsList;
  BrowserOpenUrl?: BrowserOpenUrl;
  BrowserPlayFirstResult?: BrowserPlayFirstResult;
  BusSubscribe?: BusSubscribe;
  BusSubscribed?: BusSubscribed;
  ClipboardGetResult?: ClipboardGetResult;
  ClipboardSet?: ClipboardSet;
  ConfirmRequest?: ConfirmRequest;
  ConfirmResolve?: ConfirmResolve;
  ConfirmRespond?: ConfirmRespond;
  ConversationDelta?: ConversationDelta;
  ConversationMessage?: ConversationMessage;
  CoolingDevice?: CoolingDevice;
  Decision?: Decision;
  DefenderStatus?: DefenderStatus;
  DiagnosticFinding?: DiagnosticFinding;
  DiskInfo?: DiskInfo;
  Display?: Display;
  DisplayConfigEntry?: DisplayConfigEntry;
  DisplaySet?: DisplaySet;
  Empty?: Empty;
  ErrorPayload?: ErrorPayload;
  FileEntry?: FileEntry;
  FilesList?: FilesList;
  FilesListResult?: FilesListResult;
  FilesMove?: FilesMove;
  FilesMoveResult?: FilesMoveResult;
  FilesRead?: FilesRead;
  FilesReadResult?: FilesReadResult;
  FilesSearch?: FilesSearch;
  FilesWrite?: FilesWrite;
  FilesWriteResult?: FilesWriteResult;
  FirewallProfileStatus?: FirewallProfileStatus;
  GameAnalysis?: GameAnalysis;
  GameCommand?: GameCommand;
  GameComment?: GameComment;
  GameEnded?: GameEnded;
  GameError?: GameError;
  GameHint?: GameHint;
  GameMove?: GameMove;
  GameMoveInfo?: GameMoveInfo;
  GameStarted?: GameStarted;
  GameThinking?: GameThinking;
  GameUndo?: GameUndo;
  GpuInfo?: GpuInfo;
  HistoryPoint?: HistoryPoint;
  HistoryQuery?: HistoryQuery;
  HudCommand?: HudCommand;
  HudCommandAccepted?: HudCommandAccepted;
  HudReady?: HudReady;
  HudSkip?: HudSkip;
  InputClick?: InputClick;
  InputKeys?: InputKeys;
  InputText?: InputText;
  KernelReady?: KernelReady;
  LlmRequestEnd?: LlmRequestEnd;
  LlmRequestStart?: LlmRequestStart;
  MediaNowPlaying?: MediaNowPlaying;
  MediaSpectrum?: MediaSpectrum;
  ModelFallback?: ModelFallback;
  ModelProvider?: ModelProvider;
  ModuleState?: ModuleState;
  ModuleStatus?: ModuleStatus;
  NewsChanged?: NewsChanged;
  NewsFeedback?: NewsFeedback;
  NewsItem?: NewsItem;
  NewsList?: NewsList;
  NewsListRequest?: NewsListRequest;
  NotifyDismiss?: NotifyDismiss;
  NotifyPost?: NotifyPost;
  OcrLine?: OcrLine;
  PolicyChanged?: PolicyChanged;
  PolicyDecision?: PolicyDecision;
  PolicyListResult?: PolicyListResult;
  PolicyRule?: PolicyRule;
  PolicySet?: PolicySet;
  PowerActionRequest?: PowerActionRequest;
  Prefs?: Prefs;
  PrefsChanged?: PrefsChanged;
  PresenceFiller?: PresenceFiller;
  PresenceProactive?: PresenceProactive;
  PresenceState?: PresenceState;
  PrivacyEgress?: PrivacyEgress;
  ProactiveSource?: ProactiveSource;
  ProcInfo?: ProcInfo;
  ProcessKill?: ProcessKill;
  ReasoningLevel?: ReasoningLevel;
  Rect?: Rect;
  Risk?: Risk;
  SceneEvent?: SceneEvent;
  ScreenCapture?: ScreenCapture;
  ScreenCaptureResult?: ScreenCaptureResult;
  ScreenOcr?: ScreenOcr;
  ScreenOcrResult?: ScreenOcrResult;
  Sensitivity?: Sensitivity;
  ServiceInfo?: ServiceInfo;
  ServicesQuery?: ServicesQuery;
  SessionHello?: SessionHello;
  SessionWelcome?: SessionWelcome;
  Source?: Source;
  StartupEntry?: StartupEntry;
  StartupSet?: StartupSet;
  SystemAlert?: SystemAlert;
  SystemCooling?: SystemCooling;
  SystemIdle?: SystemIdle;
  SystemMetrics?: SystemMetrics;
  SystemNetwork?: SystemNetwork;
  SystemPower?: SystemPower;
  SystemStatus?: SystemStatus;
  Task?: Task;
  TaskCancel?: TaskCancel;
  TaskCancelResult?: TaskCancelResult;
  TaskEnd?: TaskEnd;
  TaskError?: TaskError;
  TaskEvent?: TaskEvent;
  TaskList?: TaskList;
  TaskLog?: TaskLog;
  TaskOutcome?: TaskOutcome;
  TaskState?: TaskState;
  ToolChanged?: ToolChanged;
  ToolInfo?: ToolInfo;
  ToolListResult?: ToolListResult;
  ToolStatus?: ToolStatus;
  ToolTry?: ToolTry;
  ToolTryResult?: ToolTryResult;
  TtsEnd?: TtsEnd;
  TtsStart?: TtsStart;
  UpdateInfo?: UpdateInfo;
  VoiceListenEnd?: VoiceListenEnd;
  VoiceListenStart?: VoiceListenStart;
  VoiceWake?: VoiceWake;
  WindowClose?: WindowClose;
  WindowCloseResult?: WindowCloseResult;
  WindowInfo?: WindowInfo;
  WindowRect?: WindowRect;
  WindowTarget?: WindowTarget;
  Kind?: Kind;
  Envelope?: Envelope;
}
/**
 * Alta de evento (con `start`) o pendiente (con `due` opcional). Queda local (P1).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgendaAdd".
 */
export interface AgendaAdd {
  kind: "event" | "todo";
  title: string;
  start?: number | null;
  end?: number | null;
  location?: string | null;
  due?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgendaEvent".
 */
export interface AgendaEvent {
  id: string;
  title: string;
  start: number;
  end?: number | null;
  location?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgendaItemRef".
 */
export interface AgendaItemRef {
  id: string;
}
/**
 * Estado completo de agenda y pendientes; se reenvía entero al cambiar (P1).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgendaSnapshot".
 */
export interface AgendaSnapshot {
  events: AgendaEvent[];
  todos: AgendaTodo[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgendaTodo".
 */
export interface AgendaTodo {
  id: string;
  text: string;
  due?: number | null;
  done?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgentEnd".
 */
export interface AgentEnd {
  agent_id: string;
  outcome: TaskOutcome;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AgentStart".
 */
export interface AgentStart {
  agent_id: string;
  label: string;
  task_id?: string | null;
}
/**
 * Clima. Pedirlo a un proveedor externo envía la ubicación (P1): solo con permiso de ale.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AmbientWeather".
 */
export interface AmbientWeather {
  place: string;
  temp_c: number;
  condition: "clear" | "clouds" | "rain" | "storm" | "snow" | "fog";
  high_c?: number | null;
  low_c?: number | null;
  updated_at: number;
  source: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AppInfo".
 */
export interface AppInfo {
  app_id: string;
  name: string;
  aliases?: string[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AppLaunch".
 */
export interface AppLaunch {
  app_id: string;
  display_id?: string | null;
}
/**
 * Nivel medido del audio real (micrófono o voz sintetizada), 0..1.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AudioLevel".
 */
export interface AudioLevel {
  rms: number;
  peak?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AudioSet".
 */
export interface AudioSet {
  volume?: number | null;
  muted?: boolean | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "AudioState".
 */
export interface AudioState {
  volume: number;
  muted: boolean;
  device?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeAppsList".
 */
export interface BridgeAppsList {
  apps: AppInfo[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeDiagnosis".
 */
export interface BridgeDiagnosis {
  findings: DiagnosticFinding[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "DiagnosticFinding".
 */
export interface DiagnosticFinding {
  id: string;
  severity: "info" | "warn" | "crit";
  title: string;
  detail: string;
  suggestion?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeDisplayList".
 */
export interface BridgeDisplayList {
  displays: DisplayConfigEntry[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "DisplayConfigEntry".
 */
export interface DisplayConfigEntry {
  id: string;
  name: string;
  primary: boolean;
  width: number;
  height: number;
  hz: number;
  x: number;
  y: number;
  scale_pct: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeDisplays".
 */
export interface BridgeDisplays {
  displays: Display[];
}
/**
 * Bounds en píxeles físicos de escritorio virtual; scale_factor 1.0 = 100 %.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Display".
 */
export interface Display {
  id: string;
  label?: string | null;
  bounds: Rect;
  work_area?: Rect | null;
  scale_factor: number;
  refresh_hz: number;
  primary: boolean;
  hdr?: boolean | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Rect".
 */
export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeFullscreen".
 */
export interface BridgeFullscreen {
  active: boolean;
  display_id?: string | null;
  app?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeProcessList".
 */
export interface BridgeProcessList {
  processes: ProcInfo[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ProcInfo".
 */
export interface ProcInfo {
  pid: number;
  name: string;
  cpu_pct?: number | null;
  mem_mb: number;
  window_id?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeSecurityStatus".
 */
export interface BridgeSecurityStatus {
  defender: DefenderStatus;
  firewall: FirewallProfileStatus[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "DefenderStatus".
 */
export interface DefenderStatus {
  available: boolean;
  antivirus_enabled?: boolean | null;
  realtime_protection?: boolean | null;
  signatures_up_to_date?: boolean | null;
  signature_age_days?: number | null;
  signatures_updated_at?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FirewallProfileStatus".
 */
export interface FirewallProfileStatus {
  profile: "domain" | "private" | "public";
  enabled?: boolean | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeServicesList".
 */
export interface BridgeServicesList {
  services: ServiceInfo[];
  truncated?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ServiceInfo".
 */
export interface ServiceInfo {
  name: string;
  display_name: string;
  status: "running" | "stopped" | "paused" | "pending";
  start_type: "auto" | "manual" | "disabled" | "unknown";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeStartupList".
 */
export interface BridgeStartupList {
  entries: StartupEntry[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "StartupEntry".
 */
export interface StartupEntry {
  id: string;
  name: string;
  command: string;
  source: "hkcu_run" | "startup_folder";
  enabled: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeSystemHistory".
 */
export interface BridgeSystemHistory {
  points: HistoryPoint[];
  interval_s?: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HistoryPoint".
 */
export interface HistoryPoint {
  t: number;
  cpu?: number | null;
  ram?: number | null;
  gpu?: number | null;
  cpu_temp?: number | null;
  gpu_temp?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeSystemInfo".
 */
export interface BridgeSystemInfo {
  os: string;
  os_build: string;
  cpu: string;
  cores: number;
  ram_total_mb: number;
  ram_free_mb: number;
  gpus: GpuInfo[];
  disks: DiskInfo[];
  uptime_s: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GpuInfo".
 */
export interface GpuInfo {
  name: string;
  vram_total_mb?: number | null;
  vram_used_mb?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "DiskInfo".
 */
export interface DiskInfo {
  name: string;
  total_gb: number;
  free_gb: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeUpdatesList".
 */
export interface BridgeUpdatesList {
  updates: UpdateInfo[];
  error?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "UpdateInfo".
 */
export interface UpdateInfo {
  title: string;
  kb?: string | null;
  severity?: string | null;
  size_mb?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeWindows".
 */
export interface BridgeWindows {
  rects: WindowRect[];
}
/**
 * Ventana ajena: solo geometría por defecto; app solo con permiso.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "WindowRect".
 */
export interface WindowRect {
  handle: string;
  bounds: Rect;
  display_id?: string | null;
  app?: string | null;
  minimized?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BridgeWindowsList".
 */
export interface BridgeWindowsList {
  windows: WindowInfo[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "WindowInfo".
 */
export interface WindowInfo {
  window_id: string;
  app_id?: string | null;
  app_name: string;
  title?: string | null;
  pid: number;
  display_id?: string | null;
  minimized?: boolean;
  focused?: boolean;
  unsaved?: boolean | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BrowserOpenUrl".
 */
export interface BrowserOpenUrl {
  url: string;
  browser?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BrowserPlayFirstResult".
 */
export interface BrowserPlayFirstResult {
  played: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BusSubscribe".
 */
export interface BusSubscribe {
  /**
   * @minItems 1
   * @maxItems 64
   */
  patterns: [string, ...string[]];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "BusSubscribed".
 */
export interface BusSubscribed {
  patterns: string[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ClipboardGetResult".
 */
export interface ClipboardGetResult {
  text: string;
  truncated?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ClipboardSet".
 */
export interface ClipboardSet {
  text: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ConfirmRequest".
 */
export interface ConfirmRequest {
  request_id: string;
  action: string;
  detail: string;
  risk: Risk;
  sensitivity?: Sensitivity | null;
  expires_at?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ConfirmResolve".
 */
export interface ConfirmResolve {
  request_id: string;
  decision: Decision;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ConfirmRespond".
 */
export interface ConfirmRespond {
  request_id: string;
  decision: "approved" | "denied";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ConversationDelta".
 */
export interface ConversationDelta {
  conversation_id: string;
  message_id: string;
  text: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ConversationMessage".
 */
export interface ConversationMessage {
  conversation_id: string;
  message_id: string;
  role: "user" | "assistant" | "system";
  text: string;
  final?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "CoolingDevice".
 */
export interface CoolingDevice {
  id: string;
  label: string;
  kind: "fan" | "pump";
  rpm?: number | null;
  duty_pct?: number | null;
}
/**
 * Cambia resolución y/o frecuencia de un monitor. width y height van juntos; no cambia primario ni orientación.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "DisplaySet".
 */
export interface DisplaySet {
  id: string;
  width?: number | null;
  height?: number | null;
  hz?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Empty".
 */
export interface Empty {}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ErrorPayload".
 */
export interface ErrorPayload {
  code: string;
  message: string;
  module?: string | null;
  details?: {
    [k: string]: string | undefined;
  } | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FileEntry".
 */
export interface FileEntry {
  name: string;
  path: string;
  is_dir: boolean;
  size: number;
  mtime: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesList".
 */
export interface FilesList {
  path: string;
  pattern?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesListResult".
 */
export interface FilesListResult {
  entries: FileEntry[];
  truncated?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesMove".
 */
export interface FilesMove {
  from_path: string;
  to_path: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesMoveResult".
 */
export interface FilesMoveResult {
  path: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesRead".
 */
export interface FilesRead {
  path: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesReadResult".
 */
export interface FilesReadResult {
  text: string;
  truncated?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesSearch".
 */
export interface FilesSearch {
  query: string;
  root?: string | null;
  max?: number;
  modified_after?: number | null;
  modified_before?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesWrite".
 */
export interface FilesWrite {
  path: string;
  text: string;
  overwrite?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "FilesWriteResult".
 */
export interface FilesWriteResult {
  path: string;
  bytes: number;
}
/**
 * Línea principal del motor; eval en centipeones desde el lado de ale (None = mate/sin dato).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameAnalysis".
 */
export interface GameAnalysis {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  depth: number;
  /**
   * @maxItems 32
   */
  pv: string[];
  eval_user?: number | null;
}
/**
 * Orden para el juego desde la voz o el kernel ("caballo a f3", "me rindo"). El HUD responde
 * con game.move / game.error; si no hay partida abierta, game.error con code no_session.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameCommand".
 */
export interface GameCommand {
  game: "chess" | "truco";
  session_id?: string | null;
  text: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameComment".
 */
export interface GameComment {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  text: string;
  mood: "neutral" | "pleased" | "amused" | "impressed" | "concerned" | "triumphant" | "gracious";
  priority: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameEnded".
 */
export interface GameEnded {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  winner: ("user" | "jarvis") | null;
  reason: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameError".
 */
export interface GameError {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  code: string;
  message: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameHint".
 */
export interface GameHint {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  notation: string;
  from_sq?: string | null;
  to_sq?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameMove".
 */
export interface GameMove {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  by: "user" | "jarvis";
  move: GameMoveInfo;
}
/**
 * Jugada en notación del juego (ajedrez: SAN). `state` = posición después (ajedrez: FEN).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameMoveInfo".
 */
export interface GameMoveInfo {
  notation: string;
  from_sq?: string | null;
  to_sq?: string | null;
  piece?: string | null;
  captured?: string | null;
  promotion?: string | null;
  check?: boolean;
  state?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameStarted".
 */
export interface GameStarted {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  user_side: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameThinking".
 */
export interface GameThinking {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  by: "user" | "jarvis";
  active: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "GameUndo".
 */
export interface GameUndo {
  game: "chess" | "truco";
  session_id: string;
  at: number;
  state: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HistoryQuery".
 */
export interface HistoryQuery {
  metric?: ("cpu" | "ram" | "gpu" | "cpu_temp" | "gpu_temp") | null;
  minutes?: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HudCommand".
 */
export interface HudCommand {
  text: string;
  conversation_id?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HudCommandAccepted".
 */
export interface HudCommandAccepted {
  conversation_id: string;
  message_id: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HudReady".
 */
export interface HudReady {
  displays: string[];
  renderer: "webgpu" | "webgl2";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "HudSkip".
 */
export interface HudSkip {
  what?: "opening" | "animation";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "InputClick".
 */
export interface InputClick {
  x: number;
  y: number;
  button?: "left" | "right" | "middle";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "InputKeys".
 */
export interface InputKeys {
  combo: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "InputText".
 */
export interface InputText {
  text: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "KernelReady".
 */
export interface KernelReady {
  version: string;
  modules: ModuleStatus[];
}
/**
 * Estado real de un módulo. El HUD solo muestra módulos listos cuando este evento lo dice.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ModuleStatus".
 */
export interface ModuleStatus {
  module: string;
  status: ModuleState;
  detail?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "LlmRequestEnd".
 */
export interface LlmRequestEnd {
  request_id: string;
  ok: boolean;
  input_tokens?: number | null;
  output_tokens?: number | null;
  cost_usd?: number | null;
  latency_ms?: number | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "LlmRequestStart".
 */
export interface LlmRequestStart {
  request_id: string;
  provider: string;
  model: string;
  purpose: string;
  local: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "MediaNowPlaying".
 */
export interface MediaNowPlaying {
  app: string;
  title?: string | null;
  artist?: string | null;
  playing: boolean;
  position_s?: number | null;
  duration_s?: number | null;
}
/**
 * Solo niveles del audio del sistema (~20 Hz), nunca audio.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "MediaSpectrum".
 */
export interface MediaSpectrum {
  /**
   * @minItems 16
   * @maxItems 16
   */
  bands: [
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number
  ];
}
/**
 * Cambio de proveedor: primer token demorado, error, límite del plan o corte a mitad.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ModelFallback".
 */
export interface ModelFallback {
  phase: "first_token_timeout" | "error" | "mid_stream";
  from: string;
  to?: string | null;
  location?: ("local" | "cloud") | null;
  reason?: string | null;
}
/**
 * Quién está respondiendo este turno (el HUD muestra si es Claude o el modelo local).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ModelProvider".
 */
export interface ModelProvider {
  provider: string;
  model: string;
  location: "local" | "cloud";
  fallback_from?: string[];
  reasons?: {
    [k: string]: string | undefined;
  };
}
/**
 * Hay noticias nuevas en caché. Solo metadatos: el HUD pide news.list.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NewsChanged".
 */
export interface NewsChanged {
  count: number;
  topics: string[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NewsFeedback".
 */
export interface NewsFeedback {
  id: string;
  signal: "like" | "opened" | "more" | "dislike";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NewsItem".
 */
export interface NewsItem {
  id: string;
  title: string;
  url: string;
  source: string;
  topic: string;
  published_at?: string | null;
  why?: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NewsList".
 */
export interface NewsList {
  items: NewsItem[];
  topics: string[];
  errors?: {
    [k: string]: string | undefined;
  };
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NewsListRequest".
 */
export interface NewsListRequest {
  topic?: string | null;
  limit?: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NotifyDismiss".
 */
export interface NotifyDismiss {
  id: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "NotifyPost".
 */
export interface NotifyPost {
  id: string;
  title: string;
  body?: string | null;
  source: string;
  priority?: "low" | "normal" | "high";
  at: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "OcrLine".
 */
export interface OcrLine {
  text: string;
  x: number;
  y: number;
  w: number;
  h: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PolicyChanged".
 */
export interface PolicyChanged {
  rule: PolicyRule;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PolicyRule".
 */
export interface PolicyRule {
  action_type: string;
  label: string;
  risk: Risk;
  decision: PolicyDecision;
  locked?: boolean;
  locked_reason?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PolicyListResult".
 */
export interface PolicyListResult {
  rules: PolicyRule[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PolicySet".
 */
export interface PolicySet {
  action_type: string;
  decision: PolicyDecision;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PowerActionRequest".
 */
export interface PowerActionRequest {
  action: "lock" | "sleep" | "hibernate" | "shutdown" | "restart" | "logoff";
  delay_s?: number | null;
}
/**
 * Preferencias del usuario. En prefs.set solo se mandan los campos a cambiar.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Prefs".
 */
export interface Prefs {
  address_as?: string | null;
  presence_display_id?: string | null;
  reasoning_level?: ReasoningLevel | null;
  weather_city?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PrefsChanged".
 */
export interface PrefsChanged {
  prefs: Prefs;
}
/**
 * Frase de espera hablada mientras el modelo arranca. No forma parte de la respuesta.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PresenceFiller".
 */
export interface PresenceFiller {
  text: string;
  whisper?: boolean;
}
/**
 * Intervención por iniciativa propia (IN-23). `display`: secondary = monitor izquierdo.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PresenceProactive".
 */
export interface PresenceProactive {
  id: string;
  trigger: string;
  text: string;
  urgency: number;
  display: "secondary" | "primary";
  spoken: boolean;
  whisper?: boolean;
  humor?: boolean;
  sources: ProactiveSource[];
  topic?: string;
  grouped?: string[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ProactiveSource".
 */
export interface ProactiveSource {
  kind: string;
  ref: string;
  privacy: "P0" | "P1" | "P2" | "P3";
}
/**
 * Estado real del turno para el núcleo del HUD.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PresenceState".
 */
export interface PresenceState {
  state: "listening" | "thinking" | "speaking" | "idle" | "interrupted";
}
/**
 * Registro de toda salida externa (o intento). Nunca lleva el contenido.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "PrivacyEgress".
 */
export interface PrivacyEgress {
  provider: string;
  purpose: string;
  max_sensitivity: Sensitivity;
  bytes: number;
  allowed: boolean;
  reason: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ProcessKill".
 */
export interface ProcessKill {
  pid: number;
  force?: boolean;
}
/**
 * Etapas reales de construcción de una escena. El SceneSpec completo se define
 * aparte (contrato del hilo visual); estos eventos solo informan progreso real.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SceneEvent".
 */
export interface SceneEvent {
  scene_id: string;
  renderer_id?: string | null;
  layer_id?: string | null;
  detail?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ScreenCapture".
 */
export interface ScreenCapture {
  display_id?: string | null;
  window_id?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ScreenCaptureResult".
 */
export interface ScreenCaptureResult {
  path: string;
  width: number;
  height: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ScreenOcr".
 */
export interface ScreenOcr {
  display_id?: string | null;
  window_id?: string | null;
  path?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ScreenOcrResult".
 */
export interface ScreenOcrResult {
  text: string;
  lines: OcrLine[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ServicesQuery".
 */
export interface ServicesQuery {
  filter?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SessionHello".
 */
export interface SessionHello {
  token: string;
  client: Source;
  contract_version: number;
  client_version: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SessionWelcome".
 */
export interface SessionWelcome {
  session_id: string;
  server_version: string;
  contract_version: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "StartupSet".
 */
export interface StartupSet {
  id: string;
  enabled: boolean;
}
/**
 * Alerta de recursos (puente): un recurso pasó su umbral de forma sostenida. Como mucho 1 por tipo cada 10 min.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemAlert".
 */
export interface SystemAlert {
  kind: "cpu" | "ram" | "gpu" | "temp" | "disk";
  level: "warn" | "crit";
  value: number;
  threshold: number;
  message: string;
}
/**
 * Lecturas medidas de ventiladores, bomba y temperaturas. null = no medido.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemCooling".
 */
export interface SystemCooling {
  provider: string;
  devices: CoolingDevice[];
  temps_c?: {
    [k: string]: number | undefined;
  };
}
/**
 * Inactividad de la PC (puente): segundos desde el último teclado o mouse.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemIdle".
 */
export interface SystemIdle {
  idle_s: number;
}
/**
 * Solo sensores realmente expuestos: lo que falte queda en None, nunca inventado.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemMetrics".
 */
export interface SystemMetrics {
  cpu_pct?: number | null;
  ram_used_mb?: number | null;
  ram_total_mb?: number | null;
  gpu_pct?: number | null;
  vram_used_mb?: number | null;
  vram_total_mb?: number | null;
  temps_c?: {
    [k: string]: number | undefined;
  };
  disk_free_gb?: {
    [k: string]: number | undefined;
  };
}
/**
 * Velocidad medida de la red (puente, ~cada 2 s). null = no medido.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemNetwork".
 */
export interface SystemNetwork {
  down_bps?: number | null;
  up_bps?: number | null;
  ping_ms?: number | null;
}
/**
 * Cambio de energía o sesión de Windows que ve el puente (despedida, bitácora, pausa).
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemPower".
 */
export interface SystemPower {
  state: "shutdown" | "suspend" | "resume" | "logoff" | "lock" | "unlock";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "SystemStatus".
 */
export interface SystemStatus {
  server_version: string;
  uptime_ms: number;
  modules: ModuleStatus[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Task".
 */
export interface Task {
  id: string;
  /**
   * Tipo de tarea, p. ej. research, execute, system.selftest
   */
  kind: string;
  /**
   * Texto corto legible para el HUD
   */
  label: string;
  state: TaskState;
  progress?: number | null;
  progress_text?: string | null;
  parent_id?: string | null;
  /**
   * Agente o módulo responsable
   */
  owner?: string | null;
  cancellable?: boolean;
  created_at: number;
  started_at?: number | null;
  finished_at?: number | null;
  error?: TaskError | null;
  result?: {
    [k: string]: unknown | undefined;
  } | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskError".
 */
export interface TaskError {
  code: string;
  message: string;
  retryable?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskCancel".
 */
export interface TaskCancel {
  task_id: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskCancelResult".
 */
export interface TaskCancelResult {
  task: Task;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskEnd".
 */
export interface TaskEnd {
  task: Task;
  outcome: TaskOutcome;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskEvent".
 */
export interface TaskEvent {
  task: Task;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskList".
 */
export interface TaskList {
  tasks: Task[];
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TaskLog".
 */
export interface TaskLog {
  task_id: string;
  level: "debug" | "info" | "warning" | "error";
  message: string;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolChanged".
 */
export interface ToolChanged {
  tool: ToolInfo;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolInfo".
 */
export interface ToolInfo {
  id: string;
  category: string;
  label: string;
  description: string;
  status: ToolStatus;
  risk: Risk;
  example?: string | null;
  reason?: string | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolListResult".
 */
export interface ToolListResult {
  tools: ToolInfo[];
}
/**
 * Ejecuta una herramienta con sus argumentos de ejemplo. Pasa por el Policy Engine
 * como cualquier acción: puede disparar confirm.request o ser rechazada.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolTry".
 */
export interface ToolTry {
  tool_id: string;
  args?: {
    [k: string]: unknown | undefined;
  } | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "ToolTryResult".
 */
export interface ToolTryResult {
  tool_id: string;
  task_id?: string | null;
  ok: boolean;
  summary?: string | null;
  error?: ErrorPayload | null;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TtsEnd".
 */
export interface TtsEnd {
  utterance_id: string;
  interrupted?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "TtsStart".
 */
export interface TtsStart {
  utterance_id: string;
  text?: string | null;
  whisper?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "VoiceListenEnd".
 */
export interface VoiceListenEnd {
  reason: "silence" | "cancelled" | "timeout" | "error";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "VoiceListenStart".
 */
export interface VoiceListenStart {
  trigger: "wake" | "push_to_talk" | "follow_up";
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "VoiceWake".
 */
export interface VoiceWake {
  word: string;
  score: number;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "WindowClose".
 */
export interface WindowClose {
  window_id: string;
  force?: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "WindowCloseResult".
 */
export interface WindowCloseResult {
  closed: boolean;
}
/**
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "WindowTarget".
 */
export interface WindowTarget {
  window_id: string;
}
/**
 * Sobre v1 (EventEnvelope del blueprint, sec. 11.2, con nombres cortos):
 * id=event_id, v=schema_version, ts=occurred_at (ms), source=producer,
 * corr=correlation_id, cause_id=causation_id, task_id=task_id.
 * `type` nombra el mensaje (p. ej. task.progress) y `payload` se valida contra el
 * modelo registrado para ese tipo. `corr` enlaza una respuesta o un error con el id
 * de su solicitud; `cause_id` apunta al mensaje que provocó este.
 *
 * This interface was referenced by `AllContracts`'s JSON-Schema
 * via the `definition` "Envelope".
 */
export interface Envelope {
  v?: number;
  id?: string;
  kind: Kind;
  type: string;
  ts?: number;
  source: Source;
  corr?: string | null;
  task_id?: string | null;
  cause_id?: string | null;
  payload?: {
    [k: string]: unknown | undefined;
  };
}

export const CONTRACT_VERSION = 1 as const;

export interface EventPayloads {
  "kernel.ready": KernelReady;
  "module.status": ModuleStatus;
  "error": ErrorPayload;
  "system.metrics": SystemMetrics;
  "voice.wake": VoiceWake;
  "voice.listen.start": VoiceListenStart;
  "voice.listen.end": VoiceListenEnd;
  "voice.input.level": AudioLevel;
  "tts.start": TtsStart;
  "tts.level": AudioLevel;
  "tts.end": TtsEnd;
  "conversation.delta": ConversationDelta;
  "conversation.message": ConversationMessage;
  "llm.request.start": LlmRequestStart;
  "llm.request.end": LlmRequestEnd;
  "task.start": TaskEvent;
  "task.progress": TaskEvent;
  "task.end": TaskEnd;
  "task.log": TaskLog;
  "agent.start": AgentStart;
  "agent.end": AgentEnd;
  "confirm.request": ConfirmRequest;
  "confirm.resolve": ConfirmResolve;
  "privacy.egress": PrivacyEgress;
  "bridge.displays": BridgeDisplays;
  "bridge.windows": BridgeWindows;
  "bridge.fullscreen": BridgeFullscreen;
  "scene.started": SceneEvent;
  "layer.loading": SceneEvent;
  "layer.ready": SceneEvent;
  "focus.changed": SceneEvent;
  "scene.ready": SceneEvent;
  "scene.cancelled": SceneEvent;
  "presence.state": PresenceState;
  "presence.proactive": PresenceProactive;
  "presence.filler": PresenceFiller;
  "model.provider": ModelProvider;
  "model.fallback": ModelFallback;
  "hud.ready": HudReady;
  "hud.skip": HudSkip;
  "tool.changed": ToolChanged;
  "policy.changed": PolicyChanged;
  "prefs.changed": PrefsChanged;
  "system.cooling": SystemCooling;
  "system.power": SystemPower;
  "system.network": SystemNetwork;
  "system.idle": SystemIdle;
  "system.alert": SystemAlert;
  "media.now_playing": MediaNowPlaying;
  "media.spectrum": MediaSpectrum;
  "ambient.weather": AmbientWeather;
  "agenda.snapshot": AgendaSnapshot;
  "notify.post": NotifyPost;
  "notify.dismiss": NotifyDismiss;
  "game.started": GameStarted;
  "game.move": GameMove;
  "game.thinking": GameThinking;
  "game.analysis": GameAnalysis;
  "game.comment": GameComment;
  "game.hint": GameHint;
  "game.undo": GameUndo;
  "game.ended": GameEnded;
  "game.error": GameError;
  "game.command": GameCommand;
  "news.changed": NewsChanged;
}

export interface RequestPayloads {
  "session.hello": SessionHello;
  "bus.subscribe": BusSubscribe;
  "hud.command": HudCommand;
  "task.cancel": TaskCancel;
  "task.list": Empty;
  "confirm.respond": ConfirmRespond;
  "system.status": Empty;
  "tool.list": Empty;
  "tool.try": ToolTry;
  "policy.list": Empty;
  "policy.set": PolicySet;
  "prefs.get": Empty;
  "prefs.set": Prefs;
  "news.list": NewsListRequest;
  "news.feedback": NewsFeedback;
  "agenda.get": Empty;
  "agenda.add": AgendaAdd;
  "agenda.done": AgendaItemRef;
  "agenda.remove": AgendaItemRef;
  "bridge.apps.list": Empty;
  "bridge.windows.list": Empty;
  "bridge.app.launch": AppLaunch;
  "bridge.window.focus": WindowTarget;
  "bridge.window.minimize": WindowTarget;
  "bridge.window.close": WindowClose;
  "bridge.browser.open_url": BrowserOpenUrl;
  "bridge.browser.play_first": Empty;
  "bridge.clipboard.get": Empty;
  "bridge.clipboard.set": ClipboardSet;
  "bridge.screen.capture": ScreenCapture;
  "bridge.screen.ocr": ScreenOcr;
  "bridge.input.text": InputText;
  "bridge.input.keys": InputKeys;
  "bridge.input.click": InputClick;
  "bridge.process.list": Empty;
  "bridge.process.kill": ProcessKill;
  "bridge.audio.get": Empty;
  "bridge.audio.set": AudioSet;
  "bridge.power.action": PowerActionRequest;
  "bridge.system.info": Empty;
  "bridge.system.services": ServicesQuery;
  "bridge.system.updates": Empty;
  "bridge.system.security": Empty;
  "bridge.system.diagnose": Empty;
  "bridge.system.history": HistoryQuery;
  "bridge.display.list": Empty;
  "bridge.display.set": DisplaySet;
  "bridge.startup.list": Empty;
  "bridge.startup.set": StartupSet;
  "bridge.files.list": FilesList;
  "bridge.files.read": FilesRead;
  "bridge.files.write": FilesWrite;
  "bridge.files.move": FilesMove;
  "bridge.files.search": FilesSearch;
}

export interface ResponsePayloads {
  "session.hello": SessionWelcome;
  "bus.subscribe": BusSubscribed;
  "hud.command": HudCommandAccepted;
  "task.cancel": TaskCancelResult;
  "task.list": TaskList;
  "confirm.respond": Empty;
  "system.status": SystemStatus;
  "tool.list": ToolListResult;
  "tool.try": ToolTryResult;
  "policy.list": PolicyListResult;
  "policy.set": PolicyRule;
  "prefs.get": Prefs;
  "prefs.set": Prefs;
  "news.list": NewsList;
  "news.feedback": Empty;
  "agenda.get": AgendaSnapshot;
  "agenda.add": AgendaSnapshot;
  "agenda.done": AgendaSnapshot;
  "agenda.remove": AgendaSnapshot;
  "bridge.apps.list": BridgeAppsList;
  "bridge.windows.list": BridgeWindowsList;
  "bridge.app.launch": WindowInfo;
  "bridge.window.focus": Empty;
  "bridge.window.minimize": Empty;
  "bridge.window.close": WindowCloseResult;
  "bridge.browser.open_url": Empty;
  "bridge.browser.play_first": BrowserPlayFirstResult;
  "bridge.clipboard.get": ClipboardGetResult;
  "bridge.clipboard.set": Empty;
  "bridge.screen.capture": ScreenCaptureResult;
  "bridge.screen.ocr": ScreenOcrResult;
  "bridge.input.text": Empty;
  "bridge.input.keys": Empty;
  "bridge.input.click": Empty;
  "bridge.process.list": BridgeProcessList;
  "bridge.process.kill": Empty;
  "bridge.audio.get": AudioState;
  "bridge.audio.set": AudioState;
  "bridge.power.action": Empty;
  "bridge.system.info": BridgeSystemInfo;
  "bridge.system.services": BridgeServicesList;
  "bridge.system.updates": BridgeUpdatesList;
  "bridge.system.security": BridgeSecurityStatus;
  "bridge.system.diagnose": BridgeDiagnosis;
  "bridge.system.history": BridgeSystemHistory;
  "bridge.display.list": BridgeDisplayList;
  "bridge.display.set": DisplayConfigEntry;
  "bridge.startup.list": BridgeStartupList;
  "bridge.startup.set": StartupEntry;
  "bridge.files.list": FilesListResult;
  "bridge.files.read": FilesReadResult;
  "bridge.files.write": FilesWriteResult;
  "bridge.files.move": FilesMoveResult;
  "bridge.files.search": FilesListResult;
}

export const EVENT_EMITTERS = {
  "kernel.ready": [
    "core",
    "kernel"
  ],
  "module.status": [
    "agent",
    "bridge",
    "core",
    "kernel",
    "voice"
  ],
  "error": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "system.metrics": [
    "bridge",
    "core"
  ],
  "voice.wake": [
    "voice"
  ],
  "voice.listen.start": [
    "voice"
  ],
  "voice.listen.end": [
    "voice"
  ],
  "voice.input.level": [
    "voice"
  ],
  "tts.start": [
    "voice"
  ],
  "tts.level": [
    "voice"
  ],
  "tts.end": [
    "voice"
  ],
  "conversation.delta": [
    "kernel"
  ],
  "conversation.message": [
    "kernel"
  ],
  "llm.request.start": [
    "agent",
    "kernel"
  ],
  "llm.request.end": [
    "agent",
    "kernel"
  ],
  "task.start": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "task.progress": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "task.end": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "task.log": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "agent.start": [
    "agent",
    "kernel"
  ],
  "agent.end": [
    "agent",
    "kernel"
  ],
  "confirm.request": [
    "core",
    "kernel"
  ],
  "confirm.resolve": [
    "core",
    "kernel"
  ],
  "privacy.egress": [
    "core",
    "kernel"
  ],
  "bridge.displays": [
    "bridge"
  ],
  "bridge.windows": [
    "bridge"
  ],
  "bridge.fullscreen": [
    "bridge"
  ],
  "scene.started": [
    "core",
    "hud",
    "kernel"
  ],
  "layer.loading": [
    "core",
    "hud",
    "kernel"
  ],
  "layer.ready": [
    "core",
    "hud",
    "kernel"
  ],
  "focus.changed": [
    "core",
    "hud",
    "kernel"
  ],
  "scene.ready": [
    "core",
    "hud",
    "kernel"
  ],
  "scene.cancelled": [
    "core",
    "hud",
    "kernel"
  ],
  "presence.state": [
    "kernel",
    "voice"
  ],
  "presence.proactive": [
    "kernel"
  ],
  "presence.filler": [
    "kernel"
  ],
  "model.provider": [
    "core",
    "kernel"
  ],
  "model.fallback": [
    "core",
    "kernel"
  ],
  "hud.ready": [
    "hud"
  ],
  "hud.skip": [
    "hud"
  ],
  "tool.changed": [
    "core",
    "kernel"
  ],
  "policy.changed": [
    "core",
    "kernel"
  ],
  "prefs.changed": [
    "core",
    "kernel"
  ],
  "system.cooling": [
    "bridge"
  ],
  "system.power": [
    "bridge"
  ],
  "system.network": [
    "bridge"
  ],
  "system.idle": [
    "bridge"
  ],
  "system.alert": [
    "bridge"
  ],
  "media.now_playing": [
    "bridge"
  ],
  "media.spectrum": [
    "bridge"
  ],
  "ambient.weather": [
    "core",
    "kernel"
  ],
  "agenda.snapshot": [
    "core",
    "kernel"
  ],
  "notify.post": [
    "core",
    "kernel"
  ],
  "notify.dismiss": [
    "core",
    "hud",
    "kernel"
  ],
  "game.started": [
    "hud"
  ],
  "game.move": [
    "hud"
  ],
  "game.thinking": [
    "hud"
  ],
  "game.analysis": [
    "hud"
  ],
  "game.comment": [
    "hud",
    "kernel"
  ],
  "game.hint": [
    "hud"
  ],
  "game.undo": [
    "hud"
  ],
  "game.ended": [
    "hud"
  ],
  "game.error": [
    "hud"
  ],
  "game.command": [
    "core",
    "kernel",
    "voice"
  ],
  "news.changed": [
    "core",
    "kernel"
  ]
} as const;

export const REQUEST_CALLERS = {
  "session.hello": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "bus.subscribe": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "hud.command": [
    "hud"
  ],
  "task.cancel": [
    "hud",
    "kernel"
  ],
  "task.list": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "confirm.respond": [
    "hud"
  ],
  "system.status": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "tool.list": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "tool.try": [
    "hud"
  ],
  "policy.list": [
    "core",
    "hud",
    "kernel"
  ],
  "policy.set": [
    "hud"
  ],
  "prefs.get": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "prefs.set": [
    "hud"
  ],
  "news.list": [
    "hud",
    "kernel"
  ],
  "news.feedback": [
    "hud"
  ],
  "agenda.get": [
    "agent",
    "bridge",
    "core",
    "hud",
    "kernel",
    "voice"
  ],
  "agenda.add": [
    "hud",
    "kernel"
  ],
  "agenda.done": [
    "hud",
    "kernel"
  ],
  "agenda.remove": [
    "hud",
    "kernel"
  ],
  "bridge.apps.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.windows.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.app.launch": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.window.focus": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.window.minimize": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.window.close": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.browser.open_url": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.browser.play_first": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.clipboard.get": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.clipboard.set": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.screen.capture": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.screen.ocr": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.input.text": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.input.keys": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.input.click": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.process.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.process.kill": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.audio.get": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.audio.set": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.power.action": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.info": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.services": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.updates": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.security": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.diagnose": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.system.history": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.display.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.display.set": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.startup.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.startup.set": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.files.list": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.files.read": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.files.write": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.files.move": [
    "agent",
    "core",
    "kernel",
    "voice"
  ],
  "bridge.files.search": [
    "agent",
    "core",
    "kernel",
    "voice"
  ]
} as const;
