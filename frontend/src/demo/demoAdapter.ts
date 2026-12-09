import type { AxiosAdapter, AxiosResponse, InternalAxiosRequestConfig } from "axios";
import { resolveDemoRoute } from "./demoRoutes";

export const demoAdapter: AxiosAdapter = async (config: InternalAxiosRequestConfig): Promise<AxiosResponse> => {
  await new Promise((resolve) => setTimeout(resolve, 200));

  let parsedPayload: unknown = config.data;
  if (typeof config.data === "string") {
    try {
      parsedPayload = JSON.parse(config.data);
    } catch {
      parsedPayload = config.data;
    }
  }

  const result = resolveDemoRoute(config.method || "GET", config.url || "/", parsedPayload);
  return {
    data: result.body,
    status: result.status,
    statusText: "OK",
    headers: {},
    config,
  };
};
