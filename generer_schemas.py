import json
import math
import os
import re
import struct
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMAS_DIR = os.path.join(BASE_DIR, "assets", "schemas")
os.makedirs(SCHEMAS_DIR, exist_ok=True)


class CanvasPNG:
    """Petit canevas RGB en mémoire sans dépendance externe avec tracé net."""

    def __init__(self, largeur: int, hauteur: int, fond=(248, 250, 252)):
        self.largeur = largeur
        self.hauteur = hauteur
        self.pixels = bytearray(fond) * (largeur * hauteur)

    def _set_pixel(self, x: int, y: int, rgb):
        ix = int(round(x))
        iy = int(round(y))
        if 0 <= ix < self.largeur and 0 <= iy < self.hauteur:
            idx = (iy * self.largeur + ix) * 3
            self.pixels[idx : idx + 3] = bytes(rgb)

    def remplir_rect(self, x0: int, y0: int, x1: int, y1: int, rgb):
        xa, xb = sorted((max(0, int(x0)), min(self.largeur - 1, int(x1))))
        ya, yb = sorted((max(0, int(y0)), min(self.hauteur - 1, int(y1))))
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                self._set_pixel(x, y, rgb)

    def contour_rect(self, x0: int, y0: int, x1: int, y1: int, rgb, epaisseur: int = 2):
        demi = max(0, epaisseur // 2)
        for k in range(-demi, epaisseur - demi):
            self.ligne(x0, y0 + k, x1, y0 + k, rgb, 1)
            self.ligne(x0, y1 + k, x1, y1 + k, rgb, 1)
            self.ligne(x0 + k, y0, x0 + k, y1, rgb, 1)
            self.ligne(x1 + k, y0, x1 + k, y1, rgb, 1)

    def ligne(self, x0: float, y0: float, x1: float, y1: float, rgb, epaisseur: int = 2):
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy), 1)) * 2
        rayon = max(0.5, epaisseur / 2.0)
        r2 = rayon * rayon

        for s in range(steps + 1):
            t = s / steps
            px = x0 + dx * t
            py = y0 + dy * t
            min_x = int(math.floor(px - rayon))
            max_x = int(math.ceil(px + rayon))
            min_y = int(math.floor(py - rayon))
            max_y = int(math.ceil(py + rayon))
            for y in range(min_y, max_y + 1):
                for x in range(min_x, max_x + 1):
                    if (x - px) ** 2 + (y - py) ** 2 <= r2:
                        self._set_pixel(x, y, rgb)

    def cercle(self, cx: float, cy: float, r: float, rgb, epaisseur: int = 2, rempli=None):
        min_x = int(math.floor(cx - r - epaisseur))
        max_x = int(math.ceil(cx + r + epaisseur))
        min_y = int(math.floor(cy - r - epaisseur))
        max_y = int(math.ceil(cy + r + epaisseur))
        r_ext = r + epaisseur / 2.0
        r_int = max(0.0, r - epaisseur / 2.0)

        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                d = math.hypot(x - cx, y - cy)
                if rempli is not None and d < r_int:
                    self._set_pixel(x, y, rempli)
                elif r_int <= d <= r_ext:
                    self._set_pixel(x, y, rgb)

    def arc(self, cx: float, cy: float, r: float, angle_deg_debut: float, angle_deg_fin: float, rgb, epaisseur: int = 2):
        steps = max(24, int(abs(angle_deg_fin - angle_deg_debut) * 2))
        prev_x = None
        prev_y = None
        for i in range(steps + 1):
            ang = math.radians(angle_deg_debut + (angle_deg_fin - angle_deg_debut) * (i / steps))
            x = cx + r * math.cos(ang)
            y = cy - r * math.sin(ang)
            if prev_x is not None:
                self.ligne(prev_x, prev_y, x, y, rgb, epaisseur)
            prev_x, prev_y = x, y

    def remplir_triangle(self, p1, p2, p3, rgb):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        min_x, max_x = int(math.floor(min(xs))), int(math.ceil(max(xs)))
        min_y, max_y = int(math.floor(min(ys))), int(math.ceil(max(ys)))

        def signe(a, b, c):
            return (a[0] - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (a[1] - c[1])

        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                pt = (x, y)
                d1 = signe(pt, p1, p2)
                d2 = signe(pt, p2, p3)
                d3 = signe(pt, p3, p1)
                has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
                has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
                if not (has_neg and has_pos):
                    self._set_pixel(x, y, rgb)

    def enregistrer_png(self, chemin_png: str):
        raw = bytearray()
        row_bytes = self.largeur * 3
        for y in range(self.hauteur):
            raw.append(0)
            debut = y * row_bytes
            raw.extend(self.pixels[debut : debut + row_bytes])

        def chunk(tag: bytes, data: bytes) -> bytes:
            crc = zlib.crc32(tag + data) & 0xFFFFFFFF
            return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

        ihdr = struct.pack("!IIBBBBB", self.largeur, self.hauteur, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw), level=6)
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat)
            + chunk(b"IEND", b"")
        )
        with open(chemin_png, "wb") as f:
            f.write(png)


