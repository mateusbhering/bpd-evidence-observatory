"""NCBI PubMed E-utilities ingestion for high-evidence BPD clinical literature."""

from __future__ import annotations

import argparse
import logging
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from config import get_raw_dir
from ingestion.common import PoliteHttpClient, compute_content_hash, utc_now_iso, write_jsonl

logger = logging.getLogger(__name__)

PUBMED_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

DEFAULT_PUBMED_QUERY = (
    '("Borderline Personality Disorder"[MeSH Terms] OR "borderline personality disorder"[Title/Abstract]) '
    "AND ("
    "randomized controlled trial[Publication Type] OR "
    "meta-analysis[Publication Type] OR "
    "systematic review[Publication Type] OR "
    "clinical trial[Publication Type] OR "
    "longitudinal[Title/Abstract] OR "
    "remission[Title/Abstract] OR "
    "recovery[Title/Abstract] OR "
    "dialectical behavior therapy[Title/Abstract] OR "
    "mentalization-based[Title/Abstract] OR "
    "schema therapy[Title/Abstract]"
    ") AND hasabstract[text]"
)


def _elem_text(elem: ET.Element | None) -> str:
    if elem is None:
        return ""
    return re.sub(r"\s+", " ", "".join(elem.itertext())).strip()


def _parse_pub_year(article_elem: ET.Element) -> int | None:
    year_el = article_elem.find(".//Journal/JournalIssue/PubDate/Year")
    if year_el is not None and year_el.text:
        try:
            return int(year_el.text.strip())
        except ValueError:
            pass
    medline_date = article_elem.find(".//Journal/JournalIssue/PubDate/MedlineDate")
    if medline_date is not None and medline_date.text:
        match = re.search(r"\b(19\d{2}|20\d{2})\b", medline_date.text)
        if match:
            return int(match.group(1))
    article_date_year = article_elem.find(".//ArticleDate/Year")
    if article_date_year is not None and article_date_year.text:
        try:
            return int(article_date_year.text.strip())
        except ValueError:
            pass
    return None


def parse_pubmed_xml(xml_text: str, fetched_at: str | None = None) -> list[dict[str, Any]]:
    """Parse an NCBI PubMed ``efetch`` XML response into normalized raw article records."""
    if not xml_text or not xml_text.strip():
        return []

    root = ET.fromstring(xml_text)
    ts = fetched_at or utc_now_iso()
    articles: list[dict[str, Any]] = []

    for pubmed_article in root.findall(".//PubmedArticle"):
        medline = pubmed_article.find("MedlineCitation")
        if medline is None:
            continue
        pmid = _elem_text(medline.find("PMID"))
        if not pmid:
            continue

        article_el = medline.find("Article")
        if article_el is None:
            continue

        title = _elem_text(article_el.find("ArticleTitle"))
        if not title:
            continue

        # Join structured AbstractText sections cleanly
        abstract_parts: list[str] = []
        for abs_el in article_el.findall(".//Abstract/AbstractText"):
            section_text = _elem_text(abs_el)
            if not section_text:
                continue
            label = (abs_el.attrib.get("Label") or "").strip()
            if label and not section_text.upper().startswith(label.upper()):
                abstract_parts.append(f"{label}: {section_text}")
            else:
                abstract_parts.append(section_text)
        abstract = " ".join(abstract_parts).strip()

        # DOI from ArticleIdList or ELocationID
        doi: str | None = None
        for aid in pubmed_article.findall(".//PubmedData/ArticleIdList/ArticleId"):
            if (aid.attrib.get("IdType") or "").lower() == "doi":
                doi = _elem_text(aid).lower() or None
                break
        if not doi:
            for eloc in article_el.findall("ELocationID"):
                if (eloc.attrib.get("EIdType") or "").lower() == "doi":
                    doi = _elem_text(eloc).lower() or None
                    break

        pub_year = _parse_pub_year(article_el)
        journal = _elem_text(article_el.find(".//Journal/Title")) or _elem_text(
            article_el.find(".//Journal/ISOAbbreviation")
        ) or None

        publication_types = [
            _elem_text(pt)
            for pt in article_el.findall(".//PublicationTypeList/PublicationType")
            if _elem_text(pt)
        ]

        mesh_terms = [
            _elem_text(mh)
            for mh in medline.findall(".//MeshHeadingList/MeshHeading/DescriptorName")
            if _elem_text(mh)
        ]

        affiliations: list[str] = []
        for aff_el in article_el.findall(".//AuthorList/Author/AffiliationInfo/Affiliation"):
            aff_text = _elem_text(aff_el)
            if aff_text and aff_text not in affiliations:
                affiliations.append(aff_text)

        journal_country = _elem_text(medline.find(".//MedlineJournalInfo/Country")) or None
        country_hint = affiliations[0] if affiliations else None

        stable_record: dict[str, Any] = {
            "pmid": pmid,
            "doi": doi,
            "title": title,
            "abstract": abstract,
            "publication_year": pub_year,
            "journal": journal,
            "publication_types": publication_types,
            "mesh_terms": mesh_terms,
            "affiliations": affiliations[:20],
            "country_hint": country_hint,
            "journal_country": journal_country,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        }
        stable_record["record_hash"] = compute_content_hash(stable_record)
        stable_record["fetched_at"] = ts
        articles.append(stable_record)

    return articles


