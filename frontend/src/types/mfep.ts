export type SubcriterionDirection = "benefit" | "inversi";

export interface Subcriterion {
  code: string;
  name: string;
  direction: SubcriterionDirection;
  description: string;
}

export interface Criterion {
  code: string;
  name: string;
  weight: number;
  description: string;
  subcriteria: Subcriterion[];
}

export interface Alternative {
  code: string;
  name: string;
  scores: Record<string, number>;
}

export interface ParameterRubricItem {
  code: string;
  criterion_code: string;
  criterion_name: string;
  subcriterion_name: string;
  direction: SubcriterionDirection;
  scale_1: string;
  scale_2: string;
  scale_3: string;
  scale_4: string;
  scale_5: string;
}

export interface MfepPresetResponse {
  title: string;
  description: string;
  criteria: Criterion[];
  alternatives: Alternative[];
  parameter_rubric: ParameterRubricItem[];
}

export type ReportType = "executive" | "operational";

export interface MfepCalculationRequest {
  title?: string;
  report_type?: ReportType;
  criteria: Array<{
    code: string;
    name: string;
    weight: number;
    subcriteria: Subcriterion[];
  }>;
  alternatives: Alternative[];
}

export interface AlternativeResult {
  code: string;
  name: string;
  factor_evaluation: Record<string, number>;
  weighted_evaluation: Record<string, number>;
  twe: number;
  rank: number;
  status: string;
}

export interface CriteriaAverages {
  factor_evaluation: Record<string, number>;
  weighted_evaluation: Record<string, number>;
  twe: number;
}

export interface MfepCalculationResponse {
  total_weight: number;
  results: AlternativeResult[];
  averages: CriteriaAverages;
}
