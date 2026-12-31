import { http, HttpResponse } from 'msw';
import contract from './contract-examples.json';
import type { AccuracyResponse, AlertsResponse } from '../api/types';

type Examples = Record<string, unknown>;
const examples = contract.examples as Examples;

/** The example response for an endpoint, e.g. example('GET /api/v1/alerts'). Deep-copied. */
export function example<T>(key: string): T {
  if (!(key in examples)) throw new Error(`No example for ${key} in contracts/openapi.json`);
  return structuredClone(examples[key]) as T;
}

export const alertsExample = () => example<AlertsResponse>('GET /api/v1/alerts');
export const accuracyExample = () => example<AccuracyResponse>('GET /api/v1/accuracy');

/** One MSW handler per GET endpoint in the contract, returning its example. */
export const contractHandlers = Object.keys(examples)
  .filter((k) => k.startsWith('GET '))
  .map((k) => {
    const path = k.slice(4).replace(/\{(\w+)\}/g, ':$1');
    return http.get(path, () => HttpResponse.json(example(k)));
  });

export const apiError = (status: number, code: string, message = code) =>
  HttpResponse.json({ error: { code, message } }, { status });
