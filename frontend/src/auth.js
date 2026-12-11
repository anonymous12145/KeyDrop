import { reactive } from "vue";
import { apiRequest } from "./api";

export const authState = reactive({
  user: null,
  loaded: false,
});

export async function fetchCurrentUser() {
  try {
    authState.user = await apiRequest("/api/v1/auth/me");
  } catch {
    authState.user = null;
  } finally {
    authState.loaded = true;
  }
  return authState.user;
}

export function setCurrentUser(user) {
  authState.user = user;
  authState.loaded = true;
}

export function clearCurrentUser() {
  authState.user = null;
  authState.loaded = true;
}