import { useCallback, useEffect, useRef, useState } from "react";

const ALERT_PREFS_KEY = "waitless_turn_alerts_prefs";
const DEFAULT_PREFS = { enabled: false, threshold: 3 };

export function loadAlertPrefs() {
  try {
    const raw = window.localStorage.getItem(ALERT_PREFS_KEY);
    if (!raw) return DEFAULT_PREFS;
    const parsed = JSON.parse(raw);
    const threshold = Number(parsed?.threshold);
    return {
      enabled: Boolean(parsed?.enabled),
      threshold:
        Number.isFinite(threshold) && threshold >= 1 && threshold <= 10
          ? threshold
          : 3,
    };
  } catch {
    return DEFAULT_PREFS;
  }
}

export function saveAlertPrefs(prefs) {
  try {
    window.localStorage.setItem(ALERT_PREFS_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage failures in restricted modes
  }
}

export function playTurnChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;
    [523.25, 659.25, 783.99].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + idx * 0.12);
      gain.gain.setValueAtTime(0.16, now + idx * 0.12);
      gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.12 + 0.28);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.12);
      osc.stop(now + idx * 0.12 + 0.28);
    });
  } catch {
    // Ignore audio errors when blocked by autoplay policy
  }
}

function defaultVibrate(pattern) {
  try {
    if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
      navigator.vibrate(pattern);
    }
  } catch {
    // Ignore unsupported environments
  }
}

export function useTurnAlerts(
  tokenStatus,
  {
    NotificationImpl = typeof window !== "undefined" ? window.Notification : undefined,
    vibrateFn = defaultVibrate,
    chimeFn = playTurnChime,
  } = {}
) {
  const [prefs, setPrefs] = useState(() => loadAlertPrefs());
  const [permission, setPermission] = useState(
    () => NotificationImpl?.permission || "unsupported"
  );
  const [fallbackAlert, setFallbackAlert] = useState(null);
  const firedRef = useRef({ nearTokenId: null, calledTokenId: null });
  const flashTimerRef = useRef(null);

  const stopTitleFlash = useCallback(() => {
    if (flashTimerRef.current !== null) {
      clearInterval(flashTimerRef.current);
      flashTimerRef.current = null;
    }
  }, []);

  useEffect(() => stopTitleFlash, [stopTitleFlash]);

  const startTitleFlash = useCallback(
    (flashTitle) => {
      stopTitleFlash();
      const original = document.title;
      let count = 0;
      flashTimerRef.current = setInterval(() => {
        count += 1;
        document.title = count % 2 === 1 ? flashTitle : original;
        if (count >= 6) {
          stopTitleFlash();
          document.title = original;
        }
      }, 600);
    },
    [stopTitleFlash]
  );

  const updatePrefs = useCallback((next) => {
    setPrefs(next);
    saveAlertPrefs(next);
  }, []);

  const toggleAlerts = useCallback(async () => {
    if (prefs.enabled) {
      updatePrefs({ ...prefs, enabled: false });
      setFallbackAlert(null);
      stopTitleFlash();
      return false;
    }
    let nextPerm = NotificationImpl?.permission || "unsupported";
    if (NotificationImpl && nextPerm === "default" && NotificationImpl.requestPermission) {
      try {
        nextPerm = await NotificationImpl.requestPermission();
      } catch {
        nextPerm = "denied";
      }
    }
    setPermission(nextPerm);
    updatePrefs({ ...prefs, enabled: true });
    return true;
  }, [NotificationImpl, prefs, stopTitleFlash, updatePrefs]);

  const setThreshold = useCallback(
    (nextThreshold) => {
      const parsed = Math.max(1, Math.min(10, Number(nextThreshold) || 3));
      updatePrefs({ ...prefs, threshold: parsed });
    },
    [prefs, updatePrefs]
  );

  const triggerAlert = useCallback(
    ({ title, body }) => {
      chimeFn();
      vibrateFn([200, 100, 200]);

      const currentPerm = NotificationImpl?.permission || permission;
      if (NotificationImpl && currentPerm === "granted") {
        try {
          new NotificationImpl(title, { body });
          return;
        } catch {
          // Fall through to on-screen banner when constructor fails
        }
      }
      setFallbackAlert({ title, message: body });
      startTitleFlash(`🔔 ${title}`);
    },
    [NotificationImpl, chimeFn, permission, startTitleFlash, vibrateFn]
  );

  useEffect(() => {
    if (!prefs.enabled || !tokenStatus?.tokenId) {
      return;
    }
    const { tokenId, status, position, displayCode, queueName } = tokenStatus;
    const peopleAhead = position > 0 ? position - 1 : 0;

    if (status === "CALLED") {
      if (firedRef.current.calledTokenId !== tokenId) {
        firedRef.current.calledTokenId = tokenId;
        triggerAlert({
          title: `It's your turn (${displayCode})`,
          body: `Please proceed to ${queueName || "the counter"} now.`,
        });
      }
      return;
    }

    if (
      status === "WAITING" &&
      position > 0 &&
      peopleAhead <= prefs.threshold &&
      firedRef.current.nearTokenId !== tokenId
    ) {
      firedRef.current.nearTokenId = tokenId;
      triggerAlert({
        title: `Almost your turn (${displayCode})`,
        body:
          peopleAhead === 0
            ? "You're next in line!"
            : `${peopleAhead} ${peopleAhead === 1 ? "person" : "people"} ahead of you.`,
      });
    }
  }, [prefs.enabled, prefs.threshold, tokenStatus, triggerAlert]);

  return {
    enabled: prefs.enabled,
    threshold: prefs.threshold,
    permission,
    fallbackAlert,
    dismissFallbackAlert: () => setFallbackAlert(null),
    toggleAlerts,
    setThreshold,
  };
}
