import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const REFRESH_TOKEN_KEY = "smartstudy_refresh_token_v1";

// Short-lived access token lives strictly in memory (never written to disk or localStorage).
let inMemoryAccessToken: string | null = null;
// Non-native fallback stays strictly in memory (never localStorage).
let inMemoryFallbackRefreshToken: string | null = null;

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export async function getRefreshToken(): Promise<string | null> {
  if (Platform.OS === "web") {
    return inMemoryFallbackRefreshToken;
  }
  try {
    return await SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
  } catch {
    return inMemoryFallbackRefreshToken;
  }
}

export async function setRefreshToken(token: string | null): Promise<void> {
  if (Platform.OS === "web") {
    inMemoryFallbackRefreshToken = token;
    return;
  }
  try {
    if (token) {
      await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, token, {
        keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
      });
    } else {
      await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
    }
  } catch {
    inMemoryFallbackRefreshToken = token;
  }
}

export async function clearAllTokens(): Promise<void> {
  inMemoryAccessToken = null;
  inMemoryFallbackRefreshToken = null;
  if (Platform.OS !== "web") {
    try {
      await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
    } catch {
      // Ignore cleanup errors
    }
  }
}
