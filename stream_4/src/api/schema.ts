// GENERATED from contracts/openapi.json by `npm run gen:contract`. Do not edit.
export interface paths {
    "/api/v1/accuracy": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Accuracy
         * @description Past alerts compared with what happened, newest month first.
         */
        get: operations["accuracy_api_v1_accuracy_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/admin/promote/{model_version_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Promote
         * @description Make a model version active. Also used to roll back.
         */
        post: operations["promote_api_v1_admin_promote__model_version_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/admin/retrain": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Retrain
         * @description Train a candidate model in the background.
         */
        post: operations["retrain_api_v1_admin_retrain_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/alerts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Alerts
         * @description The ranked alerts of one month, and the markets that could not be scored.
         */
        get: operations["alerts_api_v1_alerts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/data-health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Data Health
         * @description Reporting and missing-data counts for each month, oldest first.
         */
        get: operations["data_health_api_v1_data_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/evaluation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Evaluation
         * @description Stored metrics of a model version; by default the active one.
         */
        get: operations["evaluation_api_v1_evaluation_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health
         * @description Report the state of the API and the database.
         */
        get: operations["health_api_v1_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/markets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Markets
         * @description List the markets, sorted by name.
         */
        get: operations["markets_api_v1_markets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/markets/{market_id}/prices": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Market Prices
         * @description One market's price for every calendar month; null where there is no price.
         */
        get: operations["market_prices_api_v1_markets__market_id__prices_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/model-versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Model Versions
         * @description All model versions, newest first.
         */
        get: operations["model_versions_api_v1_model_versions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/pipeline-runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Pipeline Runs
         * @description The newest pipeline runs, newest first.
         */
        get: operations["pipeline_runs_api_v1_pipeline_runs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** AccuracyCounts */
        AccuracyCounts: {
            /** Alerts */
            alerts: number;
            /** No Data */
            no_data: number;
            /** No Spike */
            no_spike: number;
            /** Pending */
            pending: number;
            /** Spike */
            spike: number;
        };
        /**
         * AccuracyResponse
         * @example {
         *       "counts": {
         *         "alerts": 6,
         *         "no_data": 1,
         *         "no_spike": 2,
         *         "pending": 1,
         *         "spike": 2
         *       },
         *       "first_month": "2025-07",
         *       "last_matured_month": "2026-06",
         *       "latest_month": "2026-09",
         *       "rows": [
         *         {
         *           "market_id": 5671,
         *           "market_name": "Kibuye (Kisumu)",
         *           "month": "2026-09",
         *           "rank": 1,
         *           "replayed": true,
         *           "resolved_at": null,
         *           "score": 0.71,
         *           "source": "model",
         *           "status": "pending"
         *         },
         *         {
         *           "market_id": 5672,
         *           "market_name": "Kongowea (Mombasa)",
         *           "month": "2026-06",
         *           "rank": 1,
         *           "replayed": true,
         *           "resolved_at": "2026-12-28T06:00:00Z",
         *           "score": 0.66,
         *           "source": "model",
         *           "status": "spike"
         *         },
         *         {
         *           "market_id": 5669,
         *           "market_name": "Wakulima (Nakuru)",
         *           "month": "2026-06",
         *           "rank": 2,
         *           "replayed": true,
         *           "resolved_at": "2026-12-28T06:00:00Z",
         *           "score": 0.52,
         *           "source": "model",
         *           "status": "no_spike"
         *         },
         *         {
         *           "market_id": 5669,
         *           "market_name": "Wakulima (Nakuru)",
         *           "month": "2026-03",
         *           "rank": 1,
         *           "replayed": true,
         *           "resolved_at": "2026-12-28T06:00:00Z",
         *           "score": 0.61,
         *           "source": "model",
         *           "status": "spike"
         *         },
         *         {
         *           "market_id": 5698,
         *           "market_name": "Wakulima (Nairobi)",
         *           "month": "2026-03",
         *           "rank": 2,
         *           "replayed": true,
         *           "resolved_at": "2026-12-28T06:00:00Z",
         *           "score": 0.44,
         *           "source": "model",
         *           "status": "no_data"
         *         },
         *         {
         *           "market_id": 5671,
         *           "market_name": "Kibuye (Kisumu)",
         *           "month": "2025-11",
         *           "rank": 1,
         *           "replayed": true,
         *           "resolved_at": "2026-12-28T06:00:00Z",
         *           "score": 0.39,
         *           "source": "model",
         *           "status": "no_spike"
         *         }
         *       ],
         *       "window": 12
         *     }
         */
        AccuracyResponse: {
            counts: components["schemas"]["AccuracyCounts"];
            /** First Month */
            first_month: string | null;
            /** Last Matured Month */
            last_matured_month: string | null;
            /** Latest Month */
            latest_month: string | null;
            /** Rows */
            rows: components["schemas"]["AccuracyRow"][];
            /** Window */
            window: number;
        };
        /** AccuracyRow */
        AccuracyRow: {
            /** Market Id */
            market_id: number;
            /** Market Name */
            market_name: string;
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Rank */
            rank: number;
            /** Replayed */
            replayed: boolean;
            /** Resolved At */
            resolved_at: string | null;
            /**
             * Score
             * @description Risk score, not a probability
             */
            score: number;
            /**
             * Source
             * @enum {string}
             */
            source: "model" | "rule";
            /**
             * Status
             * @enum {string}
             */
            status: "spike" | "no_spike" | "pending" | "no_data";
        };
        /** Alert */
        Alert: {
            /** Latitude */
            latitude: number;
            /** Longitude */
            longitude: number;
            /** Market Id */
            market_id: number;
            /** Market Name */
            market_name: string;
            /** Price Kes Per Kg */
            price_kes_per_kg: number;
            /** Rank */
            rank: number;
            /**
             * Score
             * @description Risk score, not a probability
             */
            score: number;
            /**
             * Source
             * @enum {string}
             */
            source: "model" | "rule";
        };
        /**
         * AlertsResponse
         * @example {
         *       "alerts": [
         *         {
         *           "latitude": -0.09,
         *           "longitude": 34.77,
         *           "market_id": 5671,
         *           "market_name": "Kibuye (Kisumu)",
         *           "price_kes_per_kg": 48.9,
         *           "rank": 1,
         *           "score": 0.71,
         *           "source": "model"
         *         },
         *         {
         *           "latitude": -0.3,
         *           "longitude": 36.08,
         *           "market_id": 5669,
         *           "market_name": "Wakulima (Nakuru)",
         *           "price_kes_per_kg": 41.3,
         *           "rank": 2,
         *           "score": 0.58,
         *           "source": "model"
         *         },
         *         {
         *           "latitude": -4.06,
         *           "longitude": 39.66,
         *           "market_id": 5672,
         *           "market_name": "Kongowea (Mombasa)",
         *           "price_kes_per_kg": 52.1,
         *           "rank": 3,
         *           "score": 0.18,
         *           "source": "rule"
         *         }
         *       ],
         *       "alerts_shown": 3,
         *       "is_latest": true,
         *       "is_stub": false,
         *       "k": 4,
         *       "latest_data_month": "2026-09",
         *       "markets_reporting": 4,
         *       "model": "xgboost",
         *       "model_version_id": "xgb-2025-03-1a2b3c4d",
         *       "month": "2026-09",
         *       "not_scored": [
         *         {
         *           "market_id": 5698,
         *           "market_name": "Wakulima (Nairobi)",
         *           "reason": "no_price_3_months_ago"
         *         }
         *       ],
         *       "not_scored_count": 1,
         *       "replayed": true
         *     }
         */
        AlertsResponse: {
            /** Alerts */
            alerts: components["schemas"]["Alert"][];
            /** Alerts Shown */
            alerts_shown: number;
            /** Is Latest */
            is_latest: boolean;
            /** Is Stub */
            is_stub: boolean;
            /** K */
            k: number;
            /**
             * Latest Data Month
             * @description YYYY-MM
             */
            latest_data_month: string;
            /** Markets Reporting */
            markets_reporting: number;
            /**
             * Model
             * @enum {string}
             */
            model: "xgboost" | "rule_3m" | "stub";
            /** Model Version Id */
            model_version_id: string;
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Not Scored */
            not_scored: components["schemas"]["NotScored"][];
            /** Not Scored Count */
            not_scored_count: number;
            /** Replayed */
            replayed: boolean;
        };
        /** DataHealthMonth */
        DataHealthMonth: {
            /** Fallback Count */
            fallback_count: number;
            /** Fallback Rate */
            fallback_rate: number;
            /** K */
            k: number;
            /** Markets Reporting */
            markets_reporting: number;
            /** Missing Lag Count */
            missing_lag_count: number;
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Not Scored Count */
            not_scored_count: number;
        };
        /**
         * DataHealthResponse
         * @example {
         *       "months": [
         *         {
         *           "fallback_count": 1,
         *           "fallback_rate": 0.2,
         *           "k": 5,
         *           "markets_reporting": 5,
         *           "missing_lag_count": 2,
         *           "month": "2026-08",
         *           "not_scored_count": 0
         *         },
         *         {
         *           "fallback_count": 1,
         *           "fallback_rate": 0.25,
         *           "k": 4,
         *           "markets_reporting": 4,
         *           "missing_lag_count": 2,
         *           "month": "2026-09",
         *           "not_scored_count": 1
         *         }
         *       ]
         *     }
         */
        DataHealthResponse: {
            /** Months */
            months: components["schemas"]["DataHealthMonth"][];
        };
        /** ErrorDetail */
        ErrorDetail: {
            /**
             * Code
             * @enum {string}
             */
            code: "unauthorized" | "market_not_found" | "month_not_scored" | "model_version_not_found" | "already_active" | "train_in_progress" | "invalid_request" | "internal_error" | "database_unavailable" | "admin_disabled" | "not_implemented";
            /** Message */
            message: string;
        };
        /** ErrorResponse */
        ErrorResponse: {
            error: components["schemas"]["ErrorDetail"];
        };
        /**
         * EvaluationResponse
         * @example {
         *       "model_version_id": "xgb-2025-03-1a2b3c4d",
         *       "results": [
         *         {
         *           "metric": "precision_at_k",
         *           "value": 0.3125,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "recall_at_k",
         *           "value": 0.7143,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "pr_auc",
         *           "value": 0.36,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "brier",
         *           "value": 0.19,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "base_rate",
         *           "value": 0.28,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_alerts",
         *           "value": 48,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_positive",
         *           "value": 21,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_months",
         *           "value": 12,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_months_cap_binds",
         *           "value": 3,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "lift_over_rule",
         *           "value": 0.0417,
         *           "window_label": "matured_12m_to_2026-06"
         *         }
         *       ]
         *     }
         */
        EvaluationResponse: {
            /** Model Version Id */
            model_version_id: string;
            /** Results */
            results: components["schemas"]["MetricValue"][];
        };
        /**
         * HealthResponse
         * @example {
         *       "active_model_version_id": "xgb-2025-03-1a2b3c4d",
         *       "database": "ok",
         *       "latest_data_month": "2026-09",
         *       "status": "ok"
         *     }
         */
        HealthResponse: {
            /** Active Model Version Id */
            active_model_version_id: string | null;
            /**
             * Database
             * @constant
             */
            database: "ok";
            /** Latest Data Month */
            latest_data_month: string | null;
            /**
             * Status
             * @constant
             */
            status: "ok";
        };
        /** Market */
        Market: {
            /**
             * First Month
             * @description YYYY-MM
             */
            first_month: string;
            /**
             * Last Month
             * @description YYYY-MM
             */
            last_month: string;
            /** Latitude */
            latitude: number;
            /** Longitude */
            longitude: number;
            /** Market Id */
            market_id: number;
            /** Months Reported */
            months_reported: number;
            /** Name */
            name: string;
        };
        /**
         * MarketPricesResponse
         * @example {
         *       "market_id": 5671,
         *       "name": "Kibuye (Kisumu)",
         *       "prices": [
         *         {
         *           "month": "2026-06",
         *           "price_kes_per_kg": 42.5
         *         },
         *         {
         *           "month": "2026-07",
         *           "price_kes_per_kg": null
         *         },
         *         {
         *           "month": "2026-08",
         *           "price_kes_per_kg": 45.2
         *         },
         *         {
         *           "month": "2026-09",
         *           "price_kes_per_kg": 48.9
         *         }
         *       ],
         *       "unit": "KES/kg"
         *     }
         */
        MarketPricesResponse: {
            /** Market Id */
            market_id: number;
            /** Name */
            name: string;
            /** Prices */
            prices: components["schemas"]["PricePoint"][];
            /**
             * Unit
             * @constant
             */
            unit: "KES/kg";
        };
        /**
         * MarketsResponse
         * @example {
         *       "markets": [
         *         {
         *           "first_month": "2006-01",
         *           "last_month": "2026-09",
         *           "latitude": -0.09,
         *           "longitude": 34.77,
         *           "market_id": 5671,
         *           "months_reported": 214,
         *           "name": "Kibuye (Kisumu)"
         *         },
         *         {
         *           "first_month": "2006-01",
         *           "last_month": "2026-09",
         *           "latitude": -4.06,
         *           "longitude": 39.66,
         *           "market_id": 5672,
         *           "months_reported": 221,
         *           "name": "Kongowea (Mombasa)"
         *         }
         *       ]
         *     }
         */
        MarketsResponse: {
            /** Markets */
            markets: components["schemas"]["Market"][];
        };
        /** MetricValue */
        MetricValue: {
            /** Metric */
            metric: string;
            /** Value */
            value: number | null;
            /** Window Label */
            window_label: string;
        };
        /**
         * ModelVersion
         * @example {
         *       "created_at": "2026-12-28T06:00:00Z",
         *       "git_sha": "d25a014",
         *       "metrics": [
         *         {
         *           "metric": "precision_at_k",
         *           "value": 0.3125,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "recall_at_k",
         *           "value": 0.7143,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "pr_auc",
         *           "value": 0.36,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "brier",
         *           "value": 0.19,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "base_rate",
         *           "value": 0.28,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_alerts",
         *           "value": 48,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_positive",
         *           "value": 21,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_months",
         *           "value": 12,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "n_months_cap_binds",
         *           "value": 3,
         *           "window_label": "matured_12m_to_2026-06"
         *         },
         *         {
         *           "metric": "lift_over_rule",
         *           "value": 0.0417,
         *           "window_label": "matured_12m_to_2026-06"
         *         }
         *       ],
         *       "model": "xgboost",
         *       "model_version_id": "xgb-2025-03-1a2b3c4d",
         *       "status": "active",
         *       "training_window": "2006-01..2024-12"
         *     }
         */
        ModelVersion: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Git Sha */
            git_sha: string | null;
            /** Metrics */
            metrics: components["schemas"]["MetricValue"][];
            /**
             * Model
             * @enum {string}
             */
            model: "xgboost" | "rule_3m" | "stub";
            /** Model Version Id */
            model_version_id: string;
            /**
             * Status
             * @enum {string}
             */
            status: "candidate" | "active" | "retired";
            /** Training Window */
            training_window: string | null;
        };
        /**
         * ModelVersionsResponse
         * @example {
         *       "model_versions": [
         *         {
         *           "created_at": "2026-12-28T06:00:00Z",
         *           "git_sha": "d25a014",
         *           "metrics": [
         *             {
         *               "metric": "precision_at_k",
         *               "value": 0.3125,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "recall_at_k",
         *               "value": 0.7143,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "pr_auc",
         *               "value": 0.36,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "brier",
         *               "value": 0.19,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "base_rate",
         *               "value": 0.28,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "n_alerts",
         *               "value": 48,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "n_positive",
         *               "value": 21,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "n_months",
         *               "value": 12,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "n_months_cap_binds",
         *               "value": 3,
         *               "window_label": "matured_12m_to_2026-06"
         *             },
         *             {
         *               "metric": "lift_over_rule",
         *               "value": 0.0417,
         *               "window_label": "matured_12m_to_2026-06"
         *             }
         *           ],
         *           "model": "xgboost",
         *           "model_version_id": "xgb-2025-03-1a2b3c4d",
         *           "status": "active",
         *           "training_window": "2006-01..2024-12"
         *         },
         *         {
         *           "created_at": "2026-12-27T06:00:00Z",
         *           "git_sha": null,
         *           "metrics": [],
         *           "model": "rule_3m",
         *           "model_version_id": "rule-v1",
         *           "status": "retired",
         *           "training_window": null
         *         }
         *       ]
         *     }
         */
        ModelVersionsResponse: {
            /** Model Versions */
            model_versions: components["schemas"]["ModelVersion"][];
        };
        /** NotScored */
        NotScored: {
            /** Market Id */
            market_id: number;
            /** Market Name */
            market_name: string;
            /**
             * Reason
             * @enum {string}
             */
            reason: "no_price_3_months_ago" | "no_price_history";
        };
        /** PipelineRun */
        PipelineRun: {
            /** Error */
            error: string | null;
            /** Finished At */
            finished_at: string | null;
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Pipeline Run Id */
            pipeline_run_id: number;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /**
             * Status
             * @enum {string}
             */
            status: "running" | "success" | "waiting" | "skipped" | "failed";
            /**
             * Step
             * @enum {string}
             */
            step: "ingest" | "outcomes" | "score" | "evaluate" | "train";
            /**
             * Trigger
             * @enum {string}
             */
            trigger: "manual" | "scheduled" | "backfill" | "api";
        };
        /**
         * PipelineRunsResponse
         * @example {
         *       "pipeline_runs": [
         *         {
         *           "error": null,
         *           "finished_at": null,
         *           "month": "2026-09",
         *           "pipeline_run_id": 412,
         *           "started_at": "2026-12-28T06:05:00Z",
         *           "status": "running",
         *           "step": "train",
         *           "trigger": "api"
         *         },
         *         {
         *           "error": null,
         *           "finished_at": "2026-12-28T06:00:06Z",
         *           "month": "2026-09",
         *           "pipeline_run_id": 411,
         *           "started_at": "2026-12-28T06:00:04Z",
         *           "status": "success",
         *           "step": "score",
         *           "trigger": "scheduled"
         *         }
         *       ]
         *     }
         */
        PipelineRunsResponse: {
            /** Pipeline Runs */
            pipeline_runs: components["schemas"]["PipelineRun"][];
        };
        /** PricePoint */
        PricePoint: {
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Price Kes Per Kg */
            price_kes_per_kg: number | null;
        };
        /** RetrainRequest */
        RetrainRequest: {
            /**
             * Month
             * @description Default: the newest data month
             */
            month?: string | null;
        };
        /**
         * RetrainResponse
         * @example {
         *       "month": "2026-09",
         *       "pipeline_run_id": 412,
         *       "status": "running"
         *     }
         */
        RetrainResponse: {
            /**
             * Month
             * @description YYYY-MM
             */
            month: string;
            /** Pipeline Run Id */
            pipeline_run_id: number;
            /**
             * Status
             * @enum {string}
             */
            status: "running" | "success" | "waiting" | "skipped" | "failed";
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    accuracy_api_v1_accuracy_get: {
        parameters: {
            query?: {
                /** @description Matured months to cover */
                window?: number;
                /** @description A model version, such as rule-v1 */
                model_version_id?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "counts": {
                     *         "alerts": 6,
                     *         "no_data": 1,
                     *         "no_spike": 2,
                     *         "pending": 1,
                     *         "spike": 2
                     *       },
                     *       "first_month": "2025-07",
                     *       "last_matured_month": "2026-06",
                     *       "latest_month": "2026-09",
                     *       "rows": [
                     *         {
                     *           "market_id": 5671,
                     *           "market_name": "Kibuye (Kisumu)",
                     *           "month": "2026-09",
                     *           "rank": 1,
                     *           "replayed": true,
                     *           "resolved_at": null,
                     *           "score": 0.71,
                     *           "source": "model",
                     *           "status": "pending"
                     *         },
                     *         {
                     *           "market_id": 5672,
                     *           "market_name": "Kongowea (Mombasa)",
                     *           "month": "2026-06",
                     *           "rank": 1,
                     *           "replayed": true,
                     *           "resolved_at": "2026-12-28T06:00:00Z",
                     *           "score": 0.66,
                     *           "source": "model",
                     *           "status": "spike"
                     *         },
                     *         {
                     *           "market_id": 5669,
                     *           "market_name": "Wakulima (Nakuru)",
                     *           "month": "2026-06",
                     *           "rank": 2,
                     *           "replayed": true,
                     *           "resolved_at": "2026-12-28T06:00:00Z",
                     *           "score": 0.52,
                     *           "source": "model",
                     *           "status": "no_spike"
                     *         },
                     *         {
                     *           "market_id": 5669,
                     *           "market_name": "Wakulima (Nakuru)",
                     *           "month": "2026-03",
                     *           "rank": 1,
                     *           "replayed": true,
                     *           "resolved_at": "2026-12-28T06:00:00Z",
                     *           "score": 0.61,
                     *           "source": "model",
                     *           "status": "spike"
                     *         },
                     *         {
                     *           "market_id": 5698,
                     *           "market_name": "Wakulima (Nairobi)",
                     *           "month": "2026-03",
                     *           "rank": 2,
                     *           "replayed": true,
                     *           "resolved_at": "2026-12-28T06:00:00Z",
                     *           "score": 0.44,
                     *           "source": "model",
                     *           "status": "no_data"
                     *         },
                     *         {
                     *           "market_id": 5671,
                     *           "market_name": "Kibuye (Kisumu)",
                     *           "month": "2025-11",
                     *           "rank": 1,
                     *           "replayed": true,
                     *           "resolved_at": "2026-12-28T06:00:00Z",
                     *           "score": 0.39,
                     *           "source": "model",
                     *           "status": "no_spike"
                     *         }
                     *       ],
                     *       "window": 12
                     *     }
                     */
                    "application/json": components["schemas"]["AccuracyResponse"];
                };
            };
            /** @description model_version_not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    promote_api_v1_admin_promote__model_version_id__post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description The version to make active */
                model_version_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "created_at": "2026-12-28T06:00:00Z",
                     *       "git_sha": "d25a014",
                     *       "metrics": [
                     *         {
                     *           "metric": "precision_at_k",
                     *           "value": 0.3125,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "recall_at_k",
                     *           "value": 0.7143,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "pr_auc",
                     *           "value": 0.36,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "brier",
                     *           "value": 0.19,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "base_rate",
                     *           "value": 0.28,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_alerts",
                     *           "value": 48,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_positive",
                     *           "value": 21,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_months",
                     *           "value": 12,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_months_cap_binds",
                     *           "value": 3,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "lift_over_rule",
                     *           "value": 0.0417,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         }
                     *       ],
                     *       "model": "xgboost",
                     *       "model_version_id": "xgb-2025-03-1a2b3c4d",
                     *       "status": "active",
                     *       "training_window": "2006-01..2024-12"
                     *     }
                     */
                    "application/json": components["schemas"]["ModelVersion"];
                };
            };
            /** @description unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description model_version_not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description already_active */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description admin_disabled, not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    retrain_api_v1_admin_retrain_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["RetrainRequest"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "month": "2026-09",
                     *       "pipeline_run_id": 412,
                     *       "status": "running"
                     *     }
                     */
                    "application/json": components["schemas"]["RetrainResponse"];
                };
            };
            /** @description unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description train_in_progress */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description admin_disabled, not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    alerts_api_v1_alerts_get: {
        parameters: {
            query?: {
                /** @description Default: the newest scored month */
                month?: string | null;
                /** @description A model version, such as rule-v1 */
                model_version_id?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "alerts": [
                     *         {
                     *           "latitude": -0.09,
                     *           "longitude": 34.77,
                     *           "market_id": 5671,
                     *           "market_name": "Kibuye (Kisumu)",
                     *           "price_kes_per_kg": 48.9,
                     *           "rank": 1,
                     *           "score": 0.71,
                     *           "source": "model"
                     *         },
                     *         {
                     *           "latitude": -0.3,
                     *           "longitude": 36.08,
                     *           "market_id": 5669,
                     *           "market_name": "Wakulima (Nakuru)",
                     *           "price_kes_per_kg": 41.3,
                     *           "rank": 2,
                     *           "score": 0.58,
                     *           "source": "model"
                     *         },
                     *         {
                     *           "latitude": -4.06,
                     *           "longitude": 39.66,
                     *           "market_id": 5672,
                     *           "market_name": "Kongowea (Mombasa)",
                     *           "price_kes_per_kg": 52.1,
                     *           "rank": 3,
                     *           "score": 0.18,
                     *           "source": "rule"
                     *         }
                     *       ],
                     *       "alerts_shown": 3,
                     *       "is_latest": true,
                     *       "is_stub": false,
                     *       "k": 4,
                     *       "latest_data_month": "2026-09",
                     *       "markets_reporting": 4,
                     *       "model": "xgboost",
                     *       "model_version_id": "xgb-2025-03-1a2b3c4d",
                     *       "month": "2026-09",
                     *       "not_scored": [
                     *         {
                     *           "market_id": 5698,
                     *           "market_name": "Wakulima (Nairobi)",
                     *           "reason": "no_price_3_months_ago"
                     *         }
                     *       ],
                     *       "not_scored_count": 1,
                     *       "replayed": true
                     *     }
                     */
                    "application/json": components["schemas"]["AlertsResponse"];
                };
            };
            /** @description month_not_scored, model_version_not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    data_health_api_v1_data_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "months": [
                     *         {
                     *           "fallback_count": 1,
                     *           "fallback_rate": 0.2,
                     *           "k": 5,
                     *           "markets_reporting": 5,
                     *           "missing_lag_count": 2,
                     *           "month": "2026-08",
                     *           "not_scored_count": 0
                     *         },
                     *         {
                     *           "fallback_count": 1,
                     *           "fallback_rate": 0.25,
                     *           "k": 4,
                     *           "markets_reporting": 4,
                     *           "missing_lag_count": 2,
                     *           "month": "2026-09",
                     *           "not_scored_count": 1
                     *         }
                     *       ]
                     *     }
                     */
                    "application/json": components["schemas"]["DataHealthResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    evaluation_api_v1_evaluation_get: {
        parameters: {
            query?: {
                /** @description A model version, such as rule-v1 */
                model_version_id?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "model_version_id": "xgb-2025-03-1a2b3c4d",
                     *       "results": [
                     *         {
                     *           "metric": "precision_at_k",
                     *           "value": 0.3125,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "recall_at_k",
                     *           "value": 0.7143,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "pr_auc",
                     *           "value": 0.36,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "brier",
                     *           "value": 0.19,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "base_rate",
                     *           "value": 0.28,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_alerts",
                     *           "value": 48,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_positive",
                     *           "value": 21,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_months",
                     *           "value": 12,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "n_months_cap_binds",
                     *           "value": 3,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         },
                     *         {
                     *           "metric": "lift_over_rule",
                     *           "value": 0.0417,
                     *           "window_label": "matured_12m_to_2026-06"
                     *         }
                     *       ]
                     *     }
                     */
                    "application/json": components["schemas"]["EvaluationResponse"];
                };
            };
            /** @description model_version_not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    health_api_v1_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "active_model_version_id": "xgb-2025-03-1a2b3c4d",
                     *       "database": "ok",
                     *       "latest_data_month": "2026-09",
                     *       "status": "ok"
                     *     }
                     */
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    markets_api_v1_markets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "markets": [
                     *         {
                     *           "first_month": "2006-01",
                     *           "last_month": "2026-09",
                     *           "latitude": -0.09,
                     *           "longitude": 34.77,
                     *           "market_id": 5671,
                     *           "months_reported": 214,
                     *           "name": "Kibuye (Kisumu)"
                     *         },
                     *         {
                     *           "first_month": "2006-01",
                     *           "last_month": "2026-09",
                     *           "latitude": -4.06,
                     *           "longitude": 39.66,
                     *           "market_id": 5672,
                     *           "months_reported": 221,
                     *           "name": "Kongowea (Mombasa)"
                     *         }
                     *       ]
                     *     }
                     */
                    "application/json": components["schemas"]["MarketsResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    market_prices_api_v1_markets__market_id__prices_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                market_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "market_id": 5671,
                     *       "name": "Kibuye (Kisumu)",
                     *       "prices": [
                     *         {
                     *           "month": "2026-06",
                     *           "price_kes_per_kg": 42.5
                     *         },
                     *         {
                     *           "month": "2026-07",
                     *           "price_kes_per_kg": null
                     *         },
                     *         {
                     *           "month": "2026-08",
                     *           "price_kes_per_kg": 45.2
                     *         },
                     *         {
                     *           "month": "2026-09",
                     *           "price_kes_per_kg": 48.9
                     *         }
                     *       ],
                     *       "unit": "KES/kg"
                     *     }
                     */
                    "application/json": components["schemas"]["MarketPricesResponse"];
                };
            };
            /** @description market_not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    model_versions_api_v1_model_versions_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "model_versions": [
                     *         {
                     *           "created_at": "2026-12-28T06:00:00Z",
                     *           "git_sha": "d25a014",
                     *           "metrics": [
                     *             {
                     *               "metric": "precision_at_k",
                     *               "value": 0.3125,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "recall_at_k",
                     *               "value": 0.7143,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "pr_auc",
                     *               "value": 0.36,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "brier",
                     *               "value": 0.19,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "base_rate",
                     *               "value": 0.28,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "n_alerts",
                     *               "value": 48,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "n_positive",
                     *               "value": 21,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "n_months",
                     *               "value": 12,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "n_months_cap_binds",
                     *               "value": 3,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             },
                     *             {
                     *               "metric": "lift_over_rule",
                     *               "value": 0.0417,
                     *               "window_label": "matured_12m_to_2026-06"
                     *             }
                     *           ],
                     *           "model": "xgboost",
                     *           "model_version_id": "xgb-2025-03-1a2b3c4d",
                     *           "status": "active",
                     *           "training_window": "2006-01..2024-12"
                     *         },
                     *         {
                     *           "created_at": "2026-12-27T06:00:00Z",
                     *           "git_sha": null,
                     *           "metrics": [],
                     *           "model": "rule_3m",
                     *           "model_version_id": "rule-v1",
                     *           "status": "retired",
                     *           "training_window": null
                     *         }
                     *       ]
                     *     }
                     */
                    "application/json": components["schemas"]["ModelVersionsResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    pipeline_runs_api_v1_pipeline_runs_get: {
        parameters: {
            query?: {
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    /**
                     * @example {
                     *       "pipeline_runs": [
                     *         {
                     *           "error": null,
                     *           "finished_at": null,
                     *           "month": "2026-09",
                     *           "pipeline_run_id": 412,
                     *           "started_at": "2026-12-28T06:05:00Z",
                     *           "status": "running",
                     *           "step": "train",
                     *           "trigger": "api"
                     *         },
                     *         {
                     *           "error": null,
                     *           "finished_at": "2026-12-28T06:00:06Z",
                     *           "month": "2026-09",
                     *           "pipeline_run_id": 411,
                     *           "started_at": "2026-12-28T06:00:04Z",
                     *           "status": "success",
                     *           "step": "score",
                     *           "trigger": "scheduled"
                     *         }
                     *       ]
                     *     }
                     */
                    "application/json": components["schemas"]["PipelineRunsResponse"];
                };
            };
            /** @description invalid_request */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description internal_error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description not_implemented, database_unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
}
