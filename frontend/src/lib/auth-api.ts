import { apiRequest, setAccessToken } from "./api-client";

export type AuthUser = { id: string; email: string; name: string; avatar_url: string | null };
export type AuthResponse = { access_token: string; token_type: "bearer"; user: AuthUser };
export type RegistrationInput = { email: string; name: string; password: string };
export type LoginInput = { email: string; password: string };

export class AuthApiError extends Error {}

async function authRequest<T>(path: string, data?: unknown): Promise<T> {
  try {
    return await apiRequest<T>({ method: "POST", url: `/auth${path}`, data }, "Не удалось выполнить запрос.");
  } catch (error) {
    throw new AuthApiError(error instanceof Error ? error.message : "Не удалось выполнить запрос.");
  }
}

/** Register an account and return its initial access token and user. */
export function register(input: RegistrationInput) {
  return authRequest<AuthResponse>("/register", input);
}

/** Authenticate an account and return a new access token. */
export function login(input: LoginInput) {
  return authRequest<AuthResponse>("/login", input);
}

/** Exchange the refresh cookie for a rotated session and access token. */
export function refresh() {
  return authRequest<AuthResponse>("/refresh");
}

/** End the server session and clear the in-memory access token. */
export async function logout(): Promise<void> {
  try {
    await apiRequest<void>({ method: "POST", url: "/auth/logout" }, "Не удалось завершить сессию.");
    setAccessToken(null);
  } catch (error) {
    throw new AuthApiError(error instanceof Error ? error.message : "Не удалось завершить сессию.");
  }
}
