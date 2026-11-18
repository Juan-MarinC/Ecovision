"""Control de licencias de las dependencias instaladas (ADR-0007 §6, ADR-0012).

El proyecto es Apache-2.0: falla si entra una dependencia con copyleft fuerte (GPL/AGPL), con
licencia no libre (SSPL, BUSL, Commons Clause) o sin licencia identificable. LGPL se admite
porque se usa como biblioteca sin modificarla (p. ej., psycopg).
"""

import re
from importlib.metadata import Distribution, distributions

FORBIDDEN = re.compile(
    r"\bAGPL|(?<![L\w])GPL|GNU (AFFERO )?GENERAL PUBLIC|\bSSPL\b|\bBUSL\b|COMMONS CLAUSE"
)
# Excepciones revisadas a mano: nombre -> motivo.
REVIEWED: dict[str, str] = {}


def license_text(dist: Distribution) -> str:
    meta = dist.metadata
    classifiers = [c for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    first_line = (meta.get("License") or "").strip().splitlines()[:1]
    return " ".join([meta.get("License-Expression") or "", *classifiers, *first_line]).upper()


def test_forbidden_pattern_distinguishes_gpl_from_lgpl() -> None:
    assert FORBIDDEN.search("GPL-3.0-ONLY") and FORBIDDEN.search("AGPL-3.0")
    assert FORBIDDEN.search("LICENSE :: OSI APPROVED :: GNU GENERAL PUBLIC LICENSE V3 (GPLV3)")
    assert not FORBIDDEN.search("LGPL-3.0-ONLY")
    assert not FORBIDDEN.search("GNU LESSER GENERAL PUBLIC LICENSE V3 (LGPLV3)")
    assert not FORBIDDEN.search("APACHE-2.0 MIT BSD-3-CLAUSE")


def test_installed_dependencies_have_compatible_licenses() -> None:
    problems = []
    for dist in distributions():
        name = dist.metadata["Name"]
        if name in REVIEWED or name == "ecovision":
            continue
        text = license_text(dist)
        if not text.strip():
            problems.append(f"{name}: sin licencia identificable")
        elif FORBIDDEN.search(text):
            problems.append(f"{name}: {text}")
    assert not problems, "Licencias a revisar:\n" + "\n".join(problems)
