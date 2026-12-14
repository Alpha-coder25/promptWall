import { useEffect, useRef, useState } from 'react';
import type { LiveEvent } from '@/types/live-monitor';
import { makeLiveEvent, makeSeedEvents } from '@/services/mock/live-monitor';

const MAX_EVENTS = 200;

export function useLiveStream(paused: boolean) {
  const [events, setEvents] = useState<LiveEvent[]>(() => makeSeedEvents(40));
  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    const t = setInterval(() => {
      if (pausedRef.current) return;
      setEvents((prev) => [makeLiveEvent(), ...prev].slice(0, MAX_EVENTS));
    }, 1200);
    return () => clearInterval(t);
  }, []);

  return { events };
}