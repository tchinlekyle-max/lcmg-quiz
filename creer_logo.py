import math
import os
import struct
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)


def clamp01(val: float) -> float:
    return max(0.0, min(1.0, val))


def mix_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp01(t)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def generer_logo_png(chemin_png: str, taille: int = 512):
    cx = cy = taille / 2.0
    r_ext = taille * 0.45
    r_anneau = taille * 0.375
    r_centre = taille * 0.35

    fond = (248, 250, 252)
    bleu_clair = (37, 99, 235)
    bleu_fonce = (15, 42, 99)
    or_vif = (245, 158, 11)
    or_clair = (253, 224, 71)
    blanc = (255, 255, 255)

    raw = bytearray()
    for y in range(taille):
        raw.append(0)
        py = y + 0.5
        for x in range(taille):
            px = x + 0.5
            dx = px - cx
            dy = py - cy
            dist = math.hypot(dx, dy)

            t_grad = clamp01(((px - (cx - r_centre)) + (py - (cy - r_centre))) / (2.0 * r_centre))
            disque_rgb = mix_rgb(bleu_clair, bleu_fonce, t_grad)

            angle = (math.atan2(dy, dx) + math.pi) % (2.0 * math.pi)
            t_or = 0.5 + 0.5 * math.sin(angle * 4.0)
            anneau_rgb = mix_rgb(or_vif, or_clair, t_or)

            rgb = fond
            alpha_ext = clamp01((r_ext + 1.0 - dist) / 2.0)
            if alpha_ext > 0:
                alpha_int = clamp01((r_anneau + 1.0 - dist) / 2.0)
                badge_rgb = mix_rgb(anneau_rgb, disque_rgb, alpha_int)

                # Étoile lumineuse à 4 branches au centre
                edx = px - cx
                edy = py - (cy - taille * 0.02)
                r_long = taille * 0.15
                r_court = taille * 0.045
                m1 = abs(edx) / r_long + abs(edy) / r_court
                m2 = abs(edx) / r_court + abs(edy) / r_long
                star_d = min(m1, m2)
                if star_d <= 1.05:
                    a_star = clamp01((1.05 - star_d) / 0.18)
                    badge_rgb = mix_rgb(badge_rgb, blanc, a_star)

                # Petite barre dorée en bas du badge intérieur
                if abs(edx) <= taille * 0.11 and abs(py - (cy + taille * 0.17)) <= taille * 0.018:
                    a_bar = clamp01((taille * 0.018 - abs(py - (cy + taille * 0.17))) / 1.5)
                    badge_rgb = mix_rgb(badge_rgb, or_clair, a_bar)

                rgb = mix_rgb(fond, badge_rgb, alpha_ext)

            raw.extend(rgb)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", taille, taille, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )
    with open(chemin_png, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    sortie = os.path.join(ASSETS_DIR, "logo.png")
    generer_logo_png(sortie, 512)
    print(f"Logo généré dans : {sortie}")