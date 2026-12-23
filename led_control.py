# Controle de cinq LED avec les doigts de la main - Jessi Lab
# Installation : python -m pip install opencv-python mediapipe numpy pyserial
# Telecharger le modele Hand Landmarker (.task) depuis :
# https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker
# Le renommer hand_landmarker.task et le placer a cote de ce script.
# Televerser le code Arduino, fermer le moniteur serie et adapter PORT.

import cv2              # OpenCV : capture et affichage de la webcam
import mediapipe as mp  # MediaPipe : detection des 21 points de la main
import numpy as np      # NumPy : calcul des distances et des angles
import serial           # PySerial : communication USB avec l'Arduino
import time             # Mesure du temps et gestion des delais

from collections import deque  # Historique des dernieres detections
from pathlib import Path       # Recherche du fichier du modele


# Configuration

PORT = "COM4"       # Port de l'Arduino : a verifier dans l'IDE Arduino
BAUD = 115200       # Meme debit que dans le programme Arduino
CAMERA_INDEX = 0    # Index de la webcam (0 = premiere camera)

ZOOM = 1.4         # Facteur de zoom numerique

MODEL = Path(__file__).with_name(
    "hand_landmarker.task"
)

SEND_INTERVAL = 0.1  # Envoi d'un etat toutes les 0,1 s
LOST_TIMEOUT = 0.2   # Eteint les LED apres 0,2 s sans main detectee
FILTER_FRAMES = 3   # Nombre d'images utilisees pour stabiliser la detection

# Paires de points MediaPipe a relier pour dessiner le squelette.
CONNEXIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


# Calcul des angles
# Angle entre deux segments partageant le point b, en degres.

def angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)

    # Vecteurs des deux segments qui forment l'articulation.
    u = a - b
    v = c - b

    norme = (
        np.linalg.norm(u)
        * np.linalg.norm(v)
    )

    # Evite une division par zero si les points sont confondus.
    if norme < 1e-8:
        return 0.0

    cosinus = np.dot(u, v) / norme
    cosinus = np.clip(cosinus, -1.0, 1.0)

    return np.degrees(
        np.arccos(cosinus)
    )


# Detection des cinq doigts

def detecter_doigts(landmarks):
    """
    Retour :
    [pouce, index, majeur,
     annulaire, auriculaire]

    1 = doigt tendu
    0 = doigt replie
    """

    # Coordonnees 3D des 21 points detectes par MediaPipe.
    p = np.array([
        [point.x, point.y, point.z]
        for point in landmarks
    ])

    def distance(a, b):
        return np.linalg.norm(p[a] - p[b])

    doigts = []

    # Pouce : distance a la base de l'index et angle de l'articulation.
    pouce = (
        distance(4, 5)
        > distance(3, 5) * 1.15
        and angle(
            p[2], p[3], p[4]
        ) > 145
    )

    doigts.append(int(pouce))

    # Autres doigts : base, articulation centrale, articulation distale,
    # extremite de chaque doigt (MCP, PIP, DIP, TIP).
    articulations = [
        (5, 6, 7, 8),
        (9, 10, 11, 12),
        (13, 14, 15, 16),
        (17, 18, 19, 20)
    ]

    for mcp, pip, dip, tip in articulations:

        # Un doigt est considere tendu si sa pointe est suffisamment
        # eloignee du poignet et si son articulation est presque droite.
        tendu = (
            distance(tip, 0)
            > distance(pip, 0) * 1.15
            and angle(
                p[mcp], p[pip], p[dip]
            ) > 145
        )

        doigts.append(int(tendu))

    return doigts


# Affichage du squelette

def afficher_main(image, landmarks):

    # Conversion des coordonnees normalisees en pixels de l'image.
    hauteur, largeur = image.shape[:2]

    points = [
        (
            int(p.x * largeur),
            int(p.y * hauteur)
        )
        for p in landmarks
    ]

    # Lignes vertes
    for a, b in CONNEXIONS:
        cv2.line(
            image,
            points[a],
            points[b],
            (0, 255, 0),
            2
        )

    # Points blancs
    for x, y in points:
        cv2.circle(
            image,
            (x, y),
            4,
            (255, 255, 255),
            -1
        )


# Zoom numerique

def appliquer_zoom(image, zoom):

    if zoom <= 1.0:
        return image

    h, w = image.shape[:2]

    # Recadre au centre puis redimensionne a la taille originale.
    nouveau_w = int(w / zoom)
    nouveau_h = int(h / zoom)

    x1 = (w - nouveau_w) // 2
    y1 = (h - nouveau_h) // 2

    image = image[
        y1:y1 + nouveau_h,
        x1:x1 + nouveau_w
    ]

    return cv2.resize(
        image,
        (w, h),
        interpolation=cv2.INTER_LINEAR
    )


# Programme principal

