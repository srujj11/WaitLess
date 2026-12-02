const ACTIVE_TOKEN_KEY = "waitless_active_token";

export function getActiveTokenId() {
  try {
    return window.localStorage.getItem(ACTIVE_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setActiveTokenId(tokenId) {
  try {
    if (tokenId) {
      window.localStorage.setItem(ACTIVE_TOKEN_KEY, tokenId);
    }
  } catch {
    // Ignore storage errors in private browsing modes
  }
}

export function clearActiveTokenId() {
  try {
    window.localStorage.removeItem(ACTIVE_TOKEN_KEY);
  } catch {
    // Ignore storage errors
  }
}