def ecrire_png(chemin_png: str, largeur: int, hauteur: int, motif: str):
    """Génère un schéma PNG clair et lisible (cadre + figure schématique)."""
    palettes = {
        "geom_triangle": ((240, 247, 255), (15, 76, 129), (186, 230, 253), (217, 119, 6)),
        "geom_cercle": ((239, 246, 255), (29, 78, 216), (191, 219, 254), (14, 116, 144)),
        "geom_solide": ((243, 244, 246), (55, 65, 81), (209, 213, 219), (156, 163, 175)),
        "geom_angles": ((245, 243, 255), (109, 40, 217), (221, 214, 254), (190, 24, 93)),
        "svt_coeur": ((254, 242, 242), (185, 28, 28), (254, 202, 202), (29, 78, 216)),
        "svt_poumon": ((240, 253, 250), (15, 118, 110), (153, 246, 228), (13, 148, 136)),
        "svt_nerveux": ((250, 245, 255), (126, 34, 206), (233, 213, 255), (79, 70, 229)),
        "svt_corps": ((236, 253, 245), (4, 120, 87), (167, 243, 208), (5, 150, 105)),
        "pct_appareil": ((255, 251, 235), (180, 83, 9), (253, 230, 138), (22, 163, 74)),
        "pct_optique": ((240, 249, 255), (3, 105, 161), (186, 230, 253), (220, 38, 38)),
    }
    fond, trait, remplissage, accent = palettes.get(
        motif, ((248, 250, 252), (30, 41, 59), (203, 213, 225), (51, 65, 85))
    )

    c = CanvasPNG(largeur, hauteur, fond=fond)
    marge = 12
    c.contour_rect(marge, marge, largeur - marge, hauteur - marge, trait, epaisseur=3)
    c.contour_rect(marge + 6, marge + 6, largeur - marge - 6, hauteur - marge - 6, remplissage, epaisseur=1)

    cx, cy = largeur / 2.0, hauteur / 2.0 + 4.0

    if motif == "geom_triangle":
        # Triangle rectangle clair avec marque d'angle droit et hypoténuse mise en valeur
        a = (cx - 95, cy + 62)  # angle droit en bas à gauche
        b = (cx + 105, cy + 62)  # sommet droit
        d = (cx - 95, cy - 68)  # sommet haut
        c.remplir_triangle(a, b, d, remplissage)
        c.ligne(a[0], a[1], d[0], d[1], trait, epaisseur=3)
        c.ligne(a[0], a[1], b[0], b[1], trait, epaisseur=3)
        c.ligne(d[0], d[1], b[0], b[1], accent, epaisseur=4)
        # Petit carré d'angle droit
        t = 14
        c.ligne(a[0], a[1] - t, a[0] + t, a[1] - t, trait, epaisseur=2)
        c.ligne(a[0] + t, a[1] - t, a[0] + t, a[1], trait, epaisseur=2)
        for pt in (a, b, d):
            c.cercle(pt[0], pt[1], 4.5, trait, epaisseur=2, rempli=(255, 255, 255))

    elif motif == "geom_cercle":
        r = 74.0
        c.cercle(cx, cy, r, trait, epaisseur=3, rempli=remplissage)
        c.cercle(cx, cy, 4.0, trait, epaisseur=2, rempli=trait)
        # Diamètre horizontal et rayon incliné
        c.ligne(cx - r, cy, cx + r, cy, trait, epaisseur=2)
        c.ligne(cx, cy, cx + r * math.cos(math.radians(38)), cy - r * math.sin(math.radians(38)), accent, epaisseur=3)

    elif motif == "geom_solide":
        # Cube en perspective isométrique lisible
        w, h, dx, dy = 88.0, 88.0, 38.0, -28.0
        fx0, fy0 = cx - 55, cy - 22
        fx1, fy1 = fx0 + w, fy0 + h

        bx0, by0 = fx0 + dx, fy0 + dy
        bx1, by1 = fx1 + dx, fy1 + dy

        # Arêtes cachées en pointillés légers
        steps = 8
        for i in range(0, steps, 2):
            t1 = i / steps
            t2 = (i + 1) / steps
            c.ligne(
                fx0 + (bx0 - fx0) * t1,
                fy1 + (by1 - fy1) * t1,
                fx0 + (bx0 - fx0) * t2,
                fy1 + (by1 - fy1) * t2,
                accent,
                epaisseur=2,
            )

        # Face supérieure et face latérale droite
        c.remplir_triangle((fx0, fy0), (fx1, fy0), (bx1, by0), remplissage)
        c.remplir_triangle((fx0, fy0), (bx1, by0), (bx0, by0), remplissage)
        c.contour_rect(fx0, fy0, fx1, fy1, trait, epaisseur=3)
        for (p_start, p_end) in (
            ((fx0, fy0), (bx0, by0)),
            ((fx1, fy0), (bx1, by0)),
            ((fx1, fy1), (bx1, by1)),
        ):
            c.ligne(p_start[0], p_start[1], p_end[0], p_end[1], trait, epaisseur=3)
        c.ligne(bx0, by0, bx1, by0, trait, epaisseur=3)
        c.ligne(bx1, by0, bx1, by1, trait, epaisseur=3)

    elif motif == "geom_angles":
        # Deux demi-droites formant un angle net + arc gradué
        ox, oy = cx - 75, cy + 52
        c.ligne(ox, oy, ox + 175, oy, trait, epaisseur=3)
        ang = math.radians(42)
        c.ligne(ox, oy, ox + 175 * math.cos(ang), oy - 175 * math.sin(ang), trait, epaisseur=3)
        c.arc(ox, oy, 56, 0, 42, accent, epaisseur=3)
        c.cercle(ox, oy, 4.5, trait, epaisseur=2, rempli=(255, 255, 255))

    elif motif == "svt_coeur":
        # Schéma simplifié du cœur (deux lobes + vaisseaux supérieurs)
        c.remplir_rect(cx - 24, cy - 82, cx - 6, cy - 35, accent)
        c.remplir_rect(cx + 8, cy - 84, cx + 28, cy - 35, trait)
        c.cercle(cx - 26, cy - 12, 34, trait, epaisseur=3, rempli=remplissage)
        c.cercle(cx + 26, cy - 12, 34, trait, epaisseur=3, rempli=remplissage)
        c.remplir_triangle((cx - 58, cy - 4), (cx + 58, cy - 4), (cx, cy + 68), remplissage)
        c.ligne(cx - 58, cy - 4, cx, cy + 68, trait, epaisseur=3)
        c.ligne(cx + 58, cy - 4, cx, cy + 68, trait, epaisseur=3)
        c.ligne(cx, cy - 38, cx, cy + 64, trait, epaisseur=2)

    elif motif == "svt_poumon":
        # Trachée + deux bronches + deux lobes pulmonaires
        c.remplir_rect(cx - 8, cy - 78, cx + 8, cy - 18, remplissage)
        c.contour_rect(cx - 8, cy - 78, cx + 8, cy - 18, trait, epaisseur=2)
        c.ligne(cx, cy - 20, cx - 44, cy + 6, trait, epaisseur=3)
        c.ligne(cx, cy - 20, cx + 44, cy + 6, trait, epaisseur=3)
        c.cercle(cx - 52, cy + 16, 36, trait, epaisseur=3, rempli=remplissage)
        c.cercle(cx + 52, cy + 16, 36, trait, epaisseur=3, rempli=remplissage)

    elif motif == "svt_nerveux":
        # Centre nerveux (cerveau/moelle) + réseau de fibres
        c.cercle(cx, cy - 28, 38, trait, epaisseur=3, rempli=remplissage)
        c.remplir_rect(cx - 7, cy + 8, cx + 7, cy + 72, remplissage)
        c.contour_rect(cx - 7, cy + 8, cx + 7, cy + 72, trait, epaisseur=2)
        for y_branche in (cy + 24, cy + 44, cy + 62):
            c.ligne(cx - 7, y_branche, cx - 58, y_branche + 10, accent, epaisseur=2)
            c.ligne(cx + 7, y_branche, cx + 58, y_branche + 10, accent, epaisseur=2)

    elif motif == "svt_corps":
        # Schéma organique / cellulaire clair (contour d'organe + noyau/structure interne)
        c.cercle(cx, cy, 62, trait, epaisseur=3, rempli=remplissage)
        c.cercle(cx - 12, cy - 8, 22, accent, epaisseur=2, rempli=(255, 255, 255))
        c.cercle(cx + 22, cy + 14, 11, trait, epaisseur=2, rempli=accent)

    elif motif == "pct_optique":
        # Axe optique + lentille biconvexe + rayons lumineux
        c.ligne(cx - 150, cy, cx + 150, cy, trait, epaisseur=2)
        # Lentille verticale centrée
        c.arc(cx - 28, cy, 85, -35, 35, trait, epaisseur=3)
        c.arc(cx + 28, cy, 85, 145, 215, trait, epaisseur=3)
        # Rayon incident et rayon dévié vers le foyer
        foyer_x = cx + 85
        c.ligne(cx - 135, cy - 38, cx, cy - 38, accent, epaisseur=3)
        c.ligne(cx, cy - 38, foyer_x, cy, accent, epaisseur=3)
        c.cercle(foyer_x, cy, 4, accent, epaisseur=2, rempli=accent)

    elif motif == "pct_appareil":
        # Boîtier d'appareil / circuit schématique avec bornes + / -
        c.contour_rect(cx - 110, cy - 58, cx + 110, cy + 58, trait, epaisseur=3)
        c.contour_rect(cx - 86, cy - 38, cx + 86, cy + 4, accent, epaisseur=2)
        # Bornes supérieure et inférieure
        c.ligne(cx - 65, cy - 78, cx - 65, cy - 58, trait, epaisseur=3)
        c.ligne(cx + 65, cy - 78, cx + 65, cy - 58, trait, epaisseur=3)
        c.ligne(cx - 65, cy + 58, cx - 65, cy + 78, trait, epaisseur=3)
        c.ligne(cx + 65, cy + 58, cx + 65, cy + 78, trait, epaisseur=3)
        # Petite graduation visuelle
        for i in range(-3, 4):
            gx = cx + i * 20
            c.ligne(gx, cy - 18, gx, cy - 8, trait, epaisseur=2)

    c.enregistrer_png(chemin_png)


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


