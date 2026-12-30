import { useQuery } from '@tanstack/react-query';
import type {
  AccuracyResponse,
  AlertsResponse,
  DataHealthResponse,
  ErrorCode,
  EvaluationResponse,
  HealthResponse,
  MarketPricesResponse,
  MarketsResponse,
  ModelVersionsResponse,
  PipelineRunsResponse,
} from './types';

export const BASE = '/api/v1';

/** An error from the API, in the contract shape { error: { code, message } }. */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: ErrorCode | 'network_error' | 'unknown',
    message: string,
  ) {
    super(message);
  }
}

async function getJson<T>(path: string, params: Record<string, string | number | undefined> = {}): Promise<T> {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== '') qs.set(k, String(v));
  const url = `${BASE}${path}${qs.size ? `?${qs}` : ''}`;
  let res: Response;
  try {
    res = await fetch(url);
  } catch {
    throw new ApiError(0, 'network_error', 'The API could not be reached.');
  }
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { error?: { code?: ErrorCode; message?: string } } | null;
    throw new ApiError(res.status, body?.error?.code ?? 'unknown', body?.error?.message ?? `${res.status} ${res.statusText}`);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => getJson<HealthResponse>('/health'),
  alerts: (month?: string, modelVersionId?: string) =>
    getJson<AlertsResponse>('/alerts', { month, model_version_id: modelVersionId }),
  accuracy: (window: number, modelVersionId?: string) =>
    getJson<AccuracyResponse>('/accuracy', { window, model_version_id: modelVersionId }),
  evaluation: (modelVersionId?: string) => getJson<EvaluationResponse>('/evaluation', { model_version_id: modelVersionId }),
  dataHealth: () => getJson<DataHealthResponse>('/data-health'),
  markets: () => getJson<MarketsResponse>('/markets'),
  marketPrices: (marketId: number) => getJson<MarketPricesResponse>(`/markets/${marketId}/prices`),
  modelVersions: () => getJson<ModelVersionsResponse>('/model-versions'),
  pipelineRuns: (limit = 50) => getJson<PipelineRunsResponse>('/pipeline-runs', { limit }),
};

const noRetryOn404 = (count: number, err: unknown) => !(err instanceof ApiError && err.status === 404) && count < 1;

export const useHealth = () => useQuery({ queryKey: ['health'], queryFn: api.health });
export const useAlerts = (month?: string, modelVersionId?: string) =>
  useQuery({ queryKey: ['alerts', month ?? 'latest', modelVersionId ?? 'shown'], queryFn: () => api.alerts(month, modelVersionId), retry: noRetryOn404 });
export const useAccuracy = (window: number) => useQuery({ queryKey: ['accuracy', window], queryFn: () => api.accuracy(window) });
export const useEvaluation = () => useQuery({ queryKey: ['evaluation'], queryFn: () => api.evaluation() });
export const useDataHealth = () => useQuery({ queryKey: ['data-health'], queryFn: api.dataHealth });
export const useMarkets = () => useQuery({ queryKey: ['markets'], queryFn: api.markets });
export const useMarketPrices = (marketId: number | null) =>
  useQuery({ queryKey: ['prices', marketId], queryFn: () => api.marketPrices(marketId as number), enabled: marketId !== null, retry: noRetryOn404 });
export const useModelVersions = () => useQuery({ queryKey: ['model-versions'], queryFn: api.modelVersions });
export const usePipelineRuns = () => useQuery({ queryKey: ['pipeline-runs'], queryFn: () => api.pipelineRuns(50) });
