#!/usr/bin/env python3
"""
Adapte le CV HTML à partir du texte d'une offre, exporte en PDF.
— Ne se connecte pas à HelloWork (à faire manuellement avec le PDF).
Dépendances : pip install -r requirements.txt
Sur macOS, WeasyPrint peut nécessiter : brew install pango gdk-pixbuf libffi
"""

from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path

import shutil
import subprocess

from bs4 import BeautifulSoup, NavigableString

try:
    from weasyprint import HTML as WeasyHTML
except ImportError:
    WeasyHTML = None  # type: ignore[misc, assignment]

# Mots-clés dérivés de ton CV (pour scoring + surlignage)
CV_TER_MS: list[tuple[str, str]] = [
    # (mot normalisé comme dans le texte, libellé affiché sur le CV à matcher)
    ("python", "Python"),
    ("java", "Java"),
    ("javascript", "JavaScript"),
    ("sql", "SQL"),
    ("bash", "Bash"),
    ("linux", "Linux"),
    ("docker", "Docker"),
    ("git", "Git"),
    ("flask", "Flask"),
    ("php", "PHP"),
    ("reseau", "Routage"),
    ("réseau", "Routage"),
    ("tcp", "TCP/IP"),
    ("cisco", "Cisco IOS"),
    ("admin", "Admin sys."),
    ("systeme", "Admin sys."),
    ("système", "Admin sys."),
    ("agile", "Agile"),
    ("oracle", "Oracle"),
    ("mariadb", "MariaDB"),
    ("sqlite", "SQLite"),
    ("vmware", "VMware"),
    ("kubernetes", "Docker"),
    ("devops", "Docker"),
    ("posix", "POSIX"),
    ("api", "REST"),
    ("rest", "REST"),
    ("web", "JavaScript"),
]

# Libellés exacts des .tag dans le HTML (pour ajouter la classe .hi)
TAG_LABELS = {
    "Python", "C (C89)", "Bash", "Java", "SQL", "JavaScript", "PHP",
    "Linux", "Ubuntu", "Arch", "Admin sys.", "VMware", "VirtualBox", "Docker",
    "TCP/IP", "DNS", "DHCP", "Routage", "Cisco IOS", "Packet Tracer",
    "Git", "GitHub", "GitLab", "Makefile", "Agile", "UML", "Tests unitaires",
    "MariaDB", "Oracle", "SQLite", "Modélisation",
}


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9+\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def offer_terms(text: str) -> set[str]:
    """Tokens + ngrams courts pour matcher 'réseau', 'java', etc."""
    n = normalize(text)
    words = set(n.split())
    parts = n.split()
    for i in range(len(parts) - 1):
        words.add(f"{parts[i]} {parts[i+1]}")
    return words


def matched_cv_labels(offer_text: str) -> list[str]:
    ot = offer_terms(offer_text)
    labels: set[str] = set()
    for needle, label in CV_TER_MS:
        if needle in ot or needle in normalize(offer_text):
            if label in TAG_LABELS:
                labels.add(label)
    # tokens simples : libellé présent tel quel
    n = normalize(offer_text)
    for label in TAG_LABELS:
        if normalize(label) in n or label.lower() in offer_text.lower():
            labels.add(label)
    return sorted(labels)


def score_offer(offer_text: str) -> tuple[float, list[str]]:
    labels = matched_cv_labels(offer_text)
    if not labels:
        return 0.0, []
    # score : nombre de compétences CV retrouvées, plafonné
    return min(100.0, 15.0 + len(labels) * 8.5), labels


def tailor_html(template: Path, offer_text: str) -> str:
    soup = BeautifulSoup(template.read_text(encoding="utf-8"), "lxml")
    _, labels = score_offer(offer_text)
    label_set = set(labels)

    for span in soup.select("span.tag"):
        txt = span.get_text(strip=True)
        if txt in label_set:
            classes = span.get("class") or []
            if "hi" not in classes:
                span["class"] = classes + ["hi"]

    intro = soup.select_one("p.intro-text")
    if intro and label_set:
        top = ", ".join(sorted(label_set)[:6])
        prefix = f"Profil en phase avec cette offre : {top}. "
        intro.insert(0, NavigableString(prefix))

    return str(soup)


def _chrome_executable() -> str | None:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome-stable"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def html_to_pdf(html_str: str, base_url: Path, pdf_path: Path) -> None:
    """PDF via Chrome headless si dispo ; sinon WeasyPrint."""
    tmp = pdf_path.with_suffix(".print.html")
    tmp.write_text(html_str, encoding="utf-8")
    tmp_url = tmp.resolve().as_uri()
    chrome = _chrome_executable()
    try:
        if chrome:
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    "--force-device-scale-factor=1",
                    # Fenêtre large : sinon le layout mm/flex du CV se décale en PDF
                    "--window-size=1400,2000",
                    "--run-all-compositor-stages-before-draw",
                    f"--print-to-pdf={pdf_path.resolve()}",
                    tmp_url,
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            return
        if WeasyHTML is None:
            raise RuntimeError(
                "Chrome/Chromium introuvable et WeasyPrint non installé. "
                "Installe Chrome ou : pip install weasyprint"
            )
        WeasyHTML(string=html_str, base_url=str(base_url)).write_pdf(pdf_path)
    finally:
        tmp.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Adapter le CV à une offre (HTML + PDF). HelloWork : postuler manuellement avec le PDF."
    )
    ap.add_argument(
        "-i", "--offer",
        type=Path,
        help="Fichier texte : copier-coller le titre + corps de l'offre HelloWork",
    )
    ap.add_argument(
        "--cv",
        type=Path,
        default=Path(__file__).resolve().parent / "CV-Yanis-Hamoudi.html",
        help="Chemin du modèle HTML",
    )
    ap.add_argument(
        "-o", "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "out",
        help="Dossier de sortie",
    )
    args = ap.parse_args()

    if not args.offer or not args.offer.is_file():
        ap.error("Indique un fichier --offer (texte de l'annonce).")

    offer_text = args.offer.read_text(encoding="utf-8")
    score, labels = score_offer(offer_text)
    print(f"Pertinence estimée (heuristique mots-clés) : {score:.0f}/100")
    if labels:
        print(f"Compétences détectées dans l'offre (alignées CV) : {', '.join(labels)}")
    else:
        print("Peu de recoupement mots-clés : relis l'offre ou enrichis CV_TER_MS dans tailor_cv.py")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^\w\-]+", "-", normalize(offer_text)[:50]).strip("-") or "offre"
    out_html = args.out_dir / f"CV-Yanis-Hamoudi_{slug}.html"
    out_pdf = args.out_dir / f"CV-Yanis-Hamoudi_{slug}.pdf"

    tailored = tailor_html(args.cv, offer_text)
    out_html.write_text(tailored, encoding="utf-8")
    html_to_pdf(tailored, args.cv.parent, out_pdf)
    print(f"Écrit : {out_html}")
    print(f"Écrit : {out_pdf}")


if __name__ == "__main__":
    main()