def _contient_terme(q: str, termes: tuple[str, ...]) -> bool:
    for terme in termes:
        t = terme.lower().strip()
        if not t:
            continue
        if re.fullmatch(r"[a-zàâäéèêëîïôöùûüç0-9_]+", t) and len(t) <= 5:
            if re.search(rf"\b{re.escape(t)}\b", q):
                return True
        elif t in q:
            return True
    return False


def choisir_schema(matiere: str, texte_q: str) -> str:
    q = (texte_q or "").lower()

    if matiere == "MATH":
        if _contient_terme(q, ("triangle", "hypoténuse", "pythagore", "thalès", "médiane", "hauteur")):
            return "schema_math_triangle.png"
        if _contient_terme(q, ("cercle", "disque", "rayon", "diamètre", "périmètre")):
            return "schema_math_cercle.png"
        if _contient_terme(q, ("cube", "pavé", "prisme", "cylindre", "cône", "sphère", "volume", "solide")):
            return "schema_math_solide.png"
        if _contient_terme(
            q,
            (
                "angle",
                "complémentaire",
                "supplémentaire",
                "parallèle",
                "perpendiculaire",
                "bissectrice",
                "cosinus",
                "sinus",
                "tangente",
                "vecteur",
                "symétrie",
                "rotation",
                "translation",
            ),
        ):
            return "schema_math_angles.png"
        return ""

    if matiere == "SVT":
        if _contient_terme(q, ("cœur", "sang", "artère", "veine", "circulation", "cardiaque", "hématie", "globule")):
            return "schema_svt_coeur.png"
        if _contient_terme(q, ("poumon", "respiration", "alvéole", "trachée", "bronche", "oxygène", "co2", "dioxyde")):
            return "schema_svt_poumon.png"
        if _contient_terme(q, ("cerveau", "neurone", "nerf", "moelle", "réflexe", "système nerveux", "sensoriel")):
            return "schema_svt_nerveux.png"
        if _contient_terme(
            q,
            (
                "corps humain",
                "estomac",
                "intestin",
                "rein",
                "urine",
                "muscle",
                "os",
                "squelette",
                "foie",
                "digestion",
                "organe",
                "cellule",
                "hormone",
                "ovaire",
                "testicule",
                "utérus",
                "fécondation",
            ),
        ):
            return "schema_svt_corps.png"
        return ""

    if matiere == "PCT":
        if _contient_terme(q, ("lentille", "prisme", "miroir", "optique", "lumière", "rayon lumineux", "image réelle", "foyer")):
            return "schema_pct_optique.png"
        if _contient_terme(
            q,
            (
                "voltmètre",
                "ampèremètre",
                "multimètre",
                "ohm",
                "résistance",
                "pile",
                "générateur",
                "lampe",
                "interrupteur",
                "circuit",
                "thermomètre",
                "balance",
                "dynamomètre",
                "manomètre",
                "appareil",
                "mesure",
                "tension",
                "intensité",
            ),
        ):
            return "schema_pct_appareil.png"
        return ""

    return ""


def mettre_a_jour_json():
    compteur_schemas = 0
    for matiere in ("MATH", "PCT", "SVT"):
        for niveau in ("debutant", "intermediaire", "genie", "prof"):
            fichier = f"{matiere.lower()}_{niveau}.json"
            chemin = os.path.join(BASE_DIR, fichier)
            if not os.path.exists(chemin):
                continue
            try:
                with open(chemin, "r", encoding="utf-8") as f:
                    questions = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(
                    f"Erreur JSON dans {fichier} (ligne {e.lineno}, colonne {e.colno}) : {e.msg}"
                ) from e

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
                    f.write("\n")

    print(f"Terminé : {compteur_schemas} questions liées à un schéma dans assets/schemas/.")


if __name__ == "__main__":
    generer_tous_les_schemas()
    mettre_a_jour_json()
