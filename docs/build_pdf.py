"""Construit docs/pipeline_explication.pdf à partir de docs/figures/.

Depuis projet-robustesse/ :
    pip install reportlab matplotlib numpy
    python docs/figures.py && python docs/build_pdf.py
"""
import os

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

FIG = "docs/figures"
OUT = "docs/pipeline_explication.pdf"

FONT_DIR = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf")
for name, file in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                   ("DV-BI", "DejaVuSans-BoldOblique.ttf"), ("DVM", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, file)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

ACC = colors.HexColor("#2F5D8A")
S = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.6, leading=13.8, alignment=TA_JUSTIFY,
                           spaceAfter=5),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=16, leading=20, textColor=ACC, spaceBefore=6,
                         spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=12, leading=15, textColor=ACC, spaceBefore=8,
                         spaceAfter=4),
    "h3": ParagraphStyle("h3", fontName="DV-B", fontSize=10.2, leading=13, spaceBefore=5, spaceAfter=2),
    "cap": ParagraphStyle("cap", fontName="DV-I", fontSize=8.3, leading=10.5, alignment=TA_CENTER,
                          textColor=colors.HexColor("#444444"), spaceAfter=8),
    "bullet": ParagraphStyle("bullet", fontName="DV", fontSize=9.6, leading=13.4, leftIndent=14,
                             bulletIndent=4, spaceAfter=2, alignment=TA_JUSTIFY),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=8, leading=10.3, backColor=colors.HexColor("#F3F4F6"),
                           borderPadding=5, leftIndent=4, rightIndent=4, spaceBefore=3, spaceAfter=8),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=8.2, leading=10.2),
    "cellb": ParagraphStyle("cellb", fontName="DV-B", fontSize=8.2, leading=10.2, textColor=colors.white),
    "box": ParagraphStyle("box", fontName="DV", fontSize=9.4, leading=13.2, alignment=TA_JUSTIFY),
    "title": ParagraphStyle("title", fontName="DV-B", fontSize=24, leading=30, textColor=ACC, alignment=TA_CENTER),
    "sub": ParagraphStyle("sub", fontName="DV", fontSize=12, leading=17, alignment=TA_CENTER,
                          textColor=colors.HexColor("#333333")),
}
W = A4[0] - 4 * cm

story = []


def P(text, style="body"):
    story.append(Paragraph(text, S[style]))


def H1(text):
    story.append(PageBreak())
    P(text, "h1")


def B(items):
    for it in items:
        story.append(Paragraph(it, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def code(text):
    story.append(Preformatted(text.strip("\n"), S["code"]))


def fig(name, caption, width=1.0):
    path = os.path.join(FIG, name)
    if not os.path.exists(path):
        P(f"<i>[figure manquante : {name}]</i>")
        return
    iw, ih = ImageReader(path).getSize()
    w = W * width
    story.append(KeepTogether([Image(path, width=w, height=w * ih / iw), Spacer(1, 3),
                               Paragraph(caption, S["cap"])]))


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBBBBB")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), ACC))
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 8))


