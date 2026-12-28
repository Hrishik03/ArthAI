import logging
import re
from datetime import datetime
from threading import Lock
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
import pymupdf
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .auth import SessionUser, require_user
from .languages import require_language
from .vocabulary import candidates, highlight_spans

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_user)])
MAX_PDF = 8 * 1024 * 1024
MAX_TEXT = 200_000
MAX_SECTIONS = 150
BUCKET = "arthai-documents"
PDF_LOCK = Lock()
logger = logging.getLogger(__name__)
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Mode = Literal["guided", "assisted", "independent"]


class Profile(BaseModel):
    language: str = Field(pattern=r"^[a-z]{2,3}-[A-Z]{2}$")
    proficiency: Literal["beginner", "intermediate", "advanced"]
    override_mode: Mode | None = None


class ProfileView(Profile):
    suggested_mode: Mode
    effective_mode: Mode


class Paste(BaseModel):
    title: Title
    text: str = Field(min_length=1, max_length=MAX_TEXT)


class Imported(BaseModel):
    id: UUID
    section_count: int


class Document(BaseModel):
    id: UUID
    title: str
    source_type: Literal["pdf", "paste"]
    created_at: datetime
    resume_section_id: UUID | None = None


class Progress(BaseModel):
    revision: int = Field(gt=0)
    offset: int = Field(ge=0, le=MAX_TEXT)
    completed: bool


class SavedProgress(BaseModel):
    section_id: UUID
    resume_offset: int
    completed_at: datetime | None


class SectionSummary(BaseModel):
    id: UUID
    ordinal: int
    title: str


class Section(SectionSummary):
    text: str
    revision: int
    mode: Mode
    highlights: list[tuple[int, int]] = Field(default_factory=list)
    resume_offset: int = 0
    completed_at: datetime | None = None


class DocumentPage(BaseModel):
    items: list[Document]
    next_cursor: UUID | None


class SectionPage(BaseModel):
    items: list[SectionSummary]
    next_cursor: int | None


class ReadingStore:
    def __init__(self, request: Request):
        settings = request.app.state.settings
        self.client = request.app.state.auth_client
        self.url = str(settings.supabase_url).rstrip("/")
        self.headers = {
            "apikey": settings.supabase_publishable_key.get_secret_value(),
            "Authorization": request.headers["Authorization"],
        }

    async def send(self, method, path, *, headers=None, **kwargs):
        try:
            return await self.client.request(
                method, f"{self.url}{path}", headers={**self.headers, **(headers or {})}, **kwargs,
            )
        except httpx.RequestError:
            raise HTTPException(503, "Reading storage is temporarily unavailable.") from None

    async def rows(self, table, **params):
        response = await self.send("GET", f"/rest/v1/{table}", params=params)
        if not response.is_success:
            raise HTTPException(503, "Reading storage is temporarily unavailable.")
        return response.json()

    async def rpc(self, operation, payload):
        response = await self.send("POST", f"/rest/v1/rpc/{operation}", json=payload)
        if response.status_code in (404, 409, 422):
            try:
                code = response.json().get("code")
            except ValueError:
                code = None
            errors = {"PT404": (404, "Section not found."),
                      "PT409": (409, "Section revision changed. Reload the section."),
                      "PT422": (422, "Invalid reading offset or completion.")}
            if operation == "rate_reading_review":
                errors = {"PT404": (404, "Review card not found."),
                          "PT409": (409, "This card is not due or the submission key is already in use."),
                          "PT422": (422, "Invalid review rating.")}
            if code in errors:
                raise HTTPException(*errors[code])
        if not response.is_success:
            raise HTTPException(503, "Reading storage is temporarily unavailable.")
        return response.json()


def profile_view(row):
    return ProfileView(**row, effective_mode=row.get("override_mode") or row["suggested_mode"])


@router.get("/profile", response_model=ProfileView)
async def get_profile(store: ReadingStore = Depends()):
    rows = await store.rows("profiles", select="language,proficiency,suggested_mode,override_mode", limit=1)
    if not rows:
        raise HTTPException(404, "Reader profile has not been created.")
    return profile_view(rows[0])


@router.put("/profile", response_model=ProfileView)
async def put_profile(profile: Profile, store: ReadingStore = Depends()):
    require_language(profile.language)
    row = await store.rpc("save_reading_profile", {
        "p_language": profile.language, "p_proficiency": profile.proficiency,
        "p_override": profile.override_mode,
    })
    return profile_view(row)


def extract_pdf(data):
    if not data.startswith(b"%PDF-"):
        raise HTTPException(422, "Upload a valid PDF or paste the text.")
    try:
        with PDF_LOCK, pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise HTTPException(422, "Upload an unlocked PDF or paste the text.")
            if len(pdf) > MAX_SECTIONS:
                raise HTTPException(413, f"PDFs may contain at most {MAX_SECTIONS} pages.")
            sections = []
            total = 0
            for page in pdf:
                text = page.get_text(sort=True).replace("\x00", "").strip()
                total += len(text)
                if total > MAX_TEXT:
                    raise HTTPException(413, "The extracted text exceeds 200,000 characters.")
                if text:
                    sections.append(text)
    except (pymupdf.FileDataError, RuntimeError, ValueError):
        raise HTTPException(422, "This PDF could not be read. Paste the text instead.") from None
    if not sections:
        raise HTTPException(422, "This PDF has no extractable text. Paste the text instead.")
    return sections


async def bounded_request(request: Request, limit: int) -> Request:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise HTTPException(413, "Upload exceeds the request size limit.")
        body.extend(chunk)

    async def receive():
        return {"type": "http.request", "body": bytes(body), "more_body": False}

    return Request(request.scope, receive)


async def import_input(request):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if content_type not in ("application/json", "multipart/form-data"):
        raise HTTPException(415, "Send JSON with title/text or a form with title/file.")
    limit = MAX_PDF + 64 * 1024 if content_type == "multipart/form-data" else MAX_TEXT * 12 + 4096
    bounded = await bounded_request(request, limit)
    try:
        if content_type == "application/json":
            payload = Paste.model_validate_json(await bounded.body())
            sections = [part.strip() for part in re.split(r"\r?\n[ \t]*\r?\n", payload.text) if part.strip()]
            if not sections or len(sections) > MAX_SECTIONS:
                raise HTTPException(422, f"Paste text containing 1 to {MAX_SECTIONS} paragraphs.")
            if "\x00" in payload.text:
                raise HTTPException(422, "Pasted text contains an unsupported null character.")
            return payload.title, sections, None

        async with bounded.form(max_files=1, max_fields=1, max_part_size=4096) as form:
            title = Paste.model_validate({"title": form.get("title"), "text": "pdf"}).title
            file = form.get("file")
            if not isinstance(file, UploadFile):
                raise HTTPException(422, "Provide a PDF in the file field.")
            data = await file.read(MAX_PDF + 1)
        if len(data) > MAX_PDF:
            raise HTTPException(413, "PDFs may be at most 8 MiB.")
        return title, await run_in_threadpool(extract_pdf, data), data
    except ValidationError:
        raise HTTPException(422, "Provide a title and valid reading material.") from None


@router.post("/documents", status_code=201, response_model=Imported, openapi_extra={
    "requestBody": {"required": True, "content": {
        "application/json": {"schema": Paste.model_json_schema()},
        "multipart/form-data": {"schema": {
            "type": "object", "required": ["title", "file"], "properties": {
                "title": {"type": "string", "maxLength": 200},
                "file": {"type": "string", "format": "binary"},
            },
        }},
    }},
})
async def import_document(
    request: Request, store: ReadingStore = Depends(), user: SessionUser = Depends(require_user),
):
    title, sections, pdf = await import_input(request)
    doc_id = str(uuid4())
    key = f"{user.id}/{doc_id}.pdf"
    payload = {"p_id": doc_id, "p_title": title, "p_source": "pdf" if pdf else "paste",
               "p_sections": sections}
    if pdf is None:
        return await store.rpc("import_reading_document", payload)
    uploaded = await store.send("POST", f"/storage/v1/object/{BUCKET}/{key}",
                                headers={"Content-Type": "application/pdf"}, content=pdf)
    if not uploaded.is_success:
        raise HTTPException(503, "The PDF could not be stored.")
    response = await store.send("POST", "/rest/v1/rpc/import_reading_document", json=payload)
    if response.is_success:
        return response.json()
    # A database rejection is safe to compensate. A timeout may already have committed.
    if 400 <= response.status_code < 500 and response.status_code != 408:
        try:
            cleanup = await store.send("DELETE", f"/storage/v1/object/{BUCKET}", json={"prefixes": [key]})
            if not cleanup.is_success:
                logger.warning("PDF cleanup failed for document %s", doc_id)
        except HTTPException:
            logger.warning("PDF cleanup could not be confirmed for document %s", doc_id)
    raise HTTPException(503, "The PDF import could not be confirmed.")


