export type Mode = 'extended' | 'fstec'
export type MetricStatus = 'observed' | 'missing' | 'not_applicable'

export interface KiiObject {
  id:number;name:string;type:string;description:string;profile_id:string;environment:string;
  segments:string[];topology:string[];assets:string[];created_at:string
}
export interface AssessmentProfile {
  profile_id:string;name:string;description:string;block_weights:Record<string,number>
}
export interface Evidence {name:string;type:string;comment:string;timestamp:string}
export interface MetricDefinition {
  metric_id:string;name:string;description:string;block:string;value_type:string;weight:number;
  framework_reference?:string;recommendation:string
}
export interface MetricValue {
  metric_id:string;raw_value:number|boolean|null;status:MetricStatus;source:string;evidence:Evidence;
  timestamp:string;applicable:boolean
}
export interface MetricResult {definition:MetricDefinition;value:MetricValue;normalized_value:number|null}
export interface MetricRow extends MetricResult {
  history:{label:string|null;value:number|boolean|null;normalized:number|null;timestamp:string}[]
}
export interface BlockResult {
  block:string;name:string;score:number|null;coverage:number;observed_count:number;applicable_count:number
}
export interface Recommendation {
  metric_id:string;problem:string;block:string;current_value:number|null;impact:number;priority:string;
  measure:string;explanation:string;framework_reference?:string;source:string;evidence:string
}
export interface Assessment {
  id:number;object_id:number;mode:Mode;profile_id:string;score:number;coverage:number;status_label:string;
  blocks:BlockResult[];metrics:MetricResult[];recommendations:Recommendation[];label:string|null;created_at:string
}
