import type { HeatmapAnnotation } from "./audit";

export interface OoxmlParagraphStyle {
  fontFamily?: string | null;
  fontSizePt?: number | null;
  fontWeight?: string | null;
  fontStyle?: string | null;
  color?: string | null;
  textAlign?: "left" | "center" | "right" | "justify" | null;
  marginLeftPt?: number | null;
  marginRightPt?: number | null;
  textIndentPt?: number | null;
  marginTopPt?: number | null;
  marginBottomPt?: number | null;
  lineHeight?: number | null;
  pageBreakBefore?: boolean;
  pageBreakAfter?: boolean;
  listPrefix?: string | null;
  hasTabLeader?: boolean;
  borderTop?: string | null;
  borderBottom?: string | null;
}

export type OoxmlStyle = OoxmlParagraphStyle;

export interface OoxmlImage {
  src: string; widthPx?: number | null; heightPx?: number | null;
}

export interface OoxmlTableCell {
  row: number; col: number; text: string; html: string;
  bgHex?: string | null; colspan: number; isHeader: boolean;
}

export interface OoxmlBlock {
  block_id: string;
  type: "paragraph" | "table";
  text?: string; html?: string;
  style?: OoxmlParagraphStyle;
  images?: OoxmlImage[];
  colWidthsPct?: number[];
  rows?: OoxmlTableCell[][];
  annotations?: HeatmapAnnotation[];
}

export interface ReportBlocksResponse {
  report_id: string; page: number; total_pages: number; total_blocks: number;
  has_working_docx: boolean;
  default_font?: string | null;
  headers: OoxmlBlock[]; footers: OoxmlBlock[]; blocks: OoxmlBlock[];
}

export type OoxmlBlocksResponse = ReportBlocksResponse;

export interface BlockPatchResponse {
  block_id: string; text: string; html: string;
  plagiarism_passed: boolean; ai_warning: boolean;
  ai_reason?: string | null; new_composite_score: number;
}

export interface TableActionPayload {
  action: "update_cell" | "add_row" | "delete_row" | "add_col" | "delete_col" | string;
  row_idx?: number; col_idx?: number; index?: number; html?: string;
}

export interface BlockResetResponse {
  report_id: string; reset: "full" | "block"; block_id: string | null; text?: string;
}
