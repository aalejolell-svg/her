export * from "./generated.ts";
import type { EventPayloads, RequestPayloads, ResponsePayloads } from "./generated.ts";

export type EventType = keyof EventPayloads;
export type RequestType = keyof RequestPayloads;
export type SourceName = "core" | "kernel" | "voice" | "bridge" | "hud" | "agent";

/** Sobre v1 tipado por `type`. */
export interface TypedEnvelope<K extends "event" | "request" | "response" | "error", T extends string, P> {
  v: 1;
  id: string;
  kind: K;
  type: T;
  ts: number;
  source: SourceName;
  corr?: string | null;
  task_id?: string | null;
  cause_id?: string | null;
  payload: P;
}

export type EventEnvelope<T extends EventType = EventType> = {
  [K in T]: TypedEnvelope<"event", K, EventPayloads[K]>;
}[T];
