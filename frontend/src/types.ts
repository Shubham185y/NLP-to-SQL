export type Row = Record<string, string | number | null>;

export interface ApiResponse {
  results?: Row[];
  sql?: string;
  row_count?: number;
  processing_time?: number;
}

export interface Result extends ApiResponse {
  question: string;
  id: number;
}

export interface TableData {
  rows: Row[];
  cols: string[];
  numeric: string[];
}