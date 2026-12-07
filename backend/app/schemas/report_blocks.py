from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class BlockPatchRequest(BaseModel):
    html: str = Field(..., min_length=1, max_length=100000)
    split_paragraphs: Optional[list[str]] = Field(default=None)


class TableActionRequest(BaseModel):
    action: Literal["update_cell", "add_row", "delete_row", "add_col", "delete_col"]
    row_idx: Optional[int] = Field(default=None, ge=0)
    col_idx: Optional[int] = Field(default=None, ge=0)
    index: Optional[int] = Field(default=0, ge=0)
    html: Optional[str] = Field(default=None, max_length=50000)


class BlockResetRequest(BaseModel):
    block_id: Optional[str] = Field(default=None, max_length=64)
