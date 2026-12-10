import json
import os
import struct
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMAS_DIR = os.path.join(BASE_DIR, "assets", "schemas")
os.makedirs(SCHEMAS_DIR, exist_ok=True)


def ecrire_png(chemin_png: str, largeur: int, hauteur: int, motif: str):
    """Génère un schéma PNG lisible (cadre + forme géométrique) sans dépendance externe."""
    palettes = {
        "geom_triangle": ((240, 247, 255), (15, 76, 129), (186, 230, 253)),
        "geom_cercle": ((239, 246, 255), (29, 78, 216), (191, 219, 254)),
        "geom_solide": ((243, 244, 246), (55, 65, 81), (209, 213, 219)),
        "geom_angles": ((245, 243, 255), (109, 40, 217), (221, 214, 254)),
        "svt_coeur": ((254, 242, 242), (185, 28, 28), (254, 202, 202)),
        "svt_poumon": ((240, 253, 250), (15, 118, 110), (153, 246, 228)),
        "svt_nerveux": ((250, 245, 255), (126, 34, 206), (233, 213, 255)),
        "svt_corps": ((236, 253, 245), (4, 120, 87), (167, 243, 208)),
        "pct_appareil": ((255, 251, 235), (180, 83, 9), (253, 230, 138)),
        "pct_optique": ((240, 249, 255), (3, 105, 161), (186, 230, 253)),
    }
    fond, trait, forme = palettes.get(motif, ((248, 250, 252), (30, 41, 59), (203, 213, 225)))

    cx, cy = largeur // 2, hauteur // 2
    rayon = min(largeur, hauteur) // 4
    marge = 14

    raw = bytearray()
    for y in range(hauteur):
        raw.append(0)
        for x in range(largeur):
            dx = x - cx
            dy = y - cy

            cadre = (
                x < marge
                or x >= largeur - marge
                or y < marge
                or y >= hauteur - marge
            )
            bord_interne = (
                marge + 6 <= x < marge + 10
                or largeur - marge - 10 <= x < largeur - marge - 6
                or marge + 6 <= y < marge + 10
                or hauteur - marge - 10 <= y < hauteur - marge - 6
            )

            en_forme = False
            bord_forme = False

            if motif in ("geom_triangle", "geom_angles"):
                # Triangle central
                h_tri = int(rayon * 1.7)
                y_top = cy - h_tri // 2
                y_bot = cy + h_tri // 2
                if y_top <= y <= y_bot:
                    progression = (y - y_top) / max(1, (y_bot - y_top))
                    demi_larg = int(progression * rayon * 1.3)
                    if abs(dx) <= demi_larg:
                        en_forme = True
                        if abs(abs(dx) - demi_larg) <= 3 or y >= y_bot - 3:
                            bord_forme = True
            elif motif in ("geom_cercle", "svt_coeur", "svt_nerveux", "pct_optique"):
                dist2 = dx * dx + dy * dy
                r_ext = int(rayon * 1.15)
                if dist2 <= r_ext * r_ext:
                    en_forme = True
                    if dist2 >= (r_ext - 4) * (r_ext - 4):
                        bord_forme = True
            else:
                # Rectangle / appareil / solide / organe
                rx = int(rayon * 1.45)
                ry = int(rayon * 0.95)
                if abs(dx) <= rx and abs(dy) <= ry:
                    en_forme = True
                    if abs(dx) >= rx - 4 or abs(dy) >= ry - 4:
                        bord_forme = True

            if cadre or bord_forme:
                rgb = trait
            elif bord_interne:
                rgb = forme
            elif en_forme:
                rgb = forme
            else:
                rgb = fond

            raw.extend(rgb)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", largeur, hauteur, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )
    with open(chemin_png, "wb") as f:
        f.write(png)