def note(text, color="#FFF6E0", border="#E0A800"):
    t = Table([[Paragraph(text, S["box"])]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(color)),
                           ("BOX", (0, 0), (-1, -1), 1, colors.HexColor(border)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(t)
    story.append(Spacer(1, 8))


# =====================================================================================================
# page de titre
story.append(Spacer(1, 4.5 * cm))
P("Robustesses : sont-elles liées ?", "title")
story.append(Spacer(1, 0.4 * cm))
P("Le pipeline expliqué de A à Z, et ce qu'il reste à faire", "sub")
story.append(Spacer(1, 1.2 * cm))
P("Projet HDDL 2026 · INSA Toulouse · 5A IMG · Groupe 13<br/>Elias Debs, Aboubacar Bah, Ayman Aoubaida", "sub")
story.append(Spacer(1, 0.6 * cm))
P("Dépôt : github.com/abou0117/HDDL-MA-13 · document du 27 décembre 2026", "sub")
story.append(Spacer(1, 2.2 * cm))
note("<b>À qui s'adresse ce document.</b> À tout le groupe, pour que chacun sache exactement ce que fait le code, "
     "pourquoi il est construit comme ça, ce que contiendront les résultats et comment on compte les "
     "interpréter. Il suit l'ordre d'exécution du pipeline. Les sections 11 à 14 portent sur la suite : "
     "construire <font face='DVM'>results.csv</font>, l'analyser et l'interpréter.<br/><br/>"
     "<b>Attention aux figures.</b> Les figures marquées « DONNÉES FICTIVES » montrent seulement la "
     "<i>forme</i> des analyses prévues. Leurs chiffres sont inventés et ne doivent pas être cités. Les autres "
     "figures viennent du code ou des vraies données (CIFAR-10, <font face='DVM'>spectres/augmentations.npz</font>).",
     color="#EEF4FB", border="#2F5D8A")

# =====================================================================================================
H1("Résumé en une page")
P("<b>Question.</b> Quand on rend un réseau robuste à un type de perturbation (bruit, flou, brouillard, attaque "
  "adversariale…), devient-il aussi robuste aux autres ? Quelles robustesses vont ensemble et lesquelles "
  "s'opposent ?")
P("<b>Expérience.</b> On entraîne un ResNet-18 sur CIFAR-10 (pré-entraînement de 200 epochs sur images "
  "propres). On en tire six modèles M0 à M5 par 30 epochs de fine-tuning. Ils ne diffèrent que par "
  "l'augmentation de données : M0 aucune, M1 bruit gaussien, M2 flou gaussien, M3 contraste et luminosité, M4 "
  "attaque PGD (entraînement adversarial), M5 brouillard synthétique. On refait tout avec deux seeds, soit 12 modèles.")
P("<b>Évaluation.</b> Chaque modèle passe 105 tests : images propres, 19 corruptions de CIFAR-10-C à 5 "
  "sévérités, CIFAR-10.1 (nouvelles photos) et les attaques FGSM et PGD-20 à ε = 1, 2, 4 et 8/255. Une ligne "
  "par test, donc 12 × 105 = 1 260 lignes dans <font face='DVM'>results.csv</font>.")
P("<b>Piste d'explication.</b> L'hypothèse est fréquentielle (Yin et al., 2019). Certaines perturbations "
  "touchent les détails fins de l'image, les <i>hautes fréquences</i> (bruits, flous, attaques). D'autres "
  "modifient l'image globalement, les <i>basses fréquences</i> (brouillard, contraste). Être robuste aux unes "
  "pourrait coûter de la robustesse aux autres. Pour le vérifier au lieu de le supposer, on calcule le spectre "
  "de Fourier de chaque perturbation.")
P("<b>État actuel.</b> Le code est écrit, testé en miniature (notebook <font face='DVM'>02_pipeline</font> en "
  "mode démo) et poussé sur le dépôt. Les spectres des augmentations sont calculés. Les vrais entraînements "
  "(<font face='DVM'>run_all.sh</font>) restent à lancer sur une machine avec GPU (labo).")
P("<b>Ce qui reste.</b> (1) Lancer <font face='DVM'>run_all.sh</font>. (2) Concaténer les 12 CSV en "
  "<font face='DVM'>results.csv</font> et le vérifier. (3) Analyser : chute, gain par rapport à M0, matrice "
  "« entraîné pour × testé sur », corrélations, ACP, spectres. (4) Interpréter : l'hypothèse fréquentielle "
  "tient-elle, quels compromis, quel rôle pour l'accuracy propre ? (5) Rendus : notebook propre, README, "
  "executive summary.")
fig("01_pipeline.png", "Figure 1. Vue d'ensemble du pipeline. Orange : entraînement, vert : évaluation, violet : "
    "spectres et analyse.")

# =====================================================================================================
H1("1. La question et l'idée")
P("Un classifieur d'images peut perdre beaucoup d'accuracy quand on modifie un peu l'image d'entrée, alors qu'un "
  "humain la reconnaît toujours. Cette fragilité a plusieurs visages :")
B(["<b>Perturbations aléatoires « naturelles »</b> : bruit de capteur, flou de mise au point ou de bougé, neige, "
   "brouillard, contraste, compression JPEG… Le jeu de référence est <b>CIFAR-10-C</b> (Hendrycks &amp; "
   "Dietterich, 2019).",
   "<b>Perturbations adversariales</b> : un changement minuscule (|δ| ≤ 8/255 par pixel), calculé avec le "
   "gradient du modèle pour le tromper (<b>FGSM</b>, <b>PGD</b>). Invisible à l'œil, il peut faire tomber "
   "l'accuracy à presque 0 %.",
   "<b>Changement de distribution</b> : de nouvelles photos prises « comme » CIFAR-10 mais quelques années après. "
   "C'est <b>CIFAR-10.1</b> (Recht et al., 2019). Les modèles y perdent typiquement 8 à 10 points, sans "
   "perturbation visible."])
P("Ces robustesses sont souvent étudiées séparément. Notre question : <b>sont-elles liées ?</b> Si on entraîne "
  "contre le bruit, gagne-t-on aussi contre le flou, contre les attaques ? Perd-on contre le brouillard ?")
P("Méthode : on garde tout identique sauf l'augmentation de données. Six modèles partent du même modèle "
  "pré-entraîné et ont la même architecture, le même optimiseur, le même nombre d'epochs. Chacun voit une "
  "seule famille de perturbations pendant le fine-tuning. Une différence de robustesse entre eux vient donc de "
  "l'augmentation, et non du hasard de l'initialisation ou d'un hyperparamètre. Chaque modèle est ensuite "
  "testé sur <i>tout</i>, y compris ce qu'il n'a jamais vu. On mesure alors les <b>transferts</b> (gain sur une "
  "perturbation non vue) et les <b>compromis</b> (perte sur une autre).")
P("L'idée fréquentielle", "h2")
P("Une image se décompose en fréquences (transformée de Fourier, section 9). Les basses fréquences portent les "
  "formes et les couleurs globales, les hautes fréquences les contours et la texture. Yin et al. (2019) montrent "
  "qu'entraîner avec du bruit gaussien ou de façon adversariale rend un modèle robuste aux perturbations "
  "hautes fréquences, mais <i>moins</i> robuste aux basses fréquences (brouillard, contraste). Le modèle "
  "apprend à ignorer les détails fins et s'appuie donc davantage sur les basses fréquences. Si c'est vrai "
  "chez nous, les perturbations devraient se regrouper en familles fréquentielles, avec des compromis entre "
  "familles. C'est notre première piste, mais on reste ouverts à d'autres lectures (rôle de l'accuracy "
  "propre, de la sévérité, de l'architecture).")
note("<b>Pourquoi un pré-entraînement commun puis du fine-tuning ?</b> (1) Les six modèles ont exactement le même "
     "point de départ, donc les écarts viennent de l'augmentation seule. (2) C'est bien moins cher : 200 epochs "
     "une fois par seed, puis 30 epochs par modèle, au lieu de 6 × 200. (3) M0 est lui aussi fine-tuné 30 "
     "epochs, sur images propres. C'est le bon témoin : il a reçu autant d'entraînement que les autres, sans "
     "augmentation.")

# =====================================================================================================
H1("2. Vue d'ensemble : scripts et fichiers")
P("Tout se lance depuis la racine du dépôt. Le code commun est dans <font face='DVM'>src/</font>. Les scripts "
  "à la racine enchaînent les étapes.")
table([["Étape", "Script", "Ce qu'il fait", "Sortie"],
       ["0. Données", "python -m src.data", "Télécharge CIFAR-10, CIFAR-10.1, CIFAR-10-C (2,9 Go) et crée le split "
        "de validation", "data/, splits/val_idx.npy"],
       ["1. Pré-entraînement", "pretrain.py --seed s", "ResNet-18 de zéro, 200 epochs, images propres",
        "checkpoints/M_resnet18_s&lt;s&gt;.pt"],
       ["1b. Choix du lr", "notebooks/01_lr_search", "Essaie 3 lr de fine-tuning sur M4 (le cas le plus dur)",
        "configs/finetune.json"],
       ["2. Fine-tuning", "finetune.py --aug A --seed s", "30 epochs depuis le modèle de base avec "
        "l'augmentation A", "checkpoints/M&lt;k&gt;_s&lt;s&gt;.pt"],
       ["3. Évaluation", "evaluate.py --model Mk --seed s", "105 tests + spectre des attaques",
        "results/M&lt;k&gt;_s&lt;s&gt;.csv, spectres/M&lt;k&gt;_s&lt;s&gt;.npz"],
       ["3b. Spectres", "spectra_corruptions.py", "Spectre des augmentations et des 95 corruptions "
        "CIFAR-10-C", "spectres/augmentations.npz, corruptions.npz"],
       ["4. Analyse", "notebooks/02_pipeline", "Lit tous les CSV et spectres, fait les figures", "figures"],
       ["Tout", "run_all.sh", "Enchaîne 3b, puis 1, 2, 3 pour les 6 modèles et les 2 seeds", "tout ce qui précède"]],
      [0.15, 0.22, 0.36, 0.27])
P("Le code commun", "h2")
table([["Fichier", "Contenu"],
       ["src/data.py", "Chargement de CIFAR-10 (train / val / test), CIFAR-10-C, CIFAR-10.1, split de validation, "
        "validation perturbée à seed fixe"],
       ["src/models.py", "ResNet-18 adapté à CIFAR (32×32), normalisation incluse dans le modèle"],
       ["src/augmentations.py", "Les 5 perturbations d'entraînement et leurs paramètres, transformations train/test"],
       ["src/attacks.py", "FGSM, PGD, PGD sur une fraction du batch (pour M4)"],
       ["src/train.py", "Boucle d'entraînement (fit), évaluation, sauvegarde best/last, reprise, logs CSV"],
       ["src/spectra.py", "Spectre de Fourier moyen d'une perturbation, profil radial, part hautes fréquences"]],
      [0.25, 0.75])
P("Les notebooks", "h2")
B(["<font face='DVM'>00_check_data</font> : télécharge les données, vérifie les formes et les valeurs, "
   "produit <font face='DVM'>results/aug_grid.png</font> (figure 2).",
   "<font face='DVM'>01_lr_search</font> : choisit le learning rate du fine-tuning (section 6).",
   "<font face='DVM'>02_pipeline</font> : montre chaque étape. Sans vrais résultats, il tourne en mode démo "
   "(2 000 images, 1 epoch, 3 modèles, chiffres sans valeur). Avec les vrais CSV, il devient le notebook "
   "d'analyse."])

# =====================================================================================================
H1("3. Les données")
P("CIFAR-10", "h2")
P("60 000 images couleur 32×32 en 10 classes (avion, auto, oiseau, chat, cerf, chien, grenouille, cheval, bateau, "
  "camion), soit 50 000 d'entraînement et 10 000 de test. Les pixels sont ramenés dans [0, 1]. "
  "La normalisation (moyenne et écart-type par canal) est faite <i>dans</i> le modèle (couche "
  "<font face='DVM'>Normalize</font>). Ainsi les attaques et les perturbations travaillent directement dans "
  "l'espace des pixels [0, 1], et ε = 8/255 veut bien dire « 8 niveaux de gris sur 255 ».")
P("Split de validation", "h2")
P("On met de côté 5 000 images d'entraînement (500 par classe, tirées avec la seed 0) pour la validation. Les "
  "indices sont fixés dans <font face='DVM'>splits/val_idx.npy</font>, commité dans le dépôt : tout le monde a le "
  "même split. On entraîne sur les 45 000 restantes. La validation sert à choisir la meilleure epoch "
  "(<font face='DVM'>best.pt</font>). Le test n'est jamais utilisé pour une décision : il ne sert qu'à "
  "l'évaluation finale.")
P("CIFAR-10-C (corruptions)", "h2")
P("Ce sont les 10 000 images de test de CIFAR-10 corrompues par 19 types de corruptions, chacune à 5 sévérités, "
  "soit 950 000 images. <b>Aucun modèle n'est entraîné dessus</b>. Nos augmentations d'entraînement sont "
  "nos propres implémentations (section 6), proches de certaines corruptions mais pas identiques. Cela "
  "permet de tester une vraie généralisation. Le code range les 19 corruptions en familles fréquentielles :")
table([["Famille", "Corruptions", "Effet attendu sur le spectre"],
       ["high_add", "gaussian_noise, shot_noise, impulse_noise, speckle_noise", "ajoutent de l'énergie dans les "
        "hautes fréquences"],
       ["high_remove", "gaussian_blur, defocus_blur, glass_blur, motion_blur, zoom_blur, pixelate, jpeg_compression",
        "retirent des hautes fréquences (détails effacés)"],
       ["low", "fog, contrast, brightness, saturate", "changement global, basses fréquences"],
       ["mixed", "frost, snow, spatter, elastic_transform", "un peu de tout"],
       ["adversarial", "fgsm, pgd", "a priori hautes fréquences, mais dépend du modèle attaqué"],
       ["shift", "cifar10.1", "pas de perturbation : nouvelles photos"]],
      [0.15, 0.5, 0.35])
P("Ces familles sont une <i>hypothèse</i>. Les spectres de la section 9 servent à les vérifier "
  "(<font face='DVM'>spectres/corruptions.npz</font>).")
P("CIFAR-10.1", "h2")
P("2 000 nouvelles images collectées en suivant le protocole de CIFAR-10. Sans perturbation artificielle, elles "
  "mesurent la robustesse au <b>changement de distribution</b>. Classiquement, l'accuracy y est quelques points "
  "sous celle du test CIFAR-10, et les deux sont très corrélées (section 12, « robustesse effective »).")

# =====================================================================================================
H1("4. Le modèle : ResNet-18 adapté à CIFAR")
P("On prend le ResNet-18 de torchvision (He et al., 2016), sans poids pré-entraînés, avec deux modifications "
  "standard pour les petites images 32×32 :")
B(["la première convolution 7×7 de pas 2 devient une convolution <b>3×3 de pas 1</b> ;",
   "le max-pooling initial est supprimé.",
   "Sans ces changements, une image 32×32 serait réduite à 8×8 dès la première couche, et on perdrait la "
   "résolution spatiale (environ 11,2 M paramètres au total)."])
P("Le modèle complet est <font face='DVM'>Sequential(Normalize(), resnet18)</font>. Il prend des images dans "
  "[0, 1] et renvoie 10 logits. La colonne <font face='DVM'>arch</font> du CSV et le dictionnaire "
  "<font face='DVM'>ARCHS</font> de <font face='DVM'>src/models.py</font> permettent d'ajouter d'autres "
  "architectures plus tard sans toucher au reste.")

P("5. Étape 1 : le pré-entraînement", "h1")
table([["Paramètre", "Valeur", "Pourquoi"],
       ["Epochs", "200", "Convergence quasi complète (choix fait en amont : ~95 % du maximum)"],
       ["Optimiseur", "SGD, momentum 0,9, weight decay 5·10⁻⁴", "Recette standard qui marche sur CIFAR/ResNet"],
       ["Learning rate", "0,1 puis décroissance cosinus jusqu'à 0", "Pas besoin de régler des paliers"],
       ["Batch", "128", "Standard"],
       ["Augmentation", "RandomCrop(32, padding 4) + flip horizontal", "La base de tous les modèles"],
       ["Sélection", "Epoch de meilleure accuracy propre sur la validation", "Pas de test utilisé"],
       ["Précision mixte", "AMP sur GPU NVIDIA uniquement", "Environ 2× plus rapide sur GPU"]],
      [0.2, 0.38, 0.42])
P("Sauvegardes et reprise", "h2")
P("À chaque epoch, <font face='DVM'>fit</font> (dans <font face='DVM'>src/train.py</font>) écrit :")
B(["<font face='DVM'>checkpoints/&lt;run&gt;_last.pt</font> : tout l'état (poids, optimiseur, scheduler, epoch, "
   "historique). Si le run est coupé (machine éteinte, session fermée), relancer la même commande reprend "
   "là où il s'était arrêté.",
   "<font face='DVM'>checkpoints/&lt;nom&gt;.pt</font> : uniquement les poids, à chaque nouvelle meilleure "
   "epoch de validation (le « best »).",
   "<font face='DVM'>logs/&lt;run&gt;.csv</font> : une ligne par epoch (loss, accuracy train, val, val propre, "
   "lr, durée).",
   "À la fin, <font face='DVM'>configs/&lt;run&gt;.json</font> résume le run (hyperparamètres, meilleure epoch, "
   "versions). C'est ce fichier que <font face='DVM'>run_all.sh</font> regarde pour savoir qu'un run est fini."])

# =====================================================================================================
H1("6. Étape 2 : le fine-tuning des six modèles")
P("Chaque modèle repart des poids pré-entraînés de sa seed et s'entraîne <b>30 epochs</b> avec la même recette "
  "(SGD, cosinus, batch 128). Seule l'augmentation change. Elle est appliquée à <b>50 % des images</b> "
  "(p = 0,5), après crop et flip, avec une <b>intensité tirée au hasard</b> à chaque fois. Le modèle voit "
  "donc des images propres, faiblement et fortement perturbées. C'est ce qui garde une bonne accuracy propre.")
table([["Modèle", "Augmentation", "Paramètres (src/augmentations.py)", "Critère du best.pt", "« Vu » à l'entraînement"],
       ["M0", "aucune (témoin)", "—", "val propre", "—"],
       ["M1", "bruit gaussien", "x + σ·N(0,1), σ ~ U(0 ; 0,15), puis clamp [0,1]", "val bruitée", "gaussian_noise"],
       ["M2", "flou gaussien", "noyau 5×5, σ ~ U(0,1 ; 2)", "val floutée", "gaussian_blur"],
       ["M3", "contraste et luminosité", "ColorJitter : luminosité ×[0,5 ; 1,5], contraste ×[0,2 ; 1,5]",
        "val perturbée", "contrast, brightness"],
       ["M4", "PGD (adversarial)", "PGD-10, ε = 8/255, α = 2/255, sur la moitié de chaque batch",
        "val sous PGD-10", "pgd"],
       ["M5", "brouillard synthétique", "mélange avec un voile lisse : (1−a)·x + a·voile, a ~ U(0 ; 0,6), "
        "voile = bruit 4×4 interpolé bicubique", "val embrumée", "fog"]],
      [0.1, 0.18, 0.35, 0.15, 0.22])
fig("00_aug_grid.png", "Figure 2. Les augmentations appliquées à coup sûr (p = 1) sur 5 images de test. La colonne "
    "pgd est calculée avec un modèle <i>non entraîné</i>, juste pour montrer l'amplitude de ε = 8/255 "
    "(notebooks/00_check_data).", width=0.82)
P("Points importants", "h2")
B(["<b>Sélection du best.pt.</b> Chaque modèle garde l'epoch où il est le meilleur sur <i>sa</i> validation "
   "perturbée : propre pour M0, perturbée par son augmentation (seed fixe, mêmes images à chaque epoch) pour "
   "M1, M2, M3, M5, attaquée par PGD-10 pour M4. Le best de M4 est donc le plus robuste, pas le plus précis. "
   "Il faudra le rappeler dans le rapport.",
   "<b>Learning rate.</b> Le notebook <font face='DVM'>01_lr_search</font> fine-tune M4 pendant 5 epochs sur "
   "10 000 images avec lr ∈ {0,1 ; 0,01 ; 0,001}. Il garde le plus grand lr qui ne diverge pas et l'écrit dans "
   "<font face='DVM'>configs/finetune.json</font>, que lit <font face='DVM'>finetune.py</font>. Sans ce fichier, "
   "le lr par défaut est 0,01.",
   "<b>« Vu » ≠ identique.</b> La colonne <font face='DVM'>seen_in_training</font> marque la corruption de "
   "CIFAR-10-C la plus proche de l'augmentation. Mais notre brouillard n'est pas celui de CIFAR-10-C, et notre "
   "ColorJitter n'est pas leur contraste. Même la « diagonale » de la matrice mesure déjà un peu de transfert.",
   "<b>Coût de M4.</b> Chaque batch demande 10 passes avant/arrière de PGD sur la moitié des images. M4 coûte "
   "environ 6 fois plus cher que les autres fine-tunings (figure 3)."])
fig("02_schedule.png", "Figure 3. Ordre des runs dans run_all.sh et durée relative (ordre de grandeur).")

# =====================================================================================================
H1("7. Les attaques adversariales : FGSM et PGD")
P("Une attaque cherche, autour d'une image x, une image x' qui <b>maximise la loss</b> du modèle tout en restant "
  "proche de x : chaque pixel bouge d'au plus ε (norme L∞, « boule » de rayon ε). On attaque le modèle évalué "
  "lui-même (attaque <i>white-box</i>) : chaque modèle reçoit ses propres attaques.")
P("<b>FGSM</b> (Goodfellow et al., 2015) fait un seul pas dans la direction du signe du gradient :")
code("x' = clip[0,1]( x + ε · sign(∇x L(f(x), y)) )")
P("<b>PGD</b> (Madry et al., 2018) part d'un point aléatoire de la boule et fait plusieurs petits pas de taille α. "
  "Après chaque pas, il reprojette dans la boule (et dans [0, 1]) :")
code("""x0 = x + U(-ε, ε)
x(t+1) = Proj_{|x'-x|∞ ≤ ε}( x(t) + α · sign(∇x L(f(x(t)), y)) )""")
fig("06_pgd.png", "Figure 4. FGSM et PGD sur un exemple jouet en 2D. Le carré vert est la boule L∞ de rayon ε. PGD "
    "suit la pente de la loss pas à pas, ce qui le rend plus fort que FGSM.")
table([["", "À l'entraînement (M4)", "À l'évaluation (tous les modèles)"],
       ["Attaque", "PGD-10", "FGSM et PGD-20"],
       ["ε", "8/255", "1/255, 2/255, 4/255, 8/255 (sévérités 1 à 4)"],
       ["Pas α", "2/255", "ε/4"],
       ["Images", "la moitié de chaque batch", "les 1 000 premières images de test, les mêmes pour tous"],
       ["Départ aléatoire", "oui", "oui pour PGD (seed fixe)"]],
      [0.2, 0.35, 0.45])
P("On évalue avec un PGD plus fort (20 pas) que celui de l'entraînement (10 pas). Sinon M4 aurait l'air "
  "robuste seulement parce qu'il connaît l'attaque. On ne garde que 1 000 images, car PGD-20 coûte 20 "
  "passes par image. Contrepartie : une incertitude d'environ ±1,5 point sur ces accuracies (section 12).")

# =====================================================================================================
H1("8. Étape 3 : l'évaluation et le fichier de résultats")
P("<font face='DVM'>evaluate.py</font> charge le best.pt d'un modèle et le passe sur les 105 tests :")
fig("03_tests.png", "Figure 5. Composition des 105 tests d'un modèle, colorés par famille fréquentielle.")
P("Il écrit <font face='DVM'>results/M&lt;k&gt;_s&lt;seed&gt;.csv</font>, une ligne par test :")
table([["Colonne", "Signification", "Exemple"],
       ["arch", "architecture", "resnet18"],
       ["model", "M0 à M5", "M1"],
       ["seed", "0 ou 1", "0"],
       ["perturbation", "nom du test", "shot_noise"],
       ["family", "famille fréquentielle (section 3)", "high_add"],
       ["severity", "0 pour clean et cifar10.1, 1 à 5 pour CIFAR-10-C, 1 à 4 pour les attaques", "3"],
       ["eps", "ε de l'attaque (0 sinon)", "0.03137"],
       ["n_steps", "nombre de pas de l'attaque (1 pour FGSM, 20 pour PGD, 0 sinon)", "20"],
       ["accuracy", "accuracy brute, entre 0 et 1", "0.861"],
       ["seen_in_training", "1 si le modèle a vu cette perturbation (ou la plus proche) à l'entraînement", "0"]],
      [0.2, 0.6, 0.2])
P("Il écrit aussi <font face='DVM'>spectres/M&lt;k&gt;_s&lt;seed&gt;.npz</font> : le spectre des perturbations "
  "δ = x' − x produites par FGSM et PGD sur ce modèle, pour chaque ε. Les attaques dépendent du modèle, leur "
  "spectre aussi : c'est un résultat en soi (section 12).")
note("<b>Le fichier final.</b> <font face='DVM'>results.csv</font> est la concaténation des 12 CSV "
     "(6 modèles × 2 seeds × 105 lignes = 1 260 lignes). Toute l'analyse part de ce seul tableau. Le notebook "
     "<font face='DVM'>02_pipeline</font> fait déjà cette concaténation en mémoire. Il reste à l'écrire sur "
     "disque (section 11).")

# =====================================================================================================
H1("9. Les spectres de Fourier")
P("Pourquoi Fourier ?", "h2")
P("La transformée de Fourier 2D décompose une image en une somme d'ondes de différentes fréquences. Le centre de "
  "la carte (après <font face='DVM'>fftshift</font>) est la fréquence nulle, la couleur moyenne. Plus on s'éloigne "
  "du centre, plus les ondes sont fines. Sur une image 32×32, le rayon va de 0 à 16 (plus haute fréquence sur un "
  "axe) et jusqu'à ≈ 22 dans les coins.")
fig("04_fourier.png", "Figure 6. Une image de test CIFAR-10, son spectre (log de l'amplitude) et sa décomposition "
    "en basses (rayon ≤ 8) et hautes fréquences (rayon &gt; 8). Presque toute l'énergie d'une image naturelle est "
    "dans les basses fréquences.")
P("Ce que calcule src/spectra.py", "h2")
P("Pour une perturbation, on ne regarde pas l'image mais <b>ce qui a changé</b> : δ = x<sub>perturbée</sub> − "
  "x<sub>propre</sub>, sur les mêmes images. Puis :")
B(["<b>carte moyenne</b> : |FFT2(δ)| moyennée sur les images et les 3 canaux, centrée (32×32) ;",
   "<b>profil radial</b> : moyenne de la carte sur chaque anneau de rayon entier 0, 1, …, 16 ;",
   "<b>hf</b> : part de l'énergie (amplitude²) au-delà du rayon 8. C'est un seul nombre pour dire « plutôt hautes "
   "ou plutôt basses fréquences »."])
code("""spectres/augmentations.npz   les 4 augmentations (2 000 images de val, seed fixe)
spectres/corruptions.npz     les 19 × 5 corruptions de CIFAR-10-C (2 000 images de test)
spectres/M<k>_s<seed>.npz    FGSM et PGD à chaque ε, sur le modèle M<k>
clés : <nom>_map (32×32), <nom>_radial (17 valeurs), <nom>_hf (scalaire)""")
fig("05_aug_spectra.png", "Figure 7. Spectres réels des quatre augmentations (déjà calculés, dans le dépôt). "
    "En haut : carte 2D (log), cercle = rayon 8. En bas : profils radiaux normalisés.")
P("Comment lire la figure 7", "h2")
B(["<b>Bruit gaussien : hf = 0,80.</b> Le profil est plat : un bruit blanc met la même énergie partout. 0,80 est "
   "aussi la part de la surface de la carte au-delà du rayon 8 (1 − π·8²/32² ≈ 0,80). C'est la valeur de "
   "référence d'une perturbation « sans préférence » : au-dessus, elle penche vers les hautes fréquences, "
   "en dessous vers les basses.",
   "<b>Flou : hf = 0,52, ce qui semble paradoxal.</b> Le flou <i>retire</i> des hautes fréquences, donc "
   "δ = flou(x) − x vaut « moins les détails de x ». δ est nul à la fréquence 0 (le flou garde la couleur "
   "moyenne) et son énergie est dans les moyennes et hautes fréquences. Retenir : pour high_remove, le spectre "
   "de δ montre <i>où</i> l'image perd de l'énergie, pas où elle en gagne.",
   "<b>Contraste/luminosité (0,02) et brouillard (0,02)</b> : presque toute l'énergie est au centre. Ce sont "
   "des changements globaux, en basses fréquences, comme prévu."])
P("Les quatre augmentations couvrent donc bien les trois régimes visés : ajout de hautes fréquences (M1), "
  "retrait de hautes fréquences (M2), basses fréquences (M3, M5). M4 est le cas à part : son spectre dépend du "
  "modèle attaqué, et c'est une des choses à regarder.")

# =====================================================================================================
H1("10. Lancer le pipeline")
P("Sur une machine avec GPU (labo), depuis la racine du dépôt :")
code("""git clone https://github.com/abou0117/HDDL-MA-13.git && cd HDDL-MA-13
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.data                 # télécharge les données (~3 Go avec CIFAR-10-C)
python pretrain.py --seed 0        # modèle de base seed 0
# ouvrir notebooks/01_lr_search.ipynb → écrit configs/finetune.json
nohup bash run_all.sh &            # tout le reste (reprend tout seul si coupé)
tail -f logs/run_all.log           # suivre l'avancement""")
B(["<b>Reprise.</b> <font face='DVM'>run_all.sh</font> saute ce qui est fini (fichier "
   "<font face='DVM'>configs/*.json</font> ou <font face='DVM'>results/*.csv</font> présent). Un run coupé "
   "reprend depuis son <font face='DVM'>_last.pt</font>. On peut donc relancer la même commande sans risque.",
   "<b>Durée.</b> Une estimation faite plus tôt donnait environ 4 h 30 par pré-entraînement de 200 epochs et "
   "environ 22 h pour tout le projet. Cela dépend beaucoup du GPU : à mesurer sur la première epoch "
   "(colonne <font face='DVM'>seconds</font> de <font face='DVM'>logs/pretrain_s0.csv</font>).",
   "<b>Test rapide.</b> <font face='DVM'>--subset 2000 --epochs 1</font> sur pretrain.py et finetune.py vérifie "
   "toute la chaîne en quelques minutes.",
   "<b>Pas dans git.</b> <font face='DVM'>data/</font>, <font face='DVM'>checkpoints/</font>, "
   "<font face='DVM'>logs/</font>, <font face='DVM'>*.pt</font> sont ignorés (trop lourds). Les CSV de "
   "<font face='DVM'>results/</font> et les <font face='DVM'>.npz</font> de <font face='DVM'>spectres/</font> "
   "sont légers : il faudra les commiter pour que tout le groupe puisse analyser sans GPU."])

# =====================================================================================================
H1("11. Ce qui reste à faire")
fig("10_roadmap.png", "Figure 8. Feuille de route après l'écriture du code.")
P("11.1 Construire et vérifier results.csv", "h2")
code("""import glob, pandas as pd
results = pd.concat([pd.read_csv(f) for f in sorted(glob.glob("results/M*_s*.csv"))],
                    ignore_index=True)
results.to_csv("results/results.csv", index=False)
assert len(results) == 12 * 105""")
P("Vérifications avant toute analyse (10 minutes qui évitent de mauvaises surprises) :")
B(["105 lignes par (modèle, seed), aucune accuracy manquante, toutes dans [0, 1] ;",
   "accuracy propre de M0 autour de 94-95 % (ResNet-18 sur CIFAR-10). Si c'est beaucoup moins, le "
   "pré-entraînement a un problème ;",
   "M4 : accuracy propre plus basse (quelques points de moins, c'est normal) mais PGD à 8/255 nettement "
   "au-dessus de 0 (typiquement 35-50 %). M0 devrait être proche de 0 % sous PGD à 8/255 ;",
   "pour chaque modèle, l'accuracy décroît avec la sévérité et avec ε, et PGD fait au moins aussi mal que FGSM. "
   "Sinon, suspecter un <i>gradient masking</i> (le modèle « cache » son gradient sans être vraiment robuste) ;",
   "les deux seeds donnent des chiffres proches (quelques dixièmes de point en propre). Un grand écart signale "
   "un problème d'entraînement."])
P("11.2 Les mesures à calculer", "h2")
table([["Mesure", "Formule", "Ce qu'elle dit"],
       ["accuracy", "acc(M, test)", "niveau brut"],
       ["chute (robustesse)", "acc(M, test) − acc(M, clean)", "combien le modèle perd à cause de la perturbation"],
       ["gain", "acc(M, test) − acc(M0, test)", "effet de l'augmentation par rapport au témoin (transfert si &gt; 0, "
        "compromis si &lt; 0)"],
       ["chute relative", "acc(M, test) / acc(M, clean)", "compare des modèles d'accuracy propre différente"],
       ["mCE", "Σ erreurs(M) / Σ erreurs(M0) sur les sévérités, moyenné sur les corruptions",
        "la mesure standard de CIFAR-10-C (Hendrycks &amp; Dietterich), M0 comme référence"]],
      [0.2, 0.4, 0.4])
P("Pour la plupart des tableaux, on moyenne sur les deux seeds et les sévérités. L'écart entre seeds sert de barre "
  "d'erreur. Pour les attaques, il vaut mieux montrer chaque ε séparément : la moyenne de 1/255 et 8/255 a peu de "
  "sens.")
P("11.3 Les analyses prévues", "h2")
P("<b>(a) Matrice « entraîné pour × testé sur ».</b> Lignes : M0 à M5. Colonnes : les familles (ou les 23 "
  "perturbations pour la version détaillée). Case : le gain par rapport à M0. C'est la figure centrale du projet. "
  "La diagonale (perturbations « vues ») doit être positive. Tout l'intérêt est hors diagonale : "
  "bleu = transfert, rouge = compromis.")
fig("07_mock_matrix.png", "Figure 9 (DONNÉES FICTIVES). Forme attendue de la matrice si l'hypothèse "
    "fréquentielle est vraie : M1 et M4 gagnent sur les hautes fréquences et perdent sur « low ». M3 et M5 font "
    "l'inverse.", width=0.8)
P("<b>(b) Courbes accuracy / sévérité.</b> Pour quelques corruptions clés (gaussian_noise, defocus_blur, fog, "
  "contrast, pgd), une courbe par modèle. On voit si un avantage grandit avec la sévérité ou s'il n'existe qu'aux "
  "faibles sévérités.")
fig("09_mock_severity.png", "Figure 10 (DONNÉES FICTIVES). Exemple de courbes accuracy / sévérité.", width=0.62)
P("<b>(c) Corrélations, clustering et ACP des perturbations.</b> On décrit chaque test (perturbation × sévérité) "
  "par le vecteur de ses 12 accuracies (6 modèles × 2 seeds). Deux tests corrélés sont « résistés » par les mêmes "
  "modèles. Ensuite : matrice de corrélation, clustering hiérarchique (dendrogramme) et ACP en 2D. La question "
  "est de savoir si les groupes trouvés <i>sans</i> regarder les familles retrouvent les familles "
  "fréquentielles. Le notebook <font face='DVM'>02_pipeline</font> contient déjà le code de la corrélation et de "
  "l'ACP.")
fig("08_mock_pca.png", "Figure 11 (DONNÉES FICTIVES). À gauche, ACP des tests : si PC1 sépare high et low, "
    "l'hypothèse fréquentielle est soutenue. À droite, robustesse effective sur CIFAR-10.1 (section 12).")
P("<b>(d) Spectres et résultats ensemble.</b> On relie le spectre d'une perturbation (son hf, depuis "
  "<font face='DVM'>corruptions.npz</font>) au gain qu'elle offre à chaque modèle. Par exemple, un nuage de "
  "points avec hf de la corruption en abscisse et gain de M1 en ordonnée, une couleur par modèle. Si M1 et M4 "
  "gagnent d'autant plus que hf est grand, et M3/M5 l'inverse, c'est l'argument le plus direct pour "
  "l'hypothèse. On compare aussi le spectre des attaques PGD d'un modèle à l'autre (fichiers "
  "<font face='DVM'>spectres/M?_s?.npz</font>, figure de la carte 2D dans <font face='DVM'>02_pipeline</font>).")

# =====================================================================================================
H1("12. Pistes d'interprétation")
P("Pour chaque piste : ce qu'on s'attend à voir si elle est vraie, et comment la tester avec "
  "<font face='DVM'>results.csv</font>. L'idée est d'écrire l'interprétation comme une suite d'hypothèses "
  "confirmées ou réfutées, pas comme une description de tableaux.")
table([["Piste", "Si c'est vrai, on verra…", "Test concret"],
       ["H1. Transfert intra-famille", "M1 gagne aussi sur shot, impulse et speckle noise. M2 gagne sur "
        "defocus, motion et zoom blur.", "gain moyen de Mk sur les corruptions de sa famille non vues "
        "(seen_in_training = 0)"],
       ["H2. Compromis hautes / basses fréquences (Yin et al.)", "M1 et M4 perdent sur fog et contrast, M3 et "
        "M5 perdent (ou ne gagnent pas) sur les bruits.", "signe des cases hors diagonale de la matrice ; "
        "nuage hf / gain"],
       ["H3. Lien adversarial ↔ bruit", "M4 gagne beaucoup sur les bruits. M1 gagne un peu contre FGSM et PGD "
        "aux petits ε.", "ligne M4 colonne high_add ; ligne M1 colonne adversarial à ε = 1 et 2/255"],
       ["H4. L'accuracy propre explique-t-elle tout ?", "Les modèles meilleurs en propre sont meilleurs partout "
        "(« accuracy on the line », Miller et al., 2021).", "régresser acc(test) sur acc(clean) entre modèles ; "
        "corrélations partielles à accuracy propre fixée"],
       ["H5. Robustesse effective sur CIFAR-10.1", "Aucune augmentation ne sort de la droite acc(10.1) / "
        "acc(clean) (Taori et al., 2020).", "nuage 12 points (figure 11 à droite) ; distance à la droite"],
       ["H6. La sévérité change le classement", "Un modèle meilleur aux faibles sévérités peut être dépassé aux "
        "fortes.", "courbes accuracy / sévérité ; rang des modèles par sévérité"],
       ["H7. Le spectre des attaques dépend du modèle", "Les attaques PGD sur M4 ont un hf plus faible : il faut "
        "passer par les basses fréquences pour le tromper.", "hf de pgd_eps8 pour M0…M5, dans spectres/M?_s?.npz"]],
      [0.22, 0.42, 0.36])
P("Les pièges à garder en tête", "h2")
B(["<b>Seulement deux seeds.</b> Un écart de 0,5 point entre deux modèles n'est pas une conclusion. On donnera "
   "toujours l'écart entre seeds, et on ne parlera de transfert ou de compromis que s'il dépasse nettement cet "
   "écart.",
   "<b>Taille des jeux de test.</b> L'erreur d'échantillonnage d'une accuracy p sur n images vaut environ "
   "√(p(1−p)/n). Cela donne environ ±0,5 point sur CIFAR-10-C (10 000 images), ±1 point sur CIFAR-10.1 "
   "(2 000) et jusqu'à ±1,6 point sur les attaques (1 000 images).",
   "<b>Critères de sélection différents.</b> Le best.pt de M4 est choisi sur la robustesse PGD, celui de M0 sur "
   "l'accuracy propre. Une partie de l'écart d'accuracy propre vient de ce choix.",
   "<b>Gradient masking.</b> Si un modèle semble robuste à PGD mais pas à FGSM, ou si l'accuracy ne baisse "
   "pas quand ε monte, c'est probablement l'attaque qui échoue, pas le modèle qui est robuste.",
   "<b>Familles a priori.</b> Les familles du code sont une hypothèse. Si les spectres de "
   "<font face='DVM'>corruptions.npz</font> classent une corruption autrement (JPEG, pixelate, elastic…), on "
   "suit les spectres et on le dit.",
   "<b>Corrélation ≠ cause.</b> Deux perturbations corrélées sur 12 modèles peuvent l'être seulement parce "
   "qu'un modèle (M4) est très différent des autres. Il faut vérifier que la corrélation tient sans M4."])

# =====================================================================================================
H1("13. Idées pour aller plus loin")
P("Une fois l'analyse principale faite, voici des extensions classées par rapport intérêt / effort. Aucune "
  "n'est obligatoire.")
table([["Idée", "Ce que ça apporte", "Effort"],
       ["Fourier heat map (Yin et al., 2019)", "Pour chaque fréquence (u, v), on ajoute à l'image une onde pure "
        "de cette fréquence et on mesure l'erreur. On obtient une carte 32×32 de sensibilité par modèle. C'est "
        "la preuve la plus visuelle de l'hypothèse fréquentielle.", "moyen : une fonction dans src/, ~1 h de "
        "calcul par modèle"],
       ["Autre architecture", "La colonne arch existe déjà. Refaire avec VGG-11, un WideResNet ou un petit ViT "
        "dirait si les conclusions sont propres à ResNet-18.", "élevé (recalcul complet)"],
       ["Combinaisons d'augmentations", "M1 + M5 (bruit + brouillard) : peut-on éviter le compromis "
        "hautes / basses fréquences ? Comparer à AugMix (Hendrycks et al., 2020).", "moyen : 1 fine-tuning de "
        "plus par combinaison"],
       ["Attaque plus forte ou autre norme", "AutoAttack (Croce &amp; Hein, 2020) pour confirmer M4. PGD en "
        "norme L2, qui produit des perturbations plus basses fréquences.", "faible à moyen"],
       ["Attaques filtrées", "PGD contraint aux basses fréquences seulement : M3/M5 y résistent-ils mieux "
        "que M4 ?", "moyen"],
       ["Seeds supplémentaires", "3e seed pour des barres d'erreur plus sérieuses", "élevé en calcul, nul en code"],
       ["Calibration", "Les modèles robustes sont-ils mieux calibrés sous perturbation (ECE) ?",
        "faible : les logits suffisent"]],
      [0.24, 0.54, 0.22])

P("14. Organisation et rendus", "h1")
P("Rendus attendus : dépôt GitHub propre, notebook d'analyse, README, executive summary. Proposition de "
  "répartition, à ajuster ensemble :")
table([["Bloc", "Contenu", "Qui"],
       ["Calcul", "Lancer run_all.sh au labo, surveiller, commiter results/*.csv et spectres/*.npz", "à décider"],
       ["Tableaux et matrice", "results.csv, vérifications, chute / gain / mCE, matrice, courbes de sévérité",
        "à décider"],
       ["Structure des robustesses", "Corrélations, clustering, ACP, robustesse effective (H4, H5)", "à décider"],
       ["Spectres", "Spectres des corruptions et des attaques, nuage hf / gain (H2, H7)", "à décider"],
       ["Interprétation et rendus", "Hypothèses H1 à H7, executive summary, README final", "ensemble"]],
      [0.22, 0.58, 0.2])
P("Un bon executive summary tient en une page : la question, l'expérience en trois phrases, la matrice "
  "« entraîné pour × testé sur », trois conclusions chiffrées (avec l'écart entre seeds) et une limite "
  "assumée.")

# =====================================================================================================
P("Annexe A : arborescence du dépôt", "h2")
code("""HDDL-MA-13/
├── README.md               organisation et ordre d'exécution
├── requirements.txt        torch, torchvision, numpy, pandas, matplotlib, scikit-learn, jupyter
├── run_all.sh              tout le pipeline, 2 seeds, avec reprise
├── pretrain.py  finetune.py  evaluate.py  spectra_corruptions.py
├── src/                    data, models, augmentations, attacks, train, spectra
├── notebooks/              00_check_data, 01_lr_search, 02_pipeline
├── splits/val_idx.npy      les 5 000 indices de validation (fixés)
├── spectres/               augmentations.npz (+ corruptions.npz, M?_s?.npz après calcul)
├── results/                aug_grid.png (+ M?_s?.csv, results.csv après calcul)
└── docs/                   ce document, ses figures et leurs scripts""")
P("Annexe B : glossaire", "h2")
table([["Terme", "Définition"],
       ["epoch", "un passage complet sur les 45 000 images d'entraînement"],
       ["best.pt / last.pt", "poids de la meilleure epoch de validation / état complet de la dernière epoch"],
       ["sévérité", "intensité d'une corruption (1 à 5) ou niveau d'ε d'une attaque (1 à 4)"],
       ["ε (epsilon)", "écart maximal autorisé par pixel pour une attaque, en unités de [0, 1]"],
       ["white-box", "l'attaque connaît le modèle et utilise son gradient"],
       ["transfert / compromis", "gain / perte sur une perturbation <i>non vue</i>, par rapport à M0"],
       ["hf", "part de l'énergie d'une perturbation au-delà du rayon 8 du spectre (0,80 = bruit blanc)"],
       ["mCE", "mean Corruption Error : erreur sur CIFAR-10-C normalisée par celle de M0"],
       ["gradient masking", "fausse robustesse : le gradient est inutilisable mais le modèle reste fragile"]],
      [0.25, 0.75])
P("Annexe C : références", "h2")
for ref in [
        "He, Zhang, Ren, Sun (2016). Deep Residual Learning for Image Recognition. CVPR.",
        "Goodfellow, Shlens, Szegedy (2015). Explaining and Harnessing Adversarial Examples. ICLR.",
        "Madry, Makelov, Schmidt, Tsipras, Vladu (2018). Towards Deep Learning Models Resistant to Adversarial "
        "Attacks. ICLR.",
        "Hendrycks, Dietterich (2019). Benchmarking Neural Network Robustness to Common Corruptions and "
        "Perturbations. ICLR.",
        "Recht, Roelofs, Schmidt, Shankar (2019). Do ImageNet Classifiers Generalize to ImageNet? ICML "
        "(CIFAR-10.1).",
        "Yin, Gontijo Lopes, Shlens, Cubuk, Gilmer (2019). A Fourier Perspective on Model Robustness in "
        "Computer Vision. NeurIPS.",
        "Hendrycks, Mu, Cubuk, Zoph, Gilmer, Lakshminarayanan (2020). AugMix. ICLR.",
        "Taori, Dave, Shankar, Carlini, Recht, Schmidt (2020). Measuring Robustness to Natural Distribution "
        "Shifts in Image Classification. NeurIPS.",
        "Croce, Hein (2020). Reliable Evaluation of Adversarial Robustness with an Ensemble of Diverse "
        "Parameter-free Attacks. ICML (AutoAttack).",
        "Miller, Taori, Raghunathan, Sagawa, Koh, Shankar, Liang, Carmon, Schmidt (2021). Accuracy on the Line. "
        "ICML."]:
    story.append(Paragraph(ref, S["bullet"], bulletText="–"))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    if doc.page > 1:
        canvas.drawString(2 * cm, 1.2 * cm, "HDDL groupe 13 · Robustesses : sont-elles liées ? · le pipeline expliqué")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                        bottomMargin=1.8 * cm, title="Robustesses : sont-elles liées ? Le pipeline expliqué",
                        author="Groupe 13 HDDL")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("écrit :", OUT)
