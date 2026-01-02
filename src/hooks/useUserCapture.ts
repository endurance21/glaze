import { useState, useEffect } from 'react';

const STORAGE_KEY = 'rag-user-info';

export interface UserInfo {
  name: string;
  email: string;
  capturedAt: string;
}

export function useUserCapture() {
  const [userInfo, setUserInfo] = useState<UserInfo | null>(null);
  const [hasBeenCaptured, setHasBeenCaptured] = useState(false);

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        const parsed = JSON.parse(stored) as UserInfo;
        setUserInfo(parsed);
        setHasBeenCaptured(true);
      } catch {
        localStorage.removeItem(STORAGE_KEY);
      }
    }
  }, []);

  const captureUser = (name: string, email: string) => {
    const info: UserInfo = {
      name,
      email,
      capturedAt: new Date().toISOString(),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(info));
    setUserInfo(info);
    setHasBeenCaptured(true);
  };

  const clearUser = () => {
    localStorage.removeItem(STORAGE_KEY);
    setUserInfo(null);
    setHasBeenCaptured(false);
  };

  return {
    userInfo,
    hasBeenCaptured,
    captureUser,
    clearUser,
  };
}
