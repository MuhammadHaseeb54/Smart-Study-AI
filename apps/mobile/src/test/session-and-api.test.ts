import * as SecureStore from "expo-secure-store";
import {
  clearAllTokens,
  getAccessToken,
  getRefreshToken,
  setAccessToken,
  setRefreshToken,
} from "@/lib/token-storage";
import { MOBILE_API_BASE_URL, mobileApiClient } from "@/lib/api-client";

describe("Mobile Secure Session Handling and API Configuration", () => {
  beforeEach(async () => {
    await clearAllTokens();
    jest.clearAllMocks();
  });

  it("stores refresh tokens in Expo SecureStore and keeps access tokens strictly in memory", async () => {
    setAccessToken("short-lived-jwt");
    await setRefreshToken("secure-opaque-refresh-token");

    expect(getAccessToken()).toBe("short-lived-jwt");
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith(
      "smartstudy_refresh_token_v1",
      "secure-opaque-refresh-token",
      expect.any(Object)
    );
    expect(await getRefreshToken()).toBe("secure-opaque-refresh-token");

    await clearAllTokens();
    expect(getAccessToken()).toBeNull();
    expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith("smartstudy_refresh_token_v1");
  });

  it("configures mobile API client with centralized base URL and mobile client header", () => {
    expect(mobileApiClient.defaults.baseURL).toBe(MOBILE_API_BASE_URL);
    expect(mobileApiClient.defaults.headers["X-Client-Type"]).toBe("mobile");
  });
});
