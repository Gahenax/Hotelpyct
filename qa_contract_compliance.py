#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ANTIGRAVITY — CONTRACT COMPLIANCE CHECKLIST (Hotel Gahenax)
Objetivo: Auditar si el repo cumple la delimitación Core vs Suites vs Jules.
Salida: checklist ejecutable + reporte determinístico (PASS/FAIL) con evidencia.

ALCANCE:
- Frontend routes/namespaces
- Backend API namespaces
- Auth layering (HST vs RAG)
- Roles/2FA gating
- Logging/auditoría boundaries
- Storage boundaries (tablas/db)
- Manifest integration
- Redirecciones legacy settings.html

NO NEGOCIABLE:
- No cambios automáticos. Solo análisis y reporte con evidencia.
- Si hay ambigüedad, marcar "NEEDS_REVIEW" con hallazgos concretos.
"""

from __future__ import annotations

import json
import os
import re
import hashlib
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Optional, Dict, List, Tuple
from datetime import datetime

ROOT = Path(".")

# =========================
# CONFIGURACIÓN / PATRONES
# =========================

# Directorios típicos (ajusta si tu repo tiene otros)
SEARCH_DIRS = [
    ROOT,  # default: escanear todo (pero con exclusiones)
]

EXCLUDE_DIR_NAMES = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    "dist", "build", ".next", ".cache", ".pytest_cache",
    "release_final", "release_final_v2", # artefactos de build, no fuente
}

TEXT_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".md", ".json", ".yml", ".yaml"
}

# Rutas / namespaces requeridos
REQUIRED_UI_PREFIXES = [
    r"^/$",
    r"^/login$",
    r"^/keys$",
    r"^/rooms$",
    r"^/r/[^/]+/.*",   # suites
    r"^/sys/.*",       # jules
]

# API namespaces
REQUIRED_API_PREFIXES = [
    r"^/api/hotel/.*",
    r"^/api/suites/[^/]+/.*",
    r"^/api/sys/.*",
]

# Prohibiciones clave
FORBIDDEN_SUITE_PATHS = [
    r"/api/hotel/auth",  # suite no toca auth core
    r"/api/hotel/keys",
    r"/api/sys/",
    r"/sys/",
]

FORBIDDEN_CORE_BUSINESS_TERMS = [
    r"\bexpedient(e|es)\b",
    r"\bradicaci(o|ó)n\b",
    r"\bchechylegis\b",
    r"\bprecedent(e|es)\b",
    r"\banaliz(ar|is)\b",
]

# 2FA gating esperado (heurístico, se valida por presencia de checks)
TWO_FA_KEYWORDS = [
    "2fa", "two_factor", "otp", "totp", "six digit", "6 dígitos", "codigo de 6", "code_2fa"
]

ADMIN_ONLY_SYS_HINTS = [
    "ADMIN", "require_admin", "role_admin", "min_role", "2fa_required", "require_2fa"
]

# Archivos esperados (si existen, se verifican)
EXPECTED_FILES = [
    "CONTRACT.md",
    "hotel_manifest_pilot.json",
    "index.html",
    "index_hostinger_unified.html",
    "qa_final_certification.py",
]

# Manifest keys esperadas
MANIFEST_KEYS = ["slug", "floor", "min_plan", "required_role", "ui_entry", "api_base"]

# =========================
# MODELOS DE REPORTE
# =========================

@dataclass
class Evidence:
    path: str
    line: int
    excerpt: str

@dataclass
class CheckItem:
    id: str
    title: str
    status: str  # PASS / FAIL / NEEDS_REVIEW / NOT_FOUND
    rationale: str
    evidence: List[Evidence]

@dataclass
class Report:
    generated_at_utc: str
    summary: Dict[str, int]
    checks: List[CheckItem]
    repo_fingerprint: Dict[str, str]


# =========================
# UTILIDADES
# =========================

def iter_files() -> Iterable[Path]:
    for base in SEARCH_DIRS:
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if any(part in EXCLUDE_DIR_NAMES for part in p.parts):
                continue
            if p.suffix.lower() in TEXT_EXTS:
                yield p

def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""

def fingerprint_repo(sample_limit: int = 200) -> Dict[str, str]:
    """
    Hash ligero: concat de paths+sizes de una muestra determinística.
    """
    files = sorted([p for p in iter_files()], key=lambda x: x.as_posix())
    sample = files[:sample_limit]
    h = hashlib.sha256()
    total = 0
    for p in sample:
        try:
            st = p.stat()
            total += st.st_size
            h.update(p.as_posix().encode("utf-8"))
            h.update(str(st.st_size).encode("utf-8"))
        except Exception:
            continue
    return {"sha256_sample": h.hexdigest(), "sample_files": str(len(sample)), "sample_bytes": str(total)}

def find_regex(pattern: str, text: str, max_hits: int = 10) -> List[int]:
    hits = []
    for m in re.finditer(pattern, text, flags=re.IGNORECASE | re.MULTILINE):
        hits.append(m.start())
        if len(hits) >= max_hits:
            break
    return hits

def line_of_pos(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1

def excerpt_around(text: str, pos: int, width: int = 140) -> str:
    start = max(0, pos - width)
    end = min(len(text), pos + width)
    snippet = text[start:end].replace("\n", "\\n")
    return snippet[:400]

def evidence_from_hits(p: Path, text: str, positions: List[int]) -> List[Evidence]:
    out = []
    for pos in positions:
        out.append(Evidence(
            path=p.as_posix(),
            line=line_of_pos(text, pos),
            excerpt=excerpt_around(text, pos),
        ))
    return out

def add_check(checks: List[CheckItem], cid: str, title: str, status: str, rationale: str, evidence: List[Evidence]):
    checks.append(CheckItem(id=cid, title=title, status=status, rationale=rationale, evidence=evidence))

def file_exists(path: str) -> bool:
    return (ROOT / path).exists()

def scan_repo_for(patterns: List[str], scope_paths: Optional[List[str]] = None, max_hits_per_file: int = 5) -> List[Evidence]:
    ev: List[Evidence] = []
    scope_set = None
    if scope_paths:
        scope_set = { (ROOT / sp).resolve() for sp in scope_paths }

    for p in iter_files():
        if scope_set is not None:
            try:
                if p.resolve() not in scope_set:
                    continue
            except Exception:
                continue

        t = read_text(p)
        for pat in patterns:
            hits = find_regex(pat, t, max_hits=max_hits_per_file)
            if hits:
                ev.extend(evidence_from_hits(p, t, hits))
    return ev[:30]

def detect_suites_and_sys_paths() -> Dict[str, List[Path]]:
    suites: List[Path] = []
    sys_: List[Path] = []
    core: List[Path] = []
    for p in iter_files():
        lp = p.as_posix().lower()
        if "/sys/" in lp or "settings" in lp and "sys" in lp:
            sys_.append(p)
        elif "/suites/" in lp or "chechylegis" in lp and ("suite" in lp or "/r/" in lp or "/api/suites" in read_text(p).lower()):
            suites.append(p)
        else:
            core.append(p)
    return {"suites": suites[:200], "sys": sys_[:200], "core": core[:200]}


# =========================
# CHECKLIST EXEC
# =========================

def run_checks() -> Report:
    checks: List[CheckItem] = []

    # C0: Archivos esperados
    missing = [f for f in EXPECTED_FILES if not file_exists(f)]
    if missing:
        add_check(
            checks, "C0", "Archivos base esperados (contract/manifest/indices/qa)",
            "NEEDS_REVIEW",
            "No se encontraron uno o más archivos esperados. Puede ser normal si la estructura del repo es distinta, pero debe revisarse.",
            [Evidence(path=f, line=0, excerpt="NOT_FOUND") for f in missing]
        )
    else:
        add_check(checks, "C0", "Archivos base esperados (contract/manifest/indices/qa)", "PASS",
                  "Todos los archivos esperados están presentes.", [])

    # C1: Manifest mínimo
    manifest_path = ROOT / "hotel_manifest_pilot.json"
    if manifest_path.exists():
        try:
            data = json.loads(read_text(manifest_path))
            text = json.dumps(data, ensure_ascii=False)
            missing_keys = [k for k in MANIFEST_KEYS if k not in text]
            if missing_keys:
                add_check(checks, "C1", "Manifiesto: claves mínimas por suite", "FAIL",
                          "Faltan claves mínimas en el manifiesto (heurístico por búsqueda en JSON).",
                          [Evidence(path=manifest_path.as_posix(), line=1, excerpt=f"Missing keys: {missing_keys}")])
            else:
                add_check(checks, "C1", "Manifiesto: claves mínimas por suite", "PASS",
                          "El manifiesto contiene las claves mínimas (slug/floor/min_plan/required_role/ui_entry/api_base).", [])
        except Exception as e:
            add_check(checks, "C1", "Manifiesto: parse JSON", "FAIL",
                      f"No se pudo parsear hotel_manifest_pilot.json: {e}", [])
    else:
        add_check(checks, "C1", "Manifiesto: existencia", "NOT_FOUND",
                  "No existe hotel_manifest_pilot.json en la raíz. Ajusta la ruta o agrega manifiesto.", [])

    # C2: UI namespaces (/r/{slug}, /sys/*) presentes
    ui_ev = scan_repo_for([r"['\"]\/r\/", r"['\"]\/sys\/"], max_hits_per_file=3)
    if ui_ev:
        add_check(checks, "C2", "UI: namespaces /r/{slug} y /sys/* referenciados", "PASS",
                  "Se encontraron referencias a rutas de suites (/r/) y sistema (/sys/).", ui_ev[:8])
    else:
        add_check(checks, "C2", "UI: namespaces /r/{slug} y /sys/* referenciados", "NEEDS_REVIEW",
                  "No se detectaron referencias claras a /r/ o /sys/. Puede ser router dinámico o diferente convención.", [])

    # C3: API namespaces /api/hotel, /api/suites, /api/sys presentes
    api_ev = scan_repo_for([r"\/api\/hotel\/", r"\/api\/suites\/", r"\/api\/sys\/"], max_hits_per_file=3)
    if api_ev:
        add_check(checks, "C3", "Backend: namespaces API por dominio", "PASS",
                  "Se encontraron referencias a /api/hotel, /api/suites y/o /api/sys.", api_ev[:10])
    else:
        add_check(checks, "C3", "Backend: namespaces API por dominio", "FAIL",
                  "No se encontraron namespaces /api/hotel, /api/suites, /api/sys. Si existen, están con otras rutas y hay que ajustar contratos.", [])

    # C4: Suites no deben tocar auth/keys/sys
    suites_sys_map = detect_suites_and_sys_paths()
    suite_files = suites_sys_map["suites"]
    suite_violations: List[Evidence] = []
    for p in suite_files:
        t = read_text(p).lower()
        for fpat in FORBIDDEN_SUITE_PATHS:
            hits = find_regex(fpat.lower(), t, max_hits=3)
            if hits:
                suite_violations.extend(evidence_from_hits(p, t, hits))
    if suite_files and not suite_violations:
        add_check(checks, "C4", "Boundaries: Suites NO consumen auth/keys/sys", "PASS",
                  "No se detectó uso directo de rutas core (/api/hotel/auth|keys) ni sys (/api/sys|/sys) desde suite (heurístico).", [])
    elif suite_violations:
        add_check(checks, "C4", "Boundaries: Suites NO consumen auth/keys/sys", "FAIL",
                  "Se detectaron referencias prohibidas desde suite hacia core-auth/keys o sys. Esto rompe el aislamiento.", suite_violations[:12])
    else:
        add_check(checks, "C4", "Boundaries: Suites NO consumen auth/keys/sys", "NEEDS_REVIEW",
                  "No se detectaron archivos claramente identificados como suite para validar. Ajustar heurística (nombres/rutas).", [])

    # C5: Core no debe contener lógica de negocio legal (expedientes/análisis)
    core_business_ev = scan_repo_for(FORBIDDEN_CORE_BUSINESS_TERMS, max_hits_per_file=2)
    # Nota: esto puede dar falsos positivos si el contrato/documentación vive en core. Se etiqueta NEEDS_REVIEW.
    if core_business_ev:
        add_check(checks, "C5", "Boundaries: Core NO implementa negocio legal", "NEEDS_REVIEW",
                  "Se hallaron términos de negocio legal en archivos generales. Confirmar que estén solo en docs/manifiesto o dentro de suite, no en handlers core.", core_business_ev[:10])
    else:
        add_check(checks, "C5", "Boundaries: Core NO implementa negocio legal", "PASS",
                  "No se detectaron términos fuertes de negocio legal en el core (heurístico).", [])

    # C6: Jules (/sys y /api/sys) debe estar ADMIN + 2FA (heurístico)
    sys_ev = scan_repo_for([r"\/api\/sys\/", r"\/sys\/"], max_hits_per_file=2)
    twofa_ev = scan_repo_for([rf"\b{re.escape(k)}\b" for k in TWO_FA_KEYWORDS], max_hits_per_file=2)
    admin_ev = scan_repo_for([rf"\b{re.escape(k)}\b" for k in ADMIN_ONLY_SYS_HINTS], max_hits_per_file=2)
    if sys_ev and (twofa_ev or admin_ev):
        add_check(checks, "C6", "Jules: gating ADMIN + 2FA para /sys y /api/sys", "PASS",
                  "Se detectaron referencias a sys y señales de gating (ADMIN/2FA). Confirmar enforcement en middleware/decorators.", (sys_ev + twofa_ev + admin_ev)[:12])
    elif sys_ev and not (twofa_ev or admin_ev):
        add_check(checks, "C6", "Jules: gating ADMIN + 2FA para /sys y /api/sys", "FAIL",
                  "Existe superficie /sys o /api/sys sin señales claras de gating ADMIN/2FA. Riesgo crítico.", sys_ev[:10])
    else:
        add_check(checks, "C6", "Jules: gating ADMIN + 2FA para /sys y /api/sys", "NEEDS_REVIEW",
                  "No se detectó superficie sys. Puede estar en otro path o no implementado aún.", [])

    # C7: Token layering HST vs RAG (heurístico por keywords)
    token_ev = scan_repo_for([r"\bgrant\b", r"\broom\b.*\btoken\b", r"\bhst\b", r"\brag\b", r"enter_room", r"reception\/enter"], max_hits_per_file=3)
    if token_ev:
        add_check(checks, "C7", "Auth: separación sesión hotel vs grant por habitación (HST/RAG)", "PASS",
                  "Se detectaron señales de grants/enter_room/reception. Validar que la suite solo consuma grants y no autentique.", token_ev[:10])
    else:
        add_check(checks, "C7", "Auth: separación sesión hotel vs grant por habitación (HST/RAG)", "NEEDS_REVIEW",
                  "No se detectó evidencia textual de token layering. Puede estar implementado con otros nombres.", [])

    # C8: Auditoría global vs forense suite (señales)
    audit_ev = scan_repo_for([r"\baudit\b", r"log.*entry", r"irrevocable", r"append[-_ ]only"], max_hits_per_file=2)
    if audit_ev:
        add_check(checks, "C8", "Logging: auditoría global (Hotel) y forense (Suite) separadas", "NEEDS_REVIEW",
                  "Se detectan menciones a auditoría/logs. Confirmar separación: core escribe log global; suite escribe forense y/o emite eventos.", audit_ev[:10])
    else:
        add_check(checks, "C8", "Logging: auditoría global (Hotel) y forense (Suite) separadas", "NEEDS_REVIEW",
                  "No se detectó auditoría por keywords. Verificar manualmente en DB/models.", [])

    # C9: Redirección legacy settings.html a /sys/settings (heurístico)
    redirect_ev = scan_repo_for([r"settings\.html", r"\/sys\/settings", r"redirect"], max_hits_per_file=3)
    if redirect_ev:
        add_check(checks, "C9", "Legacy: settings.html redirige a /sys/settings desde CORE", "PASS",
                  "Se detectaron referencias a settings.html y /sys/settings. Confirmar que la redirección ocurre en core router.", redirect_ev[:10])
    else:
        add_check(checks, "C9", "Legacy: settings.html redirige a /sys/settings desde CORE", "NEEDS_REVIEW",
                  "No se encontró evidencia de redirección legacy. Si existe legacy settings.html, se debe redirigir desde core.", [])

    # C10: QA contract enforcer (si existe)
    qa_ev = scan_repo_for([r"qa_.*contract", r"contract_enforcer", r"boundary", r"namespace"], max_hits_per_file=2)
    if qa_ev:
        add_check(checks, "C10", "QA: existe verificador de boundaries/contratos", "PASS",
                  "Se detectaron señales de un verificador de contratos/boundaries.", qa_ev[:8])
    else:
        add_check(checks, "C10", "QA: existe verificador de boundaries/contratos", "NEEDS_REVIEW",
                  "No se detectó un enforcer explícito. Recomendado: qa_contract_enforcer.py para bloquear violaciones.", [])

    # Summary
    summary = {"PASS": 0, "FAIL": 0, "NEEDS_REVIEW": 0, "NOT_FOUND": 0}
    for c in checks:
        summary[c.status] = summary.get(c.status, 0) + 1

    return Report(
        generated_at_utc=datetime.utcnow().isoformat() + "Z",
        summary=summary,
        checks=checks,
        repo_fingerprint=fingerprint_repo(),
    )


def main() -> int:
    report = run_checks()

    out_dir = ROOT / "antigravity_reports" / "qa"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "QA_CONTRACT_COMPLIANCE_HOTEL_GAHENAX.json"

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(asdict(report), f, ensure_ascii=False, indent=2)

    print("\n=== CONTRACT COMPLIANCE REPORT ===")
    print(f"Output: {out_path.as_posix()}")
    print("Summary:", report.summary)
    print("Repo fingerprint:", report.repo_fingerprint)

    # Exit code policy:
    # - FAIL => 2
    # - NEEDS_REVIEW sin FAIL => 1
    # - PASS-only => 0
    if report.summary.get("FAIL", 0) > 0:
        print("\nRESULT: FAIL (violaciones detectadas).")
        return 2
    if report.summary.get("NEEDS_REVIEW", 0) > 0 or report.summary.get("NOT_FOUND", 0) > 0:
        print("\nRESULT: NEEDS_REVIEW (sin violaciones concluyentes, requiere validación manual/ajustes de heurística).")
        return 1
    print("\nRESULT: PASS (sin hallazgos).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
