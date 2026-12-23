# Contrôler ses LED avec les doigts de sa main 💗

Hello ! Voici les codes et le matériel que j'ai utilisés pour réaliser ce petit projet électronique avec Arduino et Python.

# Le matériel

- 1 Arduino Nano
- 5 LED
- 5 résistances de 330 Ω
- 1 breadboard
- Des câbles Dupont
- Un ordinateur avec une webcam
- Un câble USB de données

Vous trouverez le schéma de câblage dans le fichier *Montage*, disponible dans ce dépôt.

# Le code Arduino

Il suffit d'ouvrir le fichier Arduino dans l'IDE Arduino, de sélectionner votre carte ainsi que le bon port COM, puis de téléverser le programme.

# Le code Python

Pour ce projet, j'ai utilisé Python 3.12 et les bibliothèques OpenCV, MediaPipe, NumPy et PySerial.

Pour les installer, vous pouvez utiliser cette commande dans votre terminal :

`py -3.12 -m pip install opencv-python mediapipe numpy pyserial`

Pensez également à télécharger le modèle [Hand Landmarker de MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) et à placer le fichier `hand_landmarker.task` dans le même dossier que le code Python.

N'oubliez pas de modifier le port COM dans le code pour qu'il corresponde à celui de votre Arduino !

Vous pouvez ensuite lancer le programme avec :

`python3 led_control.py`

# Comment ça fonctionne ?

OpenCV récupère les images de la webcam et MediaPipe permet de détecter les 21 points de la main. Le programme Python utilise ensuite ces points pour déterminer si chaque doigt est tendu ou replié.

On associe un 1 à un doigt tendu et un 0 à un doigt replié, puis on envoie ces données à l'Arduino pour contrôler les LED !

J'espère que ce petit projet vous plaira ! N'hésitez pas à me partager vos réalisations si vous essayez de le reproduire. 🫶🏽

Jessi Lab ♡