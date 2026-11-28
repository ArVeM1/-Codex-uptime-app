import type { AxiosRequestConfig } from "axios";
import { apiRequest } from "./api-client";
import { AuthApiError } from "./auth-api";

export type IntervalUnit = "seconds" | "minutes" | "hours";
export type Monitor = { id: string; url: string; interval_value: number; interval_unit: IntervalUnit };

async function monitorRequest<T>(config: AxiosRequestConfig): Promise<T> {
  try {
    return await apiRequest<T>(config, "Не удалось выполнить запрос.");
  } catch (error) {
    throw new AuthApiError(error instanceof Error ? error.message : "Не удалось выполнить запрос.");
  }
}

/** Load the current user's monitors, allowing callers to cancel the request. */
export function getMonitors(signal?: AbortSignal) {
  return monitorRequest<Monitor[]>({ method: "GET", url: "/monitors", signal });
}

/** Create a monitor from its URL and polling interval. */
export function createMonitor(input: Omit<Monitor, "id">) {
  return monitorRequest<Monitor>({ method: "POST", url: "/monitors", data: input });
}

/** Replace a monitor's URL and polling interval. */
export function updateMonitor(id: string, input: Omit<Monitor, "id">) {
  return monitorRequest<Monitor>({ method: "PUT", url: `/monitors/${encodeURIComponent(id)}`, data: input });
}

/** Delete a monitor owned by the current user. */
export function deleteMonitor(id: string) {
  return monitorRequest<void>({ method: "DELETE", url: `/monitors/${encodeURIComponent(id)}` });
}
