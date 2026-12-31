// Short names for the generated contract types (src/api/schema.ts).
import type { components } from './schema';

type S = components['schemas'];
export type AlertsResponse = S['AlertsResponse'];
export type Alert = S['Alert'];
export type NotScored = S['NotScored'];
export type AccuracyResponse = S['AccuracyResponse'];
export type AccuracyRow = S['AccuracyRow'];
export type EvaluationResponse = S['EvaluationResponse'];
export type MetricValue = S['MetricValue'];
export type DataHealthResponse = S['DataHealthResponse'];
export type DataHealthMonth = S['DataHealthMonth'];
export type HealthResponse = S['HealthResponse'];
export type MarketsResponse = S['MarketsResponse'];
export type Market = S['Market'];
export type MarketPricesResponse = S['MarketPricesResponse'];
export type ModelVersionsResponse = S['ModelVersionsResponse'];
export type ModelVersion = S['ModelVersion'];
export type PipelineRunsResponse = S['PipelineRunsResponse'];
export type PipelineRun = S['PipelineRun'];
export type ErrorCode = S['ErrorDetail']['code'];

export type Source = Alert['source'];
export type OutcomeStatus = AccuracyRow['status'];
export type NotScoredReason = NotScored['reason'];

/** The baseline set's model_version_id (contract 1). */
export const RULE_VERSION_ID = 'rule-v1';
