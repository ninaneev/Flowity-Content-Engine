"""Schemas Pydantic para Posts."""
from datetime import datetime
from pydantic import BaseModel, Field, field_validator

# "to_approve": Claude wrote it with a proposed date; Nina approves it into "scheduled".
# "archived": out of the active pipeline; never picked by autopost (claims only take "scheduled").
VALID_STATUS = {"idea", "draft", "revised", "to_approve", "scheduled", "publishing", "published", "failed", "archived"}
# linkedin = Nina's profile, linkedin_company = Flowity page, article = flowity.ai, blog = ninaneev.github.io
VALID_CHANNELS = {"linkedin", "linkedin_company", "x", "newsletter", "article", "blog"}
VALID_WORKFLOWS = {"manual", "pi1", "pi2"}
# Chaves estáveis; os rótulos e cores ficam em frontend/src/lib/pillars.js
VALID_PILLARS = {
    "workflow", "proof", "build", "pov", "story",
    # Mon/Wed/Fri schedule of 7 Dec 2026 ("pov" above is Monday)
    "pesquisa", "site",
    # Flowity company page
    "company_method", "company_problem", "company_trust", "company_behind",
}


def _validar_workflow(v: str | None) -> str | None:
    """Fluxo de produção usado na medição de tempo (PI 2, T16)."""
    if v is None or v == "":
        return None
    if v not in VALID_WORKFLOWS:
        raise ValueError("workflow deve ser: manual, pi1 ou pi2")
    return v


def _validar_pillar(v: str | None) -> str | None:
    """Pilar de conteúdo do calendário; vazio vira None (sem pilar)."""
    if v is None or v == "":
        return None
    if v not in VALID_PILLARS:
        raise ValueError(f"pillar deve ser: {', '.join(sorted(VALID_PILLARS))}")
    return v


def _validar_status(v: str | None) -> str | None:
    if v is not None and v not in VALID_STATUS:
        raise ValueError(f"status must be one of: {', '.join(sorted(VALID_STATUS))}")
    return v


class PostBase(BaseModel):
    hook: str
    body: str | None = None
    cta: str | None = None
    short_x: str | None = None
    alt_title: str | None = None
    channel: str = "linkedin"
    tone: str | None = None
    objective: str | None = None
    format: str | None = None
    pillar: str | None = None
    status: str = "idea"
    scheduled_at: datetime | None = None
    generation_mode: str | None = None
    notes: str | None = None
    # Medição de tempo (PI 2, T16)
    external_minutes: int | None = Field(default=None, ge=0)
    tools_used: str | None = Field(default=None, max_length=200)
    workflow: str | None = None

    @field_validator("workflow")
    @classmethod
    def validate_workflow(cls, v: str | None) -> str | None:
        return _validar_workflow(v)

    @field_validator("pillar")
    @classmethod
    def validate_pillar(cls, v: str | None) -> str | None:
        return _validar_pillar(v)

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        if v not in VALID_CHANNELS:
            raise ValueError(f"channel must be: {', '.join(VALID_CHANNELS)}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return _validar_status(v)


class PostCreate(PostBase):
    source_ids: list[int] = []  # IDs of sources used to generate the post.


class PostUpdate(BaseModel):
    """All fields are optional for partial updates."""
    hook: str | None = None
    body: str | None = None
    cta: str | None = None
    short_x: str | None = None
    alt_title: str | None = None
    channel: str | None = None
    tone: str | None = None
    objective: str | None = None
    format: str | None = None
    pillar: str | None = None
    status: str | None = None
    scheduled_at: datetime | None = None
    notes: str | None = None
    # Medição de tempo (PI 2, T16)
    external_minutes: int | None = Field(default=None, ge=0)
    tools_used: str | None = Field(default=None, max_length=200)
    workflow: str | None = None

    @field_validator("workflow")
    @classmethod
    def validate_workflow(cls, v: str | None) -> str | None:
        return _validar_workflow(v)

    @field_validator("pillar")
    @classmethod
    def validate_pillar(cls, v: str | None) -> str | None:
        return _validar_pillar(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return _validar_status(v)


class PostResponse(PostBase):
    id: int
    published_at: datetime | None = None
    linkedin_post_urn: str | None = None
    reshare_urn: str | None = None
    created_at: datetime
    updated_at: datetime
    source_ids: list[int] = []
    # Image summary, so the pipeline can flag what needs fixing without opening the post.
    image_count: int = 0
    images_without_alt: int = 0
    images_not_in_bucket: int = 0

    model_config = {"from_attributes": True}


class CalendarPost(BaseModel):
    """Compact version for the calendar."""
    id: int
    hook: str
    channel: str
    status: str
    pillar: str | None = None
    scheduled_at: datetime | None = None
    updated_at: datetime | None = None
    image_count: int = 0
    images_without_alt: int = 0
    images_not_in_bucket: int = 0

    model_config = {"from_attributes": True}