def ingest_pubmed(
    max_articles: int = 800,
    batch_size: int = 100,
    query: str = DEFAULT_PUBMED_QUERY,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Search and fetch BPD clinical evidence articles from NCBI PubMed E-utilities."""
    target_dir = output_dir or (get_raw_dir() / "pubmed")
    output_path = target_dir / "articles.jsonl"
    fetched_at = utc_now_iso()

    api_key = os.environ.get("NCBI_API_KEY", "").strip() or None
    email = os.environ.get("NCBI_EMAIL", "bpd-observatory@example.org")
    rate_interval = 0.15 if api_key else 0.40

    common_params: dict[str, Any] = {"tool": "bpd_evidence_observatory", "email": email}
    if api_key:
        common_params["api_key"] = api_key

    pmids: list[str] = []
    with PoliteHttpClient(min_interval_seconds=rate_interval, timeout_seconds=40.0) as client:
        retstart = 0
        while len(pmids) < max_articles:
            retmax = min(500, max_articles - len(pmids))
            search_params = {
                **common_params,
                "db": "pubmed",
                "term": query,
                "retmode": "json",
                "sort": "relevance",
                "retstart": retstart,
                "retmax": retmax,
            }
            logger.info("Searching PubMed (retstart=%d, retmax=%d)", retstart, retmax)
            search_resp = client.get_json(PUBMED_ESEARCH_URL, params=search_params)
            id_list = (search_resp.get("esearchresult") or {}).get("idlist") or []
            if not id_list:
                break
            pmids.extend(str(pid) for pid in id_list)
            retstart += len(id_list)
            if len(id_list) < retmax:
                break

        # Deduplicate while preserving search order
        unique_pmids = list(dict.fromkeys(pmids))[:max_articles]
        logger.info("Fetching %d PubMed abstracts in batches of %d", len(unique_pmids), batch_size)

        articles_by_pmid: dict[str, dict[str, Any]] = {}
        for idx in range(0, len(unique_pmids), batch_size):
            batch = unique_pmids[idx : idx + batch_size]
            fetch_params = {
                **common_params,
                "db": "pubmed",
                "id": ",".join(batch),
                "retmode": "xml",
            }
            parsed_batch: list[dict[str, Any]] = []
            for attempt in range(3):
                try:
                    xml_text = client.get_text(PUBMED_EFETCH_URL, params=fetch_params)
                    parsed_batch = parse_pubmed_xml(xml_text, fetched_at=fetched_at)
                    break
                except (ET.ParseError, Exception) as exc:
                    if attempt < 2:
                        logger.warning(
                            "PubMed efetch/XML parse error for batch %d (attempt %d/3): %s",
                            idx // batch_size + 1,
                            attempt + 1,
                            exc,
                        )
                        time.sleep(1.5 * (attempt + 1))
                    else:
                        logger.error(
                            "Skipping PubMed batch %d after 3 failed attempts: %s",
                            idx // batch_size + 1,
                            exc,
                        )
            for article in parsed_batch:
                articles_by_pmid[article["pmid"]] = article

    ordered = sorted(
        articles_by_pmid.values(),
        key=lambda r: (-(r.get("publication_year") or 0), r["pmid"]),
    )
    return write_jsonl(
        records=ordered,
        output_path=output_path,
        source_id="pubmed",
        source_name="NCBI PubMed E-utilities",
        source_url="https://pubmed.ncbi.nlm.nih.gov",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingest BPD literature from NCBI PubMed")
    parser.add_argument("--max-articles", type=int, default=800)
    args = parser.parse_args()
    manifest = ingest_pubmed(max_articles=args.max_articles)
    logger.info("PubMed ingestion finished: %s", manifest)


if __name__ == "__main__":
    main()
