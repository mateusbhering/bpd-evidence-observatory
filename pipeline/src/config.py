"""Shared configuration, filesystem paths, taxonomy loaders, and country metadata.

All paths honor environment variable overrides (for Docker / Airflow containers)
while defaulting cleanly to the repository root for local execution.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PIPELINE_VERSION = "1.0.0"

# Default repository root inferred from pipeline/src/config.py
_DEFAULT_ROOT = Path(__file__).resolve().parents[2]


def get_project_root() -> Path:
    """Return the root directory of the repository or container mount."""
    return Path(os.environ.get("BPD_PROJECT_ROOT", str(_DEFAULT_ROOT))).resolve()


def get_data_dir() -> Path:
    """Return the base Lakehouse data directory (`data/`)."""
    return Path(os.environ.get("BPD_DATA_DIR", str(get_project_root() / "data"))).resolve()


def get_raw_dir() -> Path:
    return get_data_dir() / "raw"


def get_bronze_dir() -> Path:
    return get_data_dir() / "bronze"


def get_silver_dir() -> Path:
    return get_data_dir() / "silver"


def get_gold_dir() -> Path:
    return get_data_dir() / "gold"


def get_config_dir() -> Path:
    """Return the directory holding `clinical_taxonomy.json` and `longitudinal_benchmarks.json`."""
    return Path(
        os.environ.get("BPD_CONFIG_DIR", str(get_project_root() / "pipeline" / "config"))
    ).resolve()


def get_web_data_dir() -> Path:
    """Return the static frontend Gold JSON directory (`web/public/data/`)."""
    return Path(
        os.environ.get("BPD_WEB_DATA_DIR", str(get_project_root() / "web" / "public" / "data"))
    ).resolve()


def load_clinical_taxonomy(path: Path | None = None) -> dict[str, Any]:
    """Load and validate `pipeline/config/clinical_taxonomy.json`."""
    target = path or (get_config_dir() / "clinical_taxonomy.json")
    if not target.exists():
        raise FileNotFoundError(
            f"Clinical taxonomy config not found at {target}. "
            "Ensure pipeline/config/clinical_taxonomy.json exists."
        )
    with target.open("r", encoding="utf-8") as fh:
        taxonomy = json.load(fh)

    required_keys = {"therapies", "outcome_domains", "study_designs", "result_directions"}
    missing = required_keys - set(taxonomy.keys())
    if missing:
        raise ValueError(f"clinical_taxonomy.json is missing required keys: {sorted(missing)}")
    return taxonomy


def load_longitudinal_benchmarks(path: Path | None = None) -> dict[str, Any]:
    """Load `pipeline/config/longitudinal_benchmarks.json`."""
    target = path or (get_config_dir() / "longitudinal_benchmarks.json")
    if not target.exists():
        raise FileNotFoundError(
            f"Longitudinal benchmarks config not found at {target}. "
            "Ensure pipeline/config/longitudinal_benchmarks.json exists."
        )
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@dataclass(frozen=True)
class CountryInfo:
    """Canonical country metadata joining ClinicalTrials, OpenAlex, PubMed, and WHO GHO."""

    iso3: str
    iso2: str
    name_en: str
    name_pt: str
    region: str
    aliases: tuple[str, ...] = ()


# Comprehensive global country registry covering major BPD research hubs & WHO regions
COUNTRIES: tuple[CountryInfo, ...] = (
    CountryInfo("USA", "US", "United States", "Estados Unidos", "Americas", ("united states of america", "u.s.", "u.s.a.", "us", "usa")),
    CountryInfo("GBR", "GB", "United Kingdom", "Reino Unido", "Europe", ("uk", "england", "scotland", "wales", "northern ireland", "great britain")),
    CountryInfo("DEU", "DE", "Germany", "Alemanha", "Europe", ("deutschland", "federal republic of germany")),
    CountryInfo("NLD", "NL", "Netherlands", "Países Baixos", "Europe", ("the netherlands", "holland")),
    CountryInfo("AUS", "AU", "Australia", "Austrália", "Western Pacific", ()),
    CountryInfo("CAN", "CA", "Canada", "Canadá", "Americas", ()),
    CountryInfo("ESP", "ES", "Spain", "Espanha", "Europe", ("españa",)),
    CountryInfo("ITA", "IT", "Italy", "Itália", "Europe", ("italia",)),
    CountryInfo("FRA", "FR", "France", "França", "Europe", ()),
    CountryInfo("CHE", "CH", "Switzerland", "Suíça", "Europe", ("schweiz", "suisse")),
    CountryInfo("SWE", "SE", "Sweden", "Suécia", "Europe", ("sverige",)),
    CountryInfo("NOR", "NO", "Norway", "Noruega", "Europe", ("norge",)),
    CountryInfo("DNK", "DK", "Denmark", "Dinamarca", "Europe", ("danmark",)),
    CountryInfo("FIN", "FI", "Finland", "Finlândia", "Europe", ("suomi",)),
    CountryInfo("BEL", "BE", "Belgium", "Bélgica", "Europe", ()),
    CountryInfo("AUT", "AT", "Austria", "Áustria", "Europe", ("österreich",)),
    CountryInfo("IRL", "IE", "Ireland", "Irlanda", "Europe", ()),
    CountryInfo("PRT", "PT", "Portugal", "Portugal", "Europe", ()),
    CountryInfo("POL", "PL", "Poland", "Polônia", "Europe", ()),
    CountryInfo("CZE", "CZ", "Czechia", "República Tcheca", "Europe", ("czech republic",)),
    CountryInfo("HUN", "HU", "Hungary", "Hungria", "Europe", ()),
    CountryInfo("GRC", "GR", "Greece", "Grécia", "Europe", ()),
    CountryInfo("ROU", "RO", "Romania", "Romênia", "Europe", ()),
    CountryInfo("HRV", "HR", "Croatia", "Croácia", "Europe", ()),
    CountryInfo("SRB", "RS", "Serbia", "Sérvia", "Europe", ()),
    CountryInfo("TUR", "TR", "Turkey", "Turquia", "Europe", ("türkiye", "turkiye")),
    CountryInfo("RUS", "RU", "Russia", "Rússia", "Europe", ("russian federation",)),
    CountryInfo("ISR", "IL", "Israel", "Israel", "Europe", ()),
    CountryInfo("BRA", "BR", "Brazil", "Brasil", "Americas", ("brasil",)),
    CountryInfo("MEX", "MX", "Mexico", "México", "Americas", ("méxico",)),
    CountryInfo("ARG", "AR", "Argentina", "Argentina", "Americas", ()),
    CountryInfo("CHL", "CL", "Chile", "Chile", "Americas", ()),
    CountryInfo("COL", "CO", "Colombia", "Colômbia", "Americas", ()),
    CountryInfo("PER", "PE", "Peru", "Peru", "Americas", ()),
    CountryInfo("URY", "UY", "Uruguay", "Uruguai", "Americas", ()),
    CountryInfo("ECU", "EC", "Ecuador", "Equador", "Americas", ()),
    CountryInfo("CRI", "CR", "Costa Rica", "Costa Rica", "Americas", ()),
    CountryInfo("CHN", "CN", "China", "China", "Western Pacific", ("people's republic of china", "hong kong", "macau")),
    CountryInfo("JPN", "JP", "Japan", "Japão", "Western Pacific", ()),
    CountryInfo("KOR", "KR", "South Korea", "Coreia do Sul", "Western Pacific", ("republic of korea", "korea, republic of", "korea")),
    CountryInfo("TWN", "TW", "Taiwan", "Taiwan", "Western Pacific", ("taiwan, province of china",)),
    CountryInfo("SGP", "SG", "Singapore", "Singapura", "Western Pacific", ()),
    CountryInfo("NZL", "NZ", "New Zealand", "Nova Zelândia", "Western Pacific", ()),
    CountryInfo("MYS", "MY", "Malaysia", "Malásia", "Western Pacific", ()),
    CountryInfo("PHL", "PH", "Philippines", "Filipinas", "Western Pacific", ()),
    CountryInfo("VNM", "VN", "Vietnam", "Vietnã", "Western Pacific", ("viet nam",)),
    CountryInfo("IND", "IN", "India", "Índia", "South-East Asia", ()),
    CountryInfo("THA", "TH", "Thailand", "Tailândia", "South-East Asia", ()),
    CountryInfo("IDN", "ID", "Indonesia", "Indonésia", "South-East Asia", ()),
    CountryInfo("LKA", "LK", "Sri Lanka", "Sri Lanka", "South-East Asia", ()),
    CountryInfo("BGD", "BD", "Bangladesh", "Bangladesh", "South-East Asia", ()),
    CountryInfo("NPL", "NP", "Nepal", "Nepal", "South-East Asia", ()),
    CountryInfo("IRN", "IR", "Iran", "Irã", "Eastern Mediterranean", ("iran (islamic republic of)", "iran, islamic republic of")),
    CountryInfo("EGY", "EG", "Egypt", "Egito", "Eastern Mediterranean", ()),
    CountryInfo("SAU", "SA", "Saudi Arabia", "Arábia Saudita", "Eastern Mediterranean", ()),
    CountryInfo("ARE", "AE", "United Arab Emirates", "Emirados Árabes Unidos", "Eastern Mediterranean", ("uae",)),
    CountryInfo("QAT", "QA", "Qatar", "Catar", "Eastern Mediterranean", ()),
    CountryInfo("JOR", "JO", "Jordan", "Jordânia", "Eastern Mediterranean", ()),
    CountryInfo("LBN", "LB", "Lebanon", "Líbano", "Eastern Mediterranean", ()),
    CountryInfo("PAK", "PK", "Pakistan", "Paquistão", "Eastern Mediterranean", ()),
    CountryInfo("MAR", "MA", "Morocco", "Marrocos", "Eastern Mediterranean", ()),
    CountryInfo("TUN", "TN", "Tunisia", "Tunísia", "Eastern Mediterranean", ()),
    CountryInfo("ZAF", "ZA", "South Africa", "África do Sul", "Africa", ()),
    CountryInfo("NGA", "NG", "Nigeria", "Nigéria", "Africa", ()),
    CountryInfo("KEN", "KE", "Kenya", "Quênia", "Africa", ()),
    CountryInfo("ETH", "ET", "Ethiopia", "Etiópia", "Africa", ()),
    CountryInfo("GHA", "GH", "Ghana", "Gana", "Africa", ()),
    CountryInfo("UGA", "UG", "Uganda", "Uganda", "Africa", ()),
    CountryInfo("TZA", "TZ", "Tanzania", "Tanzânia", "Africa", ("united republic of tanzania",)),
    CountryInfo("ISL", "IS", "Iceland", "Islândia", "Europe", ()),
    CountryInfo("EST", "EE", "Estonia", "Estônia", "Europe", ()),
    CountryInfo("LVA", "LV", "Latvia", "Letônia", "Europe", ()),
    CountryInfo("LTU", "LT", "Lithuania", "Lituânia", "Europe", ()),
    CountryInfo("SVK", "SK", "Slovakia", "Eslováquia", "Europe", ()),
    CountryInfo("SVN", "SI", "Slovenia", "Eslovênia", "Europe", ()),
    CountryInfo("BGR", "BG", "Bulgaria", "Bulgária", "Europe", ()),
    CountryInfo("UKR", "UA", "Ukraine", "Ucrânia", "Europe", ()),
    CountryInfo("LUX", "LU", "Luxembourg", "Luxemburgo", "Europe", ()),
    CountryInfo("MLT", "MT", "Malta", "Malta", "Europe", ()),
    CountryInfo("CYP", "CY", "Cyprus", "Chipre", "Europe", ()),
    CountryInfo("PRI", "PR", "Puerto Rico", "Porto Rico", "Americas", ()),
)

_BY_ISO3: dict[str, CountryInfo] = {c.iso3: c for c in COUNTRIES}
_BY_ISO2: dict[str, CountryInfo] = {c.iso2: c for c in COUNTRIES}
_BY_NAME: dict[str, CountryInfo] = {}
for _c in COUNTRIES:
    _BY_NAME[_c.name_en.lower()] = _c
    _BY_NAME[_c.name_pt.lower()] = _c
    for _alias in _c.aliases:
        _BY_NAME[_alias.lower()] = _c


def resolve_country(value: str | None) -> CountryInfo | None:
    """Resolve an ISO3 code, ISO2 code, or country name/alias to canonical CountryInfo."""
    if not value:
        return None
    cleaned = re.sub(r"\s+", " ", value.strip())
    if not cleaned:
        return None
    upper = cleaned.upper()
    if len(upper) == 3 and upper in _BY_ISO3:
        return _BY_ISO3[upper]
    if len(upper) == 2 and upper in _BY_ISO2:
        return _BY_ISO2[upper]
    lower = cleaned.lower().strip(".,;:")
    if lower in _BY_NAME:
        return _BY_NAME[lower]
    # Try matching trailing country name inside a PubMed affiliation string
    parts = [p.strip(" .;:") for p in re.split(r"[,;]", cleaned) if p.strip()]
    for part in reversed(parts):
        part_low = re.sub(r"\b\d{4,6}\b", "", part.lower()).strip(" .;")
        if part_low in _BY_NAME:
            return _BY_NAME[part_low]
        for token in reversed(part_low.split()):
            if token in _BY_NAME:
                return _BY_NAME[token]
    return None


def map_who_region(raw_region: str | None) -> str:
    """Normalize WHO GHO parent region codes/names to display labels."""
    if not raw_region:
        return "Other"
    mapping = {
        "AMR": "Americas",
        "EUR": "Europe",
        "WPR": "Western Pacific",
        "SEAR": "South-East Asia",
        "EMR": "Eastern Mediterranean",
        "AFR": "Africa",
    }
    upper = raw_region.strip().upper()
    if upper in mapping:
        return mapping[upper]
    for label in mapping.values():
        if label.lower() in raw_region.lower():
            return label
    return raw_region.strip()
