import json
from pathlib import Path
import random
import flet as ft


BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SCHEMAS_DIR = ASSETS_DIR / "schemas"

MATIERES = {
    "MATH": "Mathématiques",
    "PCT": "PCT (Physique / Chimie / Techno)",
    "SVT": "SVT",
}

NIVEAUX = {
    "debutant": "Débutant",
    "intermediaire": "Intermédiaire",
    "genie": "Génie",
}


def charger_questions(matiere: str, niveau: str) -> list[dict]:
    nom_fichier = f"{matiere.lower()}_{niveau.lower()}.json"
    candidats = [
        BASE_DIR / nom_fichier,
        ASSETS_DIR / nom_fichier,
    ]
    for chemin in candidats:
        if chemin.exists() and chemin.is_file():
            with open(chemin, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [
                    q for q in data
                    if isinstance(q, dict)
                    and q.get("question")
                    and isinstance(q.get("options"), list)
                    and len(q["options"]) > 0
                    and "reponse" in q
                ]
    return []


def normaliser_schema(schema_val: str | None) -> str:
    if not schema_val:
        return ""
    nom = str(schema_val).strip().replace("\\", "/")
    for prefix in ("assets/schemas/", "schemas/"):
        if nom.startswith(prefix):
            nom = nom[len(prefix):]
    return nom


def main(page: ft.Page):
    page.title = "LCMG QUIZ - 3e Cameroun"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 12
    page.scroll = ft.ScrollMode.AUTO

    etat = {
        "matiere": "MATH",
        "niveau": "debutant",
        "questions": [],
        "index": 0,
        "vies": 5,
        "score": 0,
        "repondu": False,
    }

    def largeur_utile() -> float:
        largeur_ecran = page.width or 360
        return max(260.0, min(720.0, float(largeur_ecran) - 24.0))

    def conteneur_centre(controls: list[ft.Control]) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                tight=True,
            ),
            width=largeur_utile(),
            padding=8,
        )

    def afficher_accueil():
        page.controls.clear()

        logo_existe = (ASSETS_DIR / "logo.png").exists()
        logo_control = (
            ft.Image(src="logo.png", width=130, height=130, fit="contain")
            if logo_existe
            else ft.Icon(ft.Icons.SCHOOL, size=76, color=ft.Colors.BLUE_700)
        )

        selection = {
            "matiere": etat["matiere"] if etat["matiere"] in MATIERES else "MATH",
            "niveau": etat["niveau"] if etat["niveau"] in NIVEAUX else "debutant",
        }

        largeur_champ = min(360.0, largeur_utile() - 16.0)

        dd_matiere = ft.Dropdown(
            label="Choisis une matière",
            value=selection["matiere"],
            options=[ft.dropdown.Option(key=k, text=v) for k, v in MATIERES.items()],
            width=largeur_champ,
        )

        dd_niveau = ft.Dropdown(
            label="Choisis un niveau",
            value=selection["niveau"],
            options=[ft.dropdown.Option(key=k, text=v) for k, v in NIVEAUX.items()],
            width=largeur_champ,
        )

        msg_erreur = ft.Text("", color=ft.Colors.RED_700, size=14, text_align=ft.TextAlign.CENTER)

        def maj_matiere(e):
            val = (e.control.value if e and e.control and e.control.value else None) or dd_matiere.value
            if val in MATIERES:
                selection["matiere"] = val

        def maj_niveau(e):
            val = (e.control.value if e and e.control and e.control.value else None) or dd_niveau.value
            if val in NIVEAUX:
                selection["niveau"] = val

        dd_matiere.on_change = maj_matiere
        dd_niveau.on_change = maj_niveau

        def demarrer_quiz(e):
            m = dd_matiere.value or selection["matiere"] or "MATH"
            n = dd_niveau.value or selection["niveau"] or "debutant"
            qs = charger_questions(m, n)
            if not qs:
                msg_erreur.value = f"Aucune question valide trouvée pour {m} ({n})."
                page.update()
                return

            questions_melangees = list(qs)
            random.shuffle(questions_melangees)

            etat["matiere"] = m
            etat["niveau"] = n
            etat["questions"] = questions_melangees
            etat["index"] = 0
            etat["vies"] = 5
            etat["score"] = 0
            etat["repondu"] = False
            afficher_question()

        page.add(
            ft.SafeArea(
                content=ft.Row(
                    [
                        conteneur_centre(
                            [
                                logo_control,
                                ft.Text(
                                    "LCMG QUIZ",
                                    size=30,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.BLUE_900,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    "Préparation 3e — Cameroun • 5 vies par partie",
                                    size=14,
                                    color=ft.Colors.GREY_700,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Divider(height=16),
                                dd_matiere,
                                dd_niveau,
                                msg_erreur,
                                ft.Button(
                                    content=ft.Text("Commencer le quiz"),
                                    icon=ft.Icons.PLAY_ARROW,
                                    on_click=demarrer_quiz,
                                    bgcolor=ft.Colors.BLUE_700,
                                    color=ft.Colors.WHITE,
                                    height=48,
                                    width=min(240.0, largeur_champ),
                                ),
                            ]
                        )
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                expand=True,
            )
        )
        page.update()

    def afficher_fin():
        page.controls.clear()
        total = len(etat["questions"])
        gagne = etat["vies"] > 0 and total > 0
        mat_label = MATIERES.get(etat["matiere"], etat["matiere"] or "")
        niv_label = NIVEAUX.get(etat["niveau"], etat["niveau"] or "")

        page.add(
            ft.SafeArea(
                content=ft.Row(
                    [
                        conteneur_centre(
                            [
                                ft.Icon(
                                    ft.Icons.EMOJI_EVENTS if gagne else ft.Icons.SENTIMENT_DISSATISFIED,
                                    size=68,
                                    color=ft.Colors.AMBER_700 if gagne else ft.Colors.RED_600,
                                ),
                                ft.Text(
                                    "Bravo, quiz terminé !" if gagne else "Plus de vies !",
                                    size=26,
                                    weight=ft.FontWeight.BOLD,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    f"{mat_label} — Niveau {niv_label}",
                                    size=15,
                                    color=ft.Colors.GREY_700,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    f"Score : {etat['score']} / {total}",
                                    size=20,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.BLUE_800,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    f"Vies restantes : {max(0, etat['vies'])} / 5",
                                    size=15,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Row(
                                    [
                                        ft.Button(
                                            content=ft.Text("Rejouer ce niveau"),
                                            icon=ft.Icons.REPLAY,
                                            on_click=lambda e: demarrer_rapide(),
                                            bgcolor=ft.Colors.BLUE_700,
                                            color=ft.Colors.WHITE,
                                        ),
                                        ft.OutlinedButton(
                                            content=ft.Text("Menu principal"),
                                            icon=ft.Icons.HOME,
                                            on_click=lambda e: afficher_accueil(),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    wrap=True,
                                    spacing=10,
                                ),
                            ]
                        )
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                expand=True,
            )
        )
        page.update()

    def demarrer_rapide():
        qs = charger_questions(etat["matiere"], etat["niveau"])
        if not qs:
            afficher_accueil()
            return
        random.shuffle(qs)
        etat["questions"] = qs
        etat["index"] = 0
        etat["vies"] = 5
        etat["score"] = 0
        etat["repondu"] = False
        afficher_question()

    def afficher_question():
        page.controls.clear()

        if etat["vies"] <= 0 or etat["index"] >= len(etat["questions"]):
            afficher_fin()
            return

        q_data = etat["questions"][etat["index"]]
        options = [str(o) for o in q_data["options"]]
        random.shuffle(options)
        bonne_reponse = str(q_data["reponse"])
        etat["repondu"] = False

        feedback = ft.Text("", size=15, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
        boutons_options = []
        largeur_btn = min(420.0, largeur_utile() - 16.0)

        schema_rel = normaliser_schema(q_data.get("schema"))
        schema_control = None
        if schema_rel and (SCHEMAS_DIR / schema_rel).exists():
            schema_control = ft.Image(
                src=f"schemas/{schema_rel}",
                width=min(320.0, largeur_btn),
                height=170,
                fit="contain",
            )

        def suivant(e):
            etat["index"] += 1
            afficher_question()

        btn_suivant = ft.Button(
            content=ft.Text(
                "Question suivante"
                if etat["index"] + 1 < len(etat["questions"]) and etat["vies"] > 0
                else "Voir le résultat"
            ),
            icon=ft.Icons.ARROW_FORWARD,
            visible=False,
            on_click=suivant,
            bgcolor=ft.Colors.BLUE_700,
            color=ft.Colors.WHITE,
        )

        def verifier_reponse(e, choix_texte: str, btn_clique: ft.Button):
            if etat["repondu"]:
                return
            etat["repondu"] = True

            for b in boutons_options:
                b.disabled = True
                if b.content.value == bonne_reponse:
                    b.bgcolor = ft.Colors.GREEN_600
                    b.color = ft.Colors.WHITE

            if choix_texte == bonne_reponse:
                etat["score"] += 1
                feedback.value = "Bonne réponse !"
                feedback.color = ft.Colors.GREEN_700
            else:
                etat["vies"] = max(0, etat["vies"] - 1)
                btn_clique.bgcolor = ft.Colors.RED_600
                btn_clique.color = ft.Colors.WHITE
                feedback.value = f"Mauvaise réponse. Réponse attendue : {bonne_reponse}"
                feedback.color = ft.Colors.RED_700

            vies_texte.value = (
                f"Vies : {'❤️' * etat['vies']}{'🤍' * (5 - etat['vies'])} ({etat['vies']}/5)"
            )
            score_texte.value = f"Score : {etat['score']}"
            btn_suivant.visible = True
            page.update()

        for opt in options:
            btn = ft.Button(
                content=ft.Text(opt, text_align=ft.TextAlign.CENTER, max_lines=3),
                width=largeur_btn,
                height=48,
            )
            btn.on_click = lambda e, txt=opt, b=btn: verifier_reponse(e, txt, b)
            boutons_options.append(btn)

        vies_texte = ft.Text(
            f"Vies : {'❤️' * etat['vies']}{'🤍' * (5 - etat['vies'])} ({etat['vies']}/5)",
            size=14,
            weight=ft.FontWeight.BOLD,
        )
        score_texte = ft.Text(
            f"Score : {etat['score']}",
            size=14,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLUE_800,
        )

        mat_label = MATIERES.get(etat["matiere"], etat["matiere"] or "")
        niv_label = NIVEAUX.get(etat["niveau"], etat["niveau"] or "")

        contenu_question = [
            ft.Row(
                [
                    ft.TextButton(
                        content=ft.Text("← Menu"),
                        on_click=lambda e: afficher_accueil(),
                    ),
                    vies_texte,
                    score_texte,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                wrap=True,
                spacing=6,
            ),
            ft.Text(
                f"{mat_label} • {niv_label} • Question {etat['index'] + 1}/{len(etat['questions'])}",
                size=13,
                color=ft.Colors.GREY_700,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Divider(height=10),
            ft.Text(
                str(q_data["question"]),
                size=19,
                weight=ft.FontWeight.W_600,
                text_align=ft.TextAlign.CENTER,
            ),
        ]

        if schema_control:
            contenu_question.append(schema_control)

        contenu_question.extend(boutons_options)
        contenu_question.extend([feedback, btn_suivant])

        page.add(
            ft.SafeArea(
                content=ft.Row(
                    [conteneur_centre(contenu_question)],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                expand=True,
            )
        )
        page.update()

    def sur_redimensionnement(e):
        if page.controls:
            if etat["questions"] and etat["index"] < len(etat["questions"]) and etat["vies"] > 0:
                afficher_question()
            else:
                afficher_accueil()

    page.on_resized = sur_redimensionnement
    afficher_accueil()


if __name__ == "__main__":
    ft.run(main, assets_dir=str(ASSETS_DIR))
