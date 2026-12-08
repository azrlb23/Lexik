from __future__ import annotations

import html
import re
import uuid
import xml.etree.ElementTree as ET

import httpx

from scripts.harvest_sources import _clean_text

DOAJ_QUERIES = (
    "indonesia", "pendidikan", "kesehatan", "ekonomi", "hukum",
    "teknologi", "machine learning", "education", "public health", "computer science",
)
ARXIV_CATEGORIES = ("cs.AI", "cs.CL", "cs.LG", "cs.CV", "cs.SE", "stat.ML", "math.OC", "physics.soc-ph")
CROSSREF_QUERIES = (
    "indonesia pendidikan", "kesehatan masyarakat", "ekonomi pembangunan",
    "hukum tata negara", "teknologi informasi", "kecerdasan buatan",
    "deep learning", "natural language processing", "software engineering", "climate change",
)
WIKI_ID_QUERIES = (
    "kecerdasan buatan", "pembelajaran mesin", "sistem informasi", "rekayasa perangkat lunak",
    "ilmu komputer", "ekonomi", "hukum", "kesehatan", "pendidikan", "fisika", "biologi", "kimia",
    "psikologi", "sosiologi", "manajemen", "akuntansi", "pertanian", "sejarah",
)
ID_ACADEMIC_QUERIES = (
    "manajemen pemasaran", "akuntansi keuangan", "keperawatan", "pendidikan guru", "hukum pidana",
    "teknik informatika", "psikologi", "pertanian", "sistem informasi", "kesehatan masyarakat",
)
WIKI_EN_QUERIES = (
    "artificial intelligence", "machine learning", "natural language processing",
    "software engineering", "computer science", "public health", "economics", "constitutional law",
)
OAI_ENDPOINTS = (
    ("ui_scholarhub", "https://scholarhub.ui.ac.id/do/oai/"),
    ("ugm_jkg", "https://jurnal.ugm.ac.id/index.php/jkg/oai"),
    ("undip_jat", "https://ejournal.undip.ac.id/index.php/jat/oai"),
    ("unpad_sosio", "https://jurnal.unpad.ac.id/sosiohumaniora/oai"),
    ("itb_jict", "https://journals.itb.ac.id/index.php/jict/oai"),
)
EPMC_QUERIES = (
    "indonesia health", "machine learning medicine", "public health policy",
    "epidemiology", "clinical nlp", "infectious disease",
)

OAI_NS = {"oai": "http://www.openarchives.org/OAI/2.0/", "dc": "http://purl.org/dc/elements/1.1/"}
_TAG_RE = re.compile(r"<[^>]+>")
_YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


def _strip_tags(raw: object, limit: int = 0) -> str:
    return _clean_text(_TAG_RE.sub(" ", html.unescape(str(raw or ""))), limit)


def _extract_year(raw: object) -> str:
    m = _YEAR_RE.search(str(raw or ""))
    return m.group(0) if m else ""


def fetch_crossref_batch(
    client: httpx.Client, query: str, offset: int = 0, rows: int = 100
) -> list[dict[str, str]]:
    params = {"query": query, "filter": "has-abstract:true", "rows": rows, "offset": offset, "mailto": "admin@veritext.ai"}
    resp = client.get("https://api.crossref.org/works", params=params)
    resp.raise_for_status()
    msg = (resp.json() if resp.content else {}).get("message") or {}
    items: list[dict[str, str]] = []
    for work in msg.get("items") or []:
        if not isinstance(work, dict):
            continue
        titles = work.get("title")
        title = titles[0] if isinstance(titles, list) and titles else ""
        subjects = work.get("subject")
        cat = subjects[0] if isinstance(subjects, list) and subjects else "Crossref"
        date_obj = work.get("issued") or work.get("published-print") or work.get("published-online") or {}
        parts = date_obj.get("date-parts") if isinstance(date_obj, dict) else None
        yr = parts[0][0] if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0] else ""
        doi = str(work.get("DOI") or "").strip() or uuid.uuid4().hex[:12]
        items.append({
            "source_key": f"cr_{doi}", "title": _strip_tags(title, 490),
            "abstract": _strip_tags(work.get("abstract")), "category": _clean_text(cat, 250), "year": _clean_text(yr, 20),
        })
    return items


def fetch_wikipedia_batch(client: httpx.Client, lang: str, query: str, limit: int = 40) -> list[dict[str, str]]:
    params = {
        "action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": limit,
        "prop": "extracts", "exintro": 1, "explaintext": 1, "exlimit": "max", "format": "json",
    }
    resp = client.get(f"https://{lang}.wikipedia.org/w/api.php", params=params)
    resp.raise_for_status()
    pages = ((resp.json() if resp.content else {}).get("query") or {}).get("pages") or {}
    items: list[dict[str, str]] = []
    for page in pages.values() if isinstance(pages, dict) else []:
        if not isinstance(page, dict):
            continue
        pid = str(page.get("pageid") or uuid.uuid4().hex[:12])
        items.append({
            "source_key": f"wiki_{lang}_{pid}", "title": _clean_text(page.get("title"), 490),
            "abstract": _clean_text(page.get("extract")), "category": f"Wikipedia ({lang.upper()})", "year": "",
        })
    return items


def fetch_oai_pmh_batch(
    client: httpx.Client, base_url: str, source_tag: str, max_records: int = 100
) -> list[dict[str, str]]:
    resp = client.get(base_url, params={"verb": "ListRecords", "metadataPrefix": "oai_dc"})
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    items: list[dict[str, str]] = []
    for rec in root.findall(".//oai:record", OAI_NS):
        if len(items) >= max_records:
            break
        raw_id = (rec.findtext("oai:header/oai:identifier", default="", namespaces=OAI_NS) or "").strip()
        rec_id = raw_id.rsplit(":", 1)[-1].rsplit("/", 1)[-1] or uuid.uuid4().hex[:12]
        descs = [_strip_tags(el.text) for el in rec.findall(".//dc:description", OAI_NS) if el.text]
        abstract = max(descs, key=len, default="")
        items.append({
            "source_key": f"oai_{source_tag}_{rec_id}",
            "title": _strip_tags(rec.findtext(".//dc:title", default="", namespaces=OAI_NS), 490),
            "abstract": abstract,
            "category": _clean_text(rec.findtext(".//dc:subject", default="", namespaces=OAI_NS) or source_tag, 250),
            "year": _extract_year(rec.findtext(".//dc:date", default="", namespaces=OAI_NS)),
        })
    return items


def fetch_europe_pmc_batch(client: httpx.Client, query: str, page_size: int = 100) -> list[dict[str, str]]:
    params = {"query": f"{query} HAS_ABSTRACT:Y", "format": "json", "resultType": "core", "pageSize": page_size}
    resp = client.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params=params)
    resp.raise_for_status()
    results = ((resp.json() if resp.content else {}).get("resultList") or {}).get("result") or []
    items: list[dict[str, str]] = []
    for rec in results:
        if not isinstance(rec, dict):
            continue
        rid = str(rec.get("id") or rec.get("pmid") or rec.get("pmcid") or uuid.uuid4().hex[:12])
        j_info = rec.get("journalInfo")
        journal = j_info.get("journal") if isinstance(j_info, dict) else None
        cat = (journal.get("title") if isinstance(journal, dict) else None) or rec.get("pubType") or "Europe PMC"
        items.append({
            "source_key": f"epmc_{rid}", "title": _strip_tags(rec.get("title"), 490),
            "abstract": _strip_tags(rec.get("abstractText")), "category": _clean_text(cat, 250),
            "year": _clean_text(rec.get("pubYear"), 20),
        })
    return items