def main():

    if not MODEL.is_file():
        print(
            "Modele MediaPipe introuvable :",
            MODEL
        )
        return

    arduino = None
    camera = None

    try:

        # Connexion Arduino

        try:
            arduino = serial.Serial(
                PORT,
                BAUD,
                timeout=1,
                write_timeout=1
            )

            # Le Nano peut redemarrer a l'ouverture du port serie.
            time.sleep(2)

            print(
                "Arduino connecte sur",
                PORT
            )

        except (
            serial.SerialException,
            OSError
        ) as erreur:

            print(
                "Connexion Arduino impossible :",
                erreur
            )

            print(
                "Mode webcam uniquement."
            )

        # OpenCV : ouverture de la webcam (Windows, DirectShow)

        camera = cv2.VideoCapture(
            CAMERA_INDEX,
            cv2.CAP_DSHOW
        )

        if not camera.isOpened():
            print("Webcam introuvable.")
            return

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            640
        )

        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            480
        )

        # MediaPipe : chargement du modele de detection de la main

        BaseOptions = mp.tasks.BaseOptions
        Vision = mp.tasks.vision

        # Mode video : une seule main et seuils de confiance.
        options = Vision.HandLandmarkerOptions(
            base_options=BaseOptions(
                model_asset_path=str(MODEL)
            ),
            running_mode=Vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.6,
            min_tracking_confidence=0.5
        )

        # Conserve les trois dernieres detections pour limiter le scintillement.
        historique = deque(
            maxlen=FILTER_FRAMES
        )

        # Ordre : pouce, index, majeur, annulaire, auriculaire.
        # Arduino : D2 rouge, D3 jaune, D4 verte, D5 bleue, D6 violette.
        etats = [0, 0, 0, 0, 0]

        debut = time.monotonic()
        dernier_timestamp = -1
        dernier_envoi = 0
        derniere_main = time.monotonic()

        with Vision.HandLandmarker.create_from_options(
            options
        ) as detecteur:

            while True:

                # Capture image

                ok, image = camera.read()

                if not ok:
                    print(
                        "Erreur lecture webcam."
                    )
                    break

                # Effet miroir
                image = cv2.flip(image, 1)

                # Zoom x1.4
                image = appliquer_zoom(
                    image,
                    ZOOM
                )

                # OpenCV utilise BGR ; MediaPipe attend une image RGB.

                rgb = cv2.cvtColor(
                    image,
                    cv2.COLOR_BGR2RGB
                )

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=np.ascontiguousarray(rgb)
                )

                # Horodatage en millisecondes, strictement croissant pour MediaPipe.

                timestamp = int(
                    (
                        time.monotonic()
                        - debut
                    ) * 1000
                )

                timestamp = max(
                    timestamp,
                    dernier_timestamp + 1
                )

                dernier_timestamp = timestamp

                # MediaPipe analyse l'image et renvoie les points de la main.

                resultat = (
                    detecteur.detect_for_video(
                        mp_image,
                        timestamp
                    )
                )

                maintenant = time.monotonic()

                # Detection des doigts

                if (
                    resultat.hand_landmarks
                    and resultat.hand_world_landmarks
                ):

                    # Points 2D pour l'affichage du squelette.
                    main_2d = (
                        resultat.hand_landmarks[0]
                    )

                    # Points 3D pour calculer les angles et distances des doigts.
                    main_3d = (
                        resultat.hand_world_landmarks[0]
                    )

                    doigts = detecter_doigts(
                        main_3d
                    )

                    historique.append(doigts)

                    # Un doigt est valide s'il est tendu sur au moins 2 des 3 images.
                    if len(historique) == FILTER_FRAMES:

                        etats = [
                            int(
                                sum(
                                    valeurs[i]
                                    for valeurs
                                    in historique
                                ) >= 2
                            )
                            for i in range(5)
                        ]

                    derniere_main = maintenant

                    afficher_main(
                        image,
                        main_2d
                    )

                # Si la main disparait, remet les cinq etats a zero.

                elif (
                    maintenant - derniere_main
                    > LOST_TIMEOUT
                ):

                    etats = [0, 0, 0, 0, 0]
                    historique.clear()

                # Transforme les 5 etats en texte : par exemple 10100.
                # 1 = LED allumee, 0 = LED eteinte ; chaque message finit par \n.

                if (
                    maintenant - dernier_envoi
                    >= SEND_INTERVAL
                ):

                    message = (
                        "".join(
                            map(str, etats)
                        )
                        + "\n"
                    )

                    if arduino is not None:

                        try:
                            arduino.write(
                                message.encode(
                                    "ascii"
                                )
                            )

                        except (
                            serial.SerialException,
                            serial.SerialTimeoutException,
                            OSError
                        ) as erreur:

                            print(
                                "Erreur serie :",
                                erreur
                            )

                            arduino.close()
                            arduino = None

                    dernier_envoi = maintenant

                # OpenCV : affichage de la webcam et du squelette.

                cv2.imshow(
                    "Hand Tracking - Jessi Lab",
                    image
                )

                # Quitter avec Q
                if (
                    cv2.waitKey(1)
                    & 0xFF
                ) == ord("q"):
                    break

    finally:

        # A la fermeture, eteint les LED, libere le port et la webcam.

        if (
            arduino is not None
            and arduino.is_open
        ):

            try:
                arduino.write(
                    b"00000\n"
                )
                arduino.flush()

            except (
                serial.SerialException,
                serial.SerialTimeoutException,
                OSError
            ):
                pass

            arduino.close()

        if camera is not None:
            camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()