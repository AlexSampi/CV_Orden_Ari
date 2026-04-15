from __future__ import annotations

import re
from typing import Dict, List

from cv_sorter.utils import normalizar_texto


# Este valor tiene que ir alineado con el min_confidence_to_accept del config (normalmente 0.55).
# Lo uso solo para decidir si quito carpetas padre cuando ya hay una subcarpeta aceptada.
UMBRAL_ACEPTACION_PARA_QUITAR_PADRES = 0.55


def compilar_sinonimos(config: dict) -> Dict[str, List[str]]:
    # Normalizo todo lo que venga del config para que compare bien luego
    return {k: [normalizar_texto(x) for x in v] for k, v in (config.get("synonyms", {}) or {}).items()}


def puntuar_categorias(texto: str, categorias, sinonimos: Dict[str, List[str]]) -> List[dict]:
    texto_total = normalizar_texto(texto)
    texto_total = _anadir_variantes_tipicas(texto_total)

    # Lo más importante es la formación. Esto reduce falsos positivos de experiencia.
    texto_formacion = _extraer_seccion(
        texto_total,
        cabeceras=[
            " educacion ", " educación ",
            " estudios ", " estudios academicos ", " estudios académicos ",
            " formacion ", " formación ", " formacion academica ", " formación académica ",
            " formacion reglada ", " formación reglada ",
            " titulacion ", " titulación ", " titulaciones ", " titulación académica ",
            " education ", " academic background ", " academic education ",
        ],
    )
    texto_experiencia = _extraer_seccion(
        texto_total,
        cabeceras=[
            " experiencia ", " experiencia profesional ", " trayectoria ",
            " professional experience ", " work experience ", " experience ",
        ],
    )

    contexto_fp = _parece_fp(texto_total)

    impactos: List[dict] = []

    # Reglas fuertes: si en formación pone claramente "ingeniería informática", no me complico.
    impactos.extend(_reglas_fuertes(texto_total=texto_total, texto_formacion=texto_formacion, sinonimos=sinonimos))

    # Matching por keywords de la taxonomía, con peso extra si aparece dentro de formación
    for categoria in categorias:
        coincidencias_total = []
        coincidencias_formacion = []
        coincidencias_experiencia = []

        for keyword in categoria.keywords:
            if not keyword:
                continue

            if keyword in texto_total:
                coincidencias_total.append(keyword.strip())
            if texto_formacion and keyword in texto_formacion:
                coincidencias_formacion.append(keyword.strip())
            if texto_experiencia and keyword in texto_experiencia:
                coincidencias_experiencia.append(keyword.strip())

        if not coincidencias_total:
            continue

        coincidencias_total = sorted(set(coincidencias_total))
        coincidencias_formacion = sorted(set(coincidencias_formacion))
        coincidencias_experiencia = sorted(set(coincidencias_experiencia))

        num_total = len(coincidencias_total)
        num_formacion = len(coincidencias_formacion)
        num_experiencia = len(coincidencias_experiencia)

        puntuacion = _puntuacion_por_hits(num_total)

        # Si aparece en formación, me lo creo más
        if num_formacion >= 1:
            puntuacion += 0.25
        if num_formacion >= 2:
            puntuacion += 0.15

        # Si solo aparece en experiencia, y encima aparece bastante, bajo un poco
        if num_formacion == 0 and num_experiencia >= 2:
            puntuacion -= 0.10

        puntuacion = max(0.0, min(1.0, puntuacion))

        # Si el CV es claramente FP, castigo lo de universidad
        if contexto_fp and categoria.ruta_relativa.lower().startswith("01_universidad"):
            puntuacion *= 0.15

        impactos.append(
            {
                "ruta_relativa": categoria.ruta_relativa,
                "score": puntuacion,
                # Marco lo que ha salido en formación para poder afinar luego
                "matched": sorted(set(coincidencias_total + [f"EDU:{m}" for m in coincidencias_formacion])),
            }
        )

    # Fusiono rutas repetidas: me quedo con el score mayor y uno los matched
    fusionado: Dict[str, dict] = {}
    for i in impactos:
        ruta = i["ruta_relativa"]
        if ruta not in fusionado:
            fusionado[ruta] = i
        else:
            fusionado[ruta]["score"] = max(fusionado[ruta]["score"], i["score"])
            fusionado[ruta]["matched"] = sorted(set(fusionado[ruta]["matched"] + i["matched"]))

    ordenado = sorted(fusionado.values(), key=lambda x: x["score"], reverse=True)

    # Si ya hay subcarpetas aceptadas, no quiero duplicar dejando también el padre
    ordenado = _quitar_padres_si_hay_hijos_aceptados(
        ordenado,
        umbral_aceptacion=UMBRAL_ACEPTACION_PARA_QUITAR_PADRES
    )

    return ordenado


# helpers "tontos" pero importantes
def _puntuacion_por_hits(n: int) -> float:
    if n <= 0:
        return 0.0
    if n == 1:
        return 0.30
    if n == 2:
        return 0.55
    if n == 3:
        return 0.70
    return min(1.0, 0.80 + 0.05 * min(4, n - 3))


def _anadir_variantes_tipicas(texto: str) -> str:
    # Esto me salva muchísimos CVs: "Ingeniero Químico" -> "ingenieria quimica"
    texto2 = texto
    reemplazos = [
        (" ingeniero ", " ingenieria "),
        (" ingeniera ", " ingenieria "),
        (" informatico ", " informatica "),
        (" electronico ", " electronica "),
        (" electrico ", " electrica "),
        (" mecanico ", " mecanica "),
        (" quimico ", " quimica "),
        (" fisico ", " fisica "),
        (" matematico ", " matematicas "),
    ]
    for a, b in reemplazos:
        if a in texto2:
            texto2 = texto2.replace(a, b)

    texto2 = re.sub(r" ingenier[oa] ", " ingenieria ", texto2)
    return texto + " " + texto2


def _parece_fp(texto: str) -> bool:
    marcadores_fp = [
        " ciclo superior ", " ciclo medio ", " ciclo formativo ",
        " grado superior ", " grado medio ", " formacion profesional ",
        " formación profesional ", " fp ", " tecnico ", " técnico ",
        " tecnico superior ", " técnico superior ", " ies ", " cifp ",
    ]
    return any(m in texto for m in marcadores_fp)


def _extraer_seccion(texto: str, cabeceras: List[str]) -> str:
    # Esto es aproximado, pero suficiente para priorizar formación sobre experiencia
    if not texto:
        return ""

    inicio = None
    for h in cabeceras:
        pos = texto.find(h)
        if pos != -1:
            inicio = pos
            break
    if inicio is None:
        return ""

    cabeceras_fin = [
        " experiencia ", " experiencia profesional ", " trayectoria ",
        " habilidades ", " competencias ", " skills ",
        " certificaciones ", " idiomas ", " projects ", " proyectos ",
        " publicaciones ", " cursos ", " resumen ", " perfil ", " contacto ",
        " intereses ", " voluntariado ", " logros ", " premios ",
    ]
    fin = len(texto)
    for hf in cabeceras_fin:
        pos = texto.find(hf, inicio + 10)
        if pos != -1:
            fin = min(fin, pos)

    return texto[inicio:fin]


def _normalizar_ruta(ruta: str) -> str:
    return ruta.replace("/", "\\").strip().lower()


def _quitar_padres_si_hay_hijos_aceptados(resultados: List[dict], umbral_aceptacion: float) -> List[dict]:
    # Regla: si hay una subcarpeta aceptada, el padre sobra (evito duplicados en "Ingeniería", etc.)
    if not resultados:
        return resultados

    rutas_aceptadas = [
        _normalizar_ruta(r["ruta_relativa"])
        for r in resultados
        if float(r.get("score", 0.0)) >= umbral_aceptacion
    ]

    # Si no hay ninguna aceptada, no toco nada (luego main decidirá si va a No clasificable)
    if not rutas_aceptadas:
        return resultados

    salida: List[dict] = []
    for r in resultados:
        ruta = _normalizar_ruta(r["ruta_relativa"])
        ruta_prefijo = ruta + "\\"

        es_padre_de_aceptada = False
        for ra in rutas_aceptadas:
            ra_prefijo = ra + "\\"
            if ra != ruta and ra_prefijo.startswith(ruta_prefijo):
                es_padre_de_aceptada = True
                break

        if es_padre_de_aceptada:
            continue

        salida.append(r)

    return salida


# reglas fuertes (adaptables)
def _reglas_fuertes(texto_total: str, texto_formacion: str, sinonimos: Dict[str, List[str]]) -> List[dict]:
    salida: List[dict] = []
    fuente = texto_formacion or texto_total

    # Si en formación pone química, lo mando a química aunque en experiencia salga "física" 200 veces
    if _formacion_menciona_quimica(fuente):
        salida.append({"ruta_relativa": r"01_Universidad\Ciencias\Química", "score": 0.97, "matched": ["EDU:quimica"]})

    if _formacion_menciona_informatica(fuente):
        salida.append({"ruta_relativa": r"01_Universidad\Ciencias\Ingeniería\Informática", "score": 0.96, "matched": ["EDU:informatica"]})

    if _formacion_menciona_industrial(fuente):
        # Aquí prefiero apuntar a la carpeta concreta de industrial si existe
        salida.append({"ruta_relativa": r"01_Universidad\Ciencias\Ingeniería\Industrial\Ingeniería Industrial", "score": 0.92, "matched": ["EDU:industrial"]})

    # Sinónimos fuertes (FP)
    def tiene(clave: str) -> bool:
        return any(s in texto_total for s in (sinonimos.get(clave, []) or []))

    if tiene("dam"):
        salida.append({"ruta_relativa": r"02_FP\Informática y Comunicaciones\DAM - Desarrollo de Aplicaciones Multiplataforma",
                       "score": 0.95, "matched": ["rule:dam"]})
    if tiene("daw"):
        salida.append({"ruta_relativa": r"02_FP\Informática y Comunicaciones\DAW - Desarrollo de Aplicaciones Web",
                       "score": 0.95, "matched": ["rule:daw"]})
    if tiene("asir"):
        salida.append({"ruta_relativa": r"02_FP\Informática y Comunicaciones\ASIR - Administración de Sistemas",
                       "score": 0.95, "matched": ["rule:asir"]})

    # Idiomas (si los tengo en config)
    if tiene("ingles_c2"):
        salida.append({"ruta_relativa": r"03_Otras certificaciones\Idiomas\Inglés C2", "score": 0.92, "matched": ["rule:ingles_c2"]})
    if tiene("ingles_c1"):
        salida.append({"ruta_relativa": r"03_Otras certificaciones\Idiomas\Inglés C1", "score": 0.90, "matched": ["rule:ingles_c1"]})
    if tiene("ingles_b2"):
        salida.append({"ruta_relativa": r"03_Otras certificaciones\Idiomas\Inglés B2", "score": 0.85, "matched": ["rule:ingles_b2"]})

    # Tecnologías (si hay sinónimos definidos)
    mapa_tecnologias = {
        "python": r"03_Otras certificaciones\Tecnologías\Python",
        "react": r"03_Otras certificaciones\Tecnologías\React",
        "aws": r"03_Otras certificaciones\Tecnologías\AWS",
        "azure": r"03_Otras certificaciones\Tecnologías\Azure",
        "gcp": r"03_Otras certificaciones\Tecnologías\GCP",
        "docker": r"03_Otras certificaciones\Tecnologías\Docker",
        "kubernetes": r"03_Otras certificaciones\Tecnologías\Kubernetes",
        "csharp": r"03_Otras certificaciones\Tecnologías\CSharp",
        "js": r"03_Otras certificaciones\Tecnologías\JavaScript",
        "java": r"03_Otras certificaciones\Tecnologías\Java",
        "sap": r"03_Otras certificaciones\Tecnologías\SAP",
        "solidworks": r"03_Otras certificaciones\Tecnologías\SolidWorks",
        "tia": r"03_Otras certificaciones\Tecnologías\TIA Portal",
    }
    for clave, ruta in mapa_tecnologias.items():
        if tiene(clave):
            salida.append({"ruta_relativa": ruta, "score": 0.85, "matched": [f"rule:{clave}"]})

    return salida


def _formacion_menciona_quimica(texto: str) -> bool:
    patrones = [
        r"\bgrado\b.{0,60}\bquimic",
        r"\bbachiller\b.{0,60}\bquimic",
        r"\blicenciatur\b.{0,60}\bquimic",
        r"\btitulaci[oó]n\b.{0,60}\bquimic",
        r"\bingenieria\b.{0,60}\bquimic",
        r"\bquimic[a|o]\b.{0,20}\bengineering\b",
    ]
    return any(re.search(p, texto) for p in patrones)


def _formacion_menciona_informatica(texto: str) -> bool:
    patrones = [
        r"\bgrado\b.{0,60}\binformatic",
        r"\blicenciatur\b.{0,60}\binformatic",
        r"\bingenieria\b.{0,60}\binformatic",
        r"\bcomputer\s+science\b",
        r"\bsoftware\b.{0,60}\bengineering\b",
    ]
    return any(re.search(p, texto) for p in patrones)


def _formacion_menciona_industrial(texto: str) -> bool:
    patrones = [
        r"\bgrado\b.{0,60}\bindustrial",
        r"\bingenieria\b.{0,60}\bindustrial",
        r"\bindustrial\s+engineering\b",
    ]
    return any(re.search(p, texto) for p in patrones)
