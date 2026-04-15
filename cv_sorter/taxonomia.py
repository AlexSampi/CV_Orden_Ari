from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple
import re

from cv_sorter.utils import normalizar_texto



# Palabras demasiado genéricas que no quiero usar como keyword.
# Si las dejo, se me cuelan falsos positivos a lo loco.
PALABRAS_VACIAS = {
    "y", "e", "o", "u", "de", "del", "la", "el", "los", "las",
    "en", "para", "por", "con", "sin", "a", "al", "un", "una",
    "nivel", "general", "otros", "otras",
}

# Carpetas "comodín" que no quiero que generen keywords propias.
NOMBRES_GENERAL = {"_general", "general"}


@dataclass(frozen=True)
class Categoria:
    ruta_relativa: str
    keywords: Tuple[str, ...]


def construir_taxonomia(raiz: Path, carpetas_superiores: List[str]) -> List[Categoria]:
    categorias: List[Categoria] = []

    for carpeta_top in carpetas_superiores:
        base = raiz / carpeta_top
        if not base.exists():
            continue

        for carpeta in _todas_las_carpetas(base):
            rel = Path(carpeta.relative_to(raiz))
            ruta_relativa = str(rel)

            subcarpetas = [x for x in carpeta.iterdir() if x.is_dir()]
            tiene_subcarpetas = len(subcarpetas) > 0
            tiene_general_hijo = any(sc.name.casefold() in NOMBRES_GENERAL for sc in subcarpetas)
            es_hoja = not tiene_subcarpetas

            # Decisión:
            # - si es hoja -> la incluyo siempre
            # - si no es hoja -> la incluyo solo si no tiene un "_General"
            incluir_categoria = False
            if es_hoja:
                incluir_categoria = True
            else:
                if not tiene_general_hijo:
                    incluir_categoria = True

            if not incluir_categoria:
                continue

            # Keywords desde ancestros + propio, sin incluir el topdir (01_Universidad / 02_FP / 03_Otras...)
            nombres_camino = list(rel.parts[1:])

            keywords_crudas: List[str] = []
            for nombre in nombres_camino:
                keywords_crudas.extend(_keywords_de_nombre_carpeta(nombre))

            keywords_normalizadas: List[str] = []
            for k in keywords_crudas:
                kn = normalizar_texto(k)
                if kn.strip():
                    keywords_normalizadas.append(kn)

            # Quito duplicadas manteniendo el orden
            vistas = set()
            keywords_finales = []
            for k in keywords_normalizadas:
                if k not in vistas:
                    vistas.add(k)
                    keywords_finales.append(k)

            categorias.append(Categoria(ruta_relativa=ruta_relativa, keywords=tuple(keywords_finales)))

    return categorias


def _todas_las_carpetas(base: Path) -> List[Path]:
    salida = []
    if base.is_dir():
        salida.append(base)
    for p in base.rglob("*"):
        if p.is_dir():
            salida.append(p)
    return salida


def _keywords_de_nombre_carpeta(nombre: str) -> List[str]:
    # Limpio lo típico: paréntesis, guiones, espacios raros...
    n = nombre.lower()
    n = re.sub(r"\(.*?\)", "", n)
    n = re.sub(r"[-_]", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    if not n:
        return []

    tokens = [t for t in re.split(r"[ /]+", n) if t]
    tokens = [t for t in tokens if len(t) >= 3 and t not in PALABRAS_VACIAS]

    keywords = set(tokens)

    # Frases de 2 a 4 tokens (esto ayuda mucho con cosas tipo "ingenieria industrial")
    for tam in (2, 3, 4):
        for i in range(0, len(tokens) - tam + 1):
            frase = " ".join(tokens[i:i + tam]).strip()
            if frase:
                keywords.add(frase)

    return sorted(keywords)