@router.get("/documents", response_model=DocumentPage)
async def list_documents(cursor: UUID | None = None, store: ReadingStore = Depends()):
    filters = {"id": f"gt.{cursor}"} if cursor else {}
    rows = await store.rows("documents", select="id,title,source_type,created_at", order="id.asc",
                            import_state="eq.ready", limit=21, **filters)
    items = rows[:20]
    if items:
        progress = await store.rpc("reading_resume", {"p_documents": [row["id"] for row in items]})
        resume = {row["document_id"]: row["section_id"] for row in progress}
        for row in items:
            row["resume_section_id"] = resume.get(row["id"])
    return DocumentPage(items=items, next_cursor=items[-1]["id"] if len(rows) > 20 else None)


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: UUID, user: SessionUser = Depends(require_user), store: ReadingStore = Depends(),
):
    filters = {"id": f"eq.{document_id}", "user_id": f"eq.{user.id}"}
    rows = await store.rows("documents", select="source_type", **filters)
    if rows and rows[0]["source_type"] == "pdf":
        # Delete storage first so a transient failure leaves the row available for retry.
        response = await store.send("DELETE", f"/storage/v1/object/{BUCKET}",
                                    json={"prefixes": [f"{user.id}/{document_id}.pdf"]})
        if not response.is_success:
            raise HTTPException(503, "The PDF could not be removed. Please try again.")
    if rows:
        response = await store.send("DELETE", "/rest/v1/documents", params=filters,
                                    headers={"Prefer": "return=representation"})
        if not response.is_success or not response.json():
            if not response.is_success or await store.rows("documents", select="id", **filters):
                raise HTTPException(503, "The library entry could not be removed. Please try again.")
    return {"deleted": True}


@router.get("/documents/{document_id}/sections", response_model=SectionPage)
async def list_sections(document_id: UUID, cursor: int | None = None, store: ReadingStore = Depends()):
    documents = await store.rows("documents", select="id", id=f"eq.{document_id}", limit=1)
    if not documents:
        raise HTTPException(404, "Document not found.")
    filters = {"ordinal": f"gt.{cursor}"} if cursor is not None else {}
    rows = await store.rows("sections", select="id,ordinal", document_id=f"eq.{document_id}",
                            order="ordinal.asc", limit=51, **filters)
    items = [SectionSummary(**row, title=f"Section {row['ordinal'] + 1}") for row in rows[:50]]
    return SectionPage(items=items, next_cursor=items[-1].ordinal if len(rows) > 50 else None)


@router.get("/sections/{section_id}", response_model=Section)
async def get_section(section_id: UUID, store: ReadingStore = Depends()):
    rows = await store.rows("sections", select="id,ordinal,text,revision", id=f"eq.{section_id}", limit=1)
    if not rows:
        raise HTTPException(404, "Section not found.")
    row = rows[0]
    profiles = await store.rows("profiles", select="override_mode,suggested_mode,proficiency", limit=1)
    profile = profiles[0] if profiles else {}
    mode = profile.get("override_mode") or profile.get("suggested_mode", "guided")
    words = candidates(row["text"], mode, profile.get("proficiency", "beginner"))
    known = set()
    if words:
        mastery = await store.rows(
            "mastery", select="item_key", item_type="eq.vocabulary",
            item_key=f"in.({','.join(words)})", score="gte.80", independent_successes="gte.2",
        )
        known = {item["item_key"] for item in mastery}
    progress = await store.rows("reading_progress", select="resume_offset,completed_at",
                                section_id=f"eq.{section_id}", limit=1)
    return Section(**row, title=f"Section {row['ordinal'] + 1}",
                   mode=mode, highlights=highlight_spans(words, known, mode),
                   **(progress[0] if progress else {}))


@router.put("/sections/{section_id}/progress", response_model=SavedProgress)
async def save_progress(section_id: UUID, progress: Progress, store: ReadingStore = Depends()):
    return await store.rpc("save_reading_progress", {
        "p_section": str(section_id), "p_revision": progress.revision,
        "p_offset": progress.offset, "p_completed": progress.completed,
    })
