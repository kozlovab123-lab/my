from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Текст для анализа конкурента")


class ParseDemoRequest(BaseModel):
    url: HttpUrl


class CompetitorAnalysis(BaseModel):
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    unique_offers: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    design_score: int = Field(default=0, ge=0, le=10)
    animation_potential: int = Field(default=0, ge=0, le=10)
    summary: str = ""


class ImageAnalysis(BaseModel):
    description: str = ""
    marketing_insights: list[str] = Field(default_factory=list)
    visual_style_score: int = Field(default=0, ge=0, le=10)
    design_score: int = Field(default=0, ge=0, le=10)
    animation_potential: int = Field(default=0, ge=0, le=10)
    visual_style_analysis: str = ""
    recommendations: list[str] = Field(default_factory=list)


class ParsedContent(BaseModel):
    url: str
    title: str | None = None
    h1: str | None = None
    first_paragraph: str | None = None
    analysis: CompetitorAnalysis | None = None
    error: str | None = None


class BaseResponse(BaseModel):
    success: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    error: str | None = None


class TextAnalysisResponse(BaseResponse):
    analysis: CompetitorAnalysis | None = None


class ImageAnalysisResponse(BaseResponse):
    analysis: ImageAnalysis | None = None


class ParseDemoResponse(BaseResponse):
    parsed_content: ParsedContent | None = None


class HistoryItem(BaseModel):
    type: str
    input_data: dict[str, Any]
    output_data: dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HistoryResponse(BaseResponse):
    history: list[HistoryItem] = Field(default_factory=list)
