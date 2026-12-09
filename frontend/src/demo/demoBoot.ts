import type { Pinia } from "pinia";
import { apiClient } from "../services/api";
import { useAuthStore } from "../stores/auth";
import { saveStoredSession } from "../utils/sessionStorage";
import { DEMO_TOKEN, DEMO_USER } from "./demoData";
import { demoAdapter } from "./demoAdapter";

export function installDemo(pinia: Pinia) {
  apiClient.defaults.adapter = demoAdapter;
  saveStoredSession(DEMO_TOKEN, DEMO_USER, true);
  useAuthStore(pinia);
}
