import { apiClient } from "./api";
import type {
  BlockPatchResponse,
  BlockResetResponse,
  OoxmlBlock,
  ReportBlocksResponse,
  TableActionPayload,
} from "../types/ooxml";

export const reportBlocksService = {
  async getBlocks(reportId: string, page = 1, pageSize = 25): Promise<ReportBlocksResponse> {
    const res = await apiClient.get<{ data: ReportBlocksResponse }>(`/reports/${reportId}/blocks`, {
      params: { page, page_size: pageSize },
    });
    return res.data.data;
  },

  async patchBlock(
    reportId: string,
    blockId: string,
    html: string,
    splitParagraphs?: string[]
  ): Promise<BlockPatchResponse> {
    const body = splitParagraphs?.length ? { html, split_paragraphs: splitParagraphs } : { html };
    const res = await apiClient.patch<{ data: BlockPatchResponse }>(
      `/reports/${reportId}/blocks/${encodeURIComponent(blockId)}`,
      body,
      { timeout: 90000 }
    );
    return res.data.data;
  },

  async mutateTable(
    reportId: string,
    blockId: string,
    payload: TableActionPayload
  ): Promise<OoxmlBlock> {
    const res = await apiClient.post<{ data: OoxmlBlock }>(
      `/reports/${reportId}/tables/${encodeURIComponent(blockId)}`,
      payload,
      { timeout: 90000 }
    );
    return res.data.data;
  },

  async resetDocument(reportId: string, blockId?: string | null): Promise<BlockResetResponse> {
    const body = blockId ? { block_id: blockId } : {};
    const res = await apiClient.post<{ data: BlockResetResponse }>(`/reports/${reportId}/reset`, body);
    return res.data.data;
  },
};
