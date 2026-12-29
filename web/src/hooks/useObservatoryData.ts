import { useEffect, useState } from 'react';
import type {
  DatasetSlice,
  EvidenceTimelineData,
  GlobalLandscapeData,
  LongitudinalBenchmarksData,
  MetadataData,
  ObservatoryDataState,
  OverviewKpisData,
  StudyExplorerData,
  TherapyEfficacyData,
} from '../types/data';
import { resolveDataUrl } from '../utils/formatters';

function createInitialSlice<T>(): DatasetSlice<T> {
  return { data: null, loading: true, error: null };
}

async function fetchJson<T>(filename: string, signal: AbortSignal): Promise<T> {
  const url = resolveDataUrl(filename);
  const response = await fetch(url, { signal, headers: { Accept: 'application/json' } });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} (${filename})`);
  }
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('text/html')) {
    throw new Error(`Unexpected HTML response for ${filename}`);
  }
  return (await response.json()) as T;
}

export function useObservatoryData(): ObservatoryDataState {
  const [state, setState] = useState<ObservatoryDataState>({
    metadata: createInitialSlice<MetadataData>(),
    overviewKpis: createInitialSlice<OverviewKpisData>(),
    therapyEfficacy: createInitialSlice<TherapyEfficacyData>(),
    evidenceTimeline: createInitialSlice<EvidenceTimelineData>(),
    globalLandscape: createInitialSlice<GlobalLandscapeData>(),
    longitudinalBenchmarks: createInitialSlice<LongitudinalBenchmarksData>(),
    studyExplorer: createInitialSlice<StudyExplorerData>(),
  });

  useEffect(() => {
    const controller = new AbortController();

    const files = {
      metadata: 'metadata.json',
      overviewKpis: 'overview_kpis.json',
      therapyEfficacy: 'therapy_efficacy.json',
      evidenceTimeline: 'evidence_timeline.json',
      globalLandscape: 'global_landscape.json',
      longitudinalBenchmarks: 'longitudinal_benchmarks.json',
      studyExplorer: 'study_explorer.json',
    } as const;

    async function loadAll() {
      const entries = Object.entries(files) as Array<[keyof ObservatoryDataState, string]>;
      const results = await Promise.allSettled(
        entries.map(([, file]) => fetchJson<unknown>(file, controller.signal))
      );

      if (controller.signal.aborted) return;

      setState((prev) => {
        const next = { ...prev };
        results.forEach((result, index) => {
          const [key] = entries[index];
          if (result.status === 'fulfilled') {
            next[key] = {
              data: result.value as never,
              loading: false,
              error: null,
            };
          } else {
            next[key] = {
              data: null,
              loading: false,
              error:
                result.reason instanceof Error
                  ? result.reason.message
                  : 'Failed to load dataset',
            };
          }
        });
        return next;
      });
    }

    loadAll();

    return () => {
      controller.abort();
    };
  }, []);

  return state;
}