def generer_tous_les_schemas():
    schemas = {
        "schema_math_triangle.png": "geom_triangle",
        "schema_math_cercle.png": "geom_cercle",
        "schema_math_solide.png": "geom_solide",
        "schema_math_angles.png": "geom_angles",
        "schema_svt_coeur.png": "svt_coeur",
        "schema_svt_poumon.png": "svt_poumon",
        "schema_svt_nerveux.png": "svt_nerveux",
        "schema_svt_corps.png": "svt_corps",
        "schema_pct_appareil.png": "pct_appareil",
        "schema_pct_optique.png": "pct_optique",
    }
    for nom, motif in schemas.items():
        ecrire_png(os.path.join(SCHEMAS_DIR, nom), 560, 260, motif)


def choisir_schema(matiere: str, texte_q: str) -> str:
    q = texte_q.lower()

    if matiere == "MATH":
        if any(m in q for m in ("triangle", "hypoténuse", "pythagore", "thalès", "médiane", "hauteur")):
            return "schema_math_triangle.png"
        if any(m in q for m in ("cercle", "disque", "rayon", "diamètre", "périmètre", "aire")):
            return "schema_math_cercle.png"
        if any(m in q for m in ("cube", "pavé", "prisme", "cylindre", "cône", "sphère", "volume", "solide")):
            return "schema_math_solide.png"
        if any(m in q for m in ("angle", "complémentaire", "supplémentaire", "parallèle", "perpendiculaire", "bissectrice", "cosinus", "sinus", "tangente", "vecteur", "symétrie", "rotation", "translation")):
            return "schema_math_angles.png"
        return ""

    if matiere == "SVT":
        if any(m in q for m in ("cœur", "sang", "artère", "veine", "circulation", "cardiaque", "hématie", "globule")):
            return "schema_svt_coeur.png"
        if any(m in q for m in ("poumon", "respiration", "alvéole", "trachée", "bronche", "oxygène", "co2", "dioxyde")):
            return "schema_svt_poumon.png"
        if any(m in q for m in ("cerveau", "neurone", "nerf", "moelle", "réflexe", "système nerveux", "sensoriel")):
            return "schema_svt_nerveux.png"
        if any(m in q for m in ("corps humain", "estomac", "intestin", "rein", "urine", "muscle", "os", "squelette", "foie", "digestion", "organe", "cellule", "hormone", "ovaire", "testicule", "utérus", "fécondation")):
            return "schema_svt_corps.png"
        return ""

    if matiere == "PCT":
        if any(m in q for m in ("lentille", "prisme", "miroir", "optique", "lumière", "rayon lumineux", "image réelle", "foyer")):
            return "schema_pct_optique.png"
        if any(m in q for m in ("voltmètre", "ampèremètre", "multimètre", "ohm", "résistance", "pile", "générateur", "lampe", "interrupteur", "circuit", "thermomètre", "balance", "dynamomètre", "manomètre", "appareil", "mesure", "tension", "intensité")):
            return "schema_pct_appareil.png"
        return ""

    return ""


def mettre_a_jour_json():
    compteur_schemas = 0
    for matiere in ("MATH", "PCT", "SVT"):
        for niveau in ("debutant", "genie", "prof"):
            fichier = f"{matiere.lower()}_{niveau}.json"
            chemin = os.path.join(BASE_DIR, fichier)
            if not os.path.exists(chemin):
                continue
            with open(chemin, "r", encoding="utf-8") as f:
                questions = json.load(f)
            if not isinstance(questions, list):
                continue

            modifie = False
            for q in questions:
                schema = choisir_schema(matiere, q.get("question", ""))
                if schema:
                    q["schema"] = schema
                    compteur_schemas += 1
                    modifie = True

            if modifie:
                with open(chemin, "w", encoding="utf-8") as f:
                    json.dump(questions, f, ensure_ascii=False, indent=2)

    print(f"Terminé : {compteur_schemas} questions liées à un schéma dans assets/schemas/.")


if __name__ == "__main__":
    generer_tous_les_schemas()
    mettre_a_jour_json()