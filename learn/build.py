#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Builds QNative Learn (learn.qnative.site) from learn/src into learn/site. Standard library only.

    python3 learn/build.py            # writes learn/site
    cd learn/site && python3 -m http.server 8000

The book follows the QNative Excel textbooks (QNative-book-1..8), goes further on both ends (from the history of
quantum mechanics to quantum field theory) and adds questions with a score, games and runs on IBM Quantum.

A page is learn/src/pages/<name>.html: a first line `title: ...`, a second line `lead: ...`, then HTML.
In the HTML, [[1 0; 0 1]] is a matrix, (( a; b )) a column vector, {{fig:name|caption}} the picture
learn/src/figures/name.svg, and a <div class="quiz"> block a question (see README.md).
A chapter listed in MODULES whose file does not exist yet is shown in the menu as coming, without a link.

Ukrainian: learn/src/uk/pages/<name>.html has the same format and is built into learn/site/uk with
learn/src/uk/template.html. Every page of the English book needs its Ukrainian file, with the same question ids
(the score is shared between the languages). A chapter that is word for word the edu lesson is copied from
edu/src/uk/pages. Menu titles in Ukrainian are UK_TITLES below; the Excel textbooks stay in English.
German works the same way: learn/src/de/pages, learn/src/de/template.html, DE_TITLES.
"""
import base64
import html
import json
import re
import sys
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "edu"))
from langmenu import langmenu  # noqa: E402
from bidi import ltr_formulas  # noqa: E402

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "src", HERE / "site"
SITE_URL = "https://learn.qnative.site"
BOOKS = "https://edu.qnative.site/downloads"      # the Excel textbooks, QNative-book-<n>-<slug>.xlsx

# (number, title, Excel textbook or None, [(page, chapter title)]) in reading order
MODULES = [
    (0, "History of quantum mechanics", None, [
        ("h-1900", "Physics in 1900"),
        ("h-planck", "Planck and the quantum of action"),
        ("h-einstein", "Einstein and the light quantum"),
        ("h-bohr", "Bohr's atom"),
        ("h-de-broglie", "Matter waves"),
        ("h-1925", "Matrices and waves: 1925 and 1926"),
        ("h-copenhagen", "Uncertainty, Born's rule and Solvay 1927"),
        ("h-dirac", "Dirac: relativity, spin and antimatter"),
        ("h-epr-bell", "EPR, Bell and the experiments"),
        ("h-computing", "From Feynman to quantum computers"),
    ]),
    (1, "Linear algebra", "QNative-book-1-linear-algebra.xlsx", [
        ("complex-numbers", "Complex numbers"), ("vectors", "Vectors and kets"), ("inner-product", "Inner products and bases"),
        ("matrices", "Matrices and operators"), ("eigenvalues", "Eigenvalues"), ("unitary-hermitian", "Unitary and Hermitian matrices"),
        ("tensor-product", "Tensor products"),
    ]),
    (2, "Quantum physics", "QNative-book-2-quantum-physics.xlsx", [
        ("experiments", "The experiments"), ("postulates", "The postulates"), ("superposition", "Superposition"),
        ("measurement", "Measurement"), ("uncertainty", "Uncertainty"), ("evolution", "Time evolution"),
        ("spin", "Spin"), ("no-cloning", "No-cloning"),
    ]),
    (3, "The quantum computer", "QNative-book-3-quantum-computer.xlsx", [
        ("qubit", "The qubit"), ("bloch-sphere", "The Bloch sphere"), ("quantum-computer", "Types of quantum computers"),
        ("hardware", "Hardware today"), ("noise", "Noise"),
    ]),
    (4, "Circuits and gates", "QNative-book-4-circuits.xlsx", [
        ("gates", "Single-qubit gates"), ("entanglement", "Entanglement"), ("multi-qubit-gates", "Multi-qubit gates"),
        ("universality", "Universal gate sets"), ("compiling", "Compiling for a device"),
    ]),
    (5, "Example circuits", "QNative-book-5-example-circuits.xlsx", [
        ("bell", "Bell states"), ("ghz", "GHZ states"), ("teleportation", "Teleportation"),
        ("superdense-coding", "Superdense coding"), ("random-numbers", "Random numbers"), ("chsh", "The CHSH test"),
    ]),
    (6, "Algorithms", "QNative-book-6-algorithms.xlsx", [
        ("deutsch-jozsa", "Deutsch-Jozsa"), ("bernstein-vazirani", "Bernstein-Vazirani"), ("grover", "Grover search"),
        ("fourier", "The quantum Fourier transform"), ("phase-estimation", "Phase estimation"), ("shor", "Shor's algorithm"),
        ("vqe", "VQE"), ("qaoa", "QAOA"),
    ]),
    (7, "Quantum chemistry", "QNative-book-7-chemistry.xlsx", [
        ("molecular-hamiltonian", "The molecular Hamiltonian"), ("hartree-fock", "Hartree-Fock"),
        ("fermion-mappings", "Fermions on qubits"), ("uccsd", "UCCSD"), ("active-space", "Active spaces"),
        ("molecules", "Molecules step by step"),
    ]),
    (8, "Measurement-based and topological", "QNative-book-8-mbqc-topological.xlsx", [
        ("stabilizers", "Stabilizers"), ("mbqc", "Measurement-based computing"), ("surface-code", "The surface code"),
        ("topological-qubits", "Topological qubits"),
    ]),
    (9, "Quantum information", None, [
        ("density-matrix", "Density matrices"), ("channels", "Quantum channels"), ("entropy", "Entropy and information"),
        ("error-correction", "Error-correcting codes"), ("fault-tolerance", "Fault tolerance"),
    ]),
    (10, "From many particles to quantum fields", None, [
        ("oscillator", "The harmonic oscillator"), ("second-quantization", "Second quantization"),
        ("fock-space", "Fock space"), ("lattice-models", "Lattice models: Ising, Heisenberg, Hubbard"),
        ("free-field", "The free scalar field"), ("lattice-gauge", "Gauge fields on a lattice"),
        ("schwinger", "The Schwinger model on qubits"), ("qft-outlook", "Where quantum field theory goes next"),
    ]),
]
GAMES = [("games", "All games"), ("game-teleport", "Teleport"), ("game-die", "Quantum die"), ("game-chsh", "Beat the classical limit")]
TOOLS = [("progress", "My progress"), ("ibm", "Run on IBM Quantum")]
BASIQ = [("basiq-language", "What BASIQ is"), ("bq-first", "1. Your first program"), ("bq-variables", "2. Variables and questions"),
         ("bq-decisions", "3. Decisions with IF"), ("bq-loops", "4. Loops and chance"), ("bq-qubit", "5. The qubit"),
         ("bq-superposition", "6. Superposition and RUN"), ("bq-angles", "7. Angles and phases"),
         ("bq-entanglement", "8. Entanglement"), ("bq-algorithms", "9. A game and a search"),
         ("bq-teleport", "10. Teleportation"), ("bq-ibm", "11. On a real quantum computer"),
         ("bq-reference", "BASIQ reference")]
EXTRA = ["privacy"]                                  # outside menu and pager

# Ukrainian titles of the modules and of every entry of the menu, planned chapters included
UK_MODULES = {0: "Історія квантової механіки", 1: "Лінійна алгебра", 2: "Квантова фізика", 3: "Квантовий комп’ютер",
              4: "Схеми та гейти", 5: "Приклади схем", 6: "Алгоритми", 7: "Квантова хімія",
              8: "Обчислення на основі вимірювань і топологічні", 9: "Квантова інформація",
              10: "Від багатьох частинок до квантових полів"}
UK_SECTIONS = {"Start": "Початок", "Games": "Ігри", "BASIQ: program in quantum BASIC": "BASIQ: програмування квантовим BASIC"}
UK_TITLES = {
    "index": "Ласкаво просимо", "progress": "Мій прогрес", "ibm": "Запуск на IBM Quantum",
    "games": "Усі ігри", "game-teleport": "Телепорт", "game-die": "Квантовий кубик", "game-chsh": "Побий класичну межу",
    "basiq-language": "Що таке BASIQ", "bq-first": "1. Ваша перша програма", "bq-variables": "2. Змінні та запитання",
    "bq-decisions": "3. Рішення з IF", "bq-loops": "4. Цикли й випадковість", "bq-qubit": "5. Кубіт",
    "bq-superposition": "6. Суперпозиція і RUN", "bq-angles": "7. Кути й фази", "bq-entanglement": "8. Заплутаність",
    "bq-algorithms": "9. Гра і пошук", "bq-teleport": "10. Телепортація",
    "bq-ibm": "11. На справжньому квантовому комп’ютері", "bq-reference": "Довідник BASIQ",
    "h-1900": "Фізика 1900 року", "h-planck": "Планк і квант дії", "h-einstein": "Ейнштейн і квант світла",
    "h-bohr": "Атом Бора", "h-de-broglie": "Хвилі матерії", "h-1925": "Матриці й хвилі: 1925 і 1926",
    "h-copenhagen": "Невизначеність, правило Борна і Сольвей 1927", "h-dirac": "Дірак: відносність, спін і антиматерія",
    "h-epr-bell": "ЕПР, Белл і експерименти", "h-computing": "Від Фейнмана до квантових комп’ютерів",
    "complex-numbers": "Комплексні числа", "vectors": "Вектори та кети", "inner-product": "Скалярні добутки й базиси",
    "matrices": "Матриці та оператори", "eigenvalues": "Власні значення", "unitary-hermitian": "Унітарні та ермітові матриці",
    "tensor-product": "Тензорні добутки",
    "experiments": "Експерименти", "postulates": "Постулати", "superposition": "Суперпозиція", "measurement": "Вимірювання",
    "uncertainty": "Невизначеність", "evolution": "Еволюція в часі", "spin": "Спін", "no-cloning": "Заборона клонування",
    "qubit": "Кубіт", "bloch-sphere": "Сфера Блоха", "quantum-computer": "Типи квантових комп’ютерів",
    "hardware": "Обладнання сьогодні", "noise": "Шум",
    "gates": "Однокубітні гейти", "entanglement": "Заплутаність", "multi-qubit-gates": "Багатокубітні гейти",
    "universality": "Універсальні набори гейтів", "compiling": "Компіляція для пристрою",
    "bell": "Стани Белла", "ghz": "Стани GHZ", "teleportation": "Телепортація", "superdense-coding": "Надщільне кодування",
    "random-numbers": "Випадкові числа", "chsh": "Тест CHSH",
    "deutsch-jozsa": "Дойча — Йожі", "bernstein-vazirani": "Бернштейна — Вазірані", "grover": "Пошук Гровера",
    "fourier": "Квантове перетворення Фур’є", "phase-estimation": "Оцінювання фази", "shor": "Алгоритм Шора",
    "vqe": "VQE", "qaoa": "QAOA",
    "molecular-hamiltonian": "Молекулярний гамільтоніан", "hartree-fock": "Гартрі — Фок",
    "fermion-mappings": "Ферміони на кубітах", "uccsd": "UCCSD", "active-space": "Активні простори",
    "molecules": "Молекули крок за кроком",
    "stabilizers": "Стабілізатори", "mbqc": "Обчислення на основі вимірювань", "surface-code": "Поверхневий код",
    "topological-qubits": "Топологічні кубіти",
    "density-matrix": "Матриці густини", "channels": "Квантові канали", "entropy": "Ентропія та інформація",
    "error-correction": "Коди виправлення помилок", "fault-tolerance": "Відмовостійкість",
    "oscillator": "Гармонічний осцилятор", "second-quantization": "Вторинне квантування", "fock-space": "Простір Фока",
    "lattice-models": "Ґраткові моделі: Ізінг, Гайзенберг, Габбард", "free-field": "Вільне скалярне поле",
    "lattice-gauge": "Калібрувальні поля на ґратці", "schwinger": "Модель Швінгера на кубітах",
    "qft-outlook": "Куди рухається квантова теорія поля",
}
# German titles, the same way
DE_MODULES = {0: "Geschichte der Quantenmechanik", 1: "Lineare Algebra", 2: "Quantenphysik", 3: "Der Quantencomputer",
              4: "Schaltkreise und Gatter", 5: "Beispielschaltkreise", 6: "Algorithmen", 7: "Quantenchemie",
              8: "Messbasiert und topologisch", 9: "Quanteninformation",
              10: "Von vielen Teilchen zu Quantenfeldern"}
DE_SECTIONS = {"Start": "Start", "Games": "Spiele", "BASIQ: program in quantum BASIC": "BASIQ: Programmieren in Quanten-BASIC"}
DE_TITLES = {
    "index": "Willkommen", "progress": "Mein Fortschritt", "ibm": "Auf IBM Quantum ausführen",
    "games": "Alle Spiele", "game-teleport": "Teleport", "game-die": "Quantenwürfel", "game-chsh": "Schlag die klassische Grenze",
    "basiq-language": "Was BASIQ ist", "bq-first": "1. Dein erstes Programm", "bq-variables": "2. Variablen und Fragen",
    "bq-decisions": "3. Entscheidungen mit IF", "bq-loops": "4. Schleifen und Zufall", "bq-qubit": "5. Das Qubit",
    "bq-superposition": "6. Superposition und RUN", "bq-angles": "7. Winkel und Phasen", "bq-entanglement": "8. Verschränkung",
    "bq-algorithms": "9. Ein Spiel und eine Suche", "bq-teleport": "10. Teleportation",
    "bq-ibm": "11. Auf einem echten Quantencomputer", "bq-reference": "BASIQ-Referenz",
    "h-1900": "Physik im Jahr 1900", "h-planck": "Planck und das Wirkungsquantum", "h-einstein": "Einstein und das Lichtquant",
    "h-bohr": "Das Bohrsche Atom", "h-de-broglie": "Materiewellen", "h-1925": "Matrizen und Wellen: 1925 und 1926",
    "h-copenhagen": "Unschärfe, Bornsche Regel und Solvay 1927", "h-dirac": "Dirac: Relativität, Spin und Antimaterie",
    "h-epr-bell": "EPR, Bell und die Experimente", "h-computing": "Von Feynman zu Quantencomputern",
    "complex-numbers": "Komplexe Zahlen", "vectors": "Vektoren und Kets", "inner-product": "Skalarprodukte und Basen",
    "matrices": "Matrizen und Operatoren", "eigenvalues": "Eigenwerte", "unitary-hermitian": "Unitäre und hermitesche Matrizen",
    "tensor-product": "Tensorprodukte",
    "experiments": "Die Experimente", "postulates": "Die Postulate", "superposition": "Superposition", "measurement": "Messung",
    "uncertainty": "Unschärfe", "evolution": "Zeitentwicklung", "spin": "Spin", "no-cloning": "No-Cloning",
    "qubit": "Das Qubit", "bloch-sphere": "Die Bloch-Kugel", "quantum-computer": "Arten von Quantencomputern",
    "hardware": "Hardware heute", "noise": "Rauschen",
    "gates": "Ein-Qubit-Gatter", "entanglement": "Verschränkung", "multi-qubit-gates": "Mehr-Qubit-Gatter",
    "universality": "Universelle Gattersätze", "compiling": "Kompilieren für ein Gerät",
    "bell": "Bell-Zustände", "ghz": "GHZ-Zustände", "teleportation": "Teleportation", "superdense-coding": "Superdichte Kodierung",
    "random-numbers": "Zufallszahlen", "chsh": "Der CHSH-Test",
    "deutsch-jozsa": "Deutsch-Jozsa", "bernstein-vazirani": "Bernstein-Vazirani", "grover": "Grover-Suche",
    "fourier": "Die Quanten-Fourier-Transformation", "phase-estimation": "Phasenschätzung", "shor": "Der Shor-Algorithmus",
    "vqe": "VQE", "qaoa": "QAOA",
    "molecular-hamiltonian": "Der molekulare Hamiltonoperator", "hartree-fock": "Hartree-Fock",
    "fermion-mappings": "Fermionen auf Qubits", "uccsd": "UCCSD", "active-space": "Aktive Räume",
    "molecules": "Moleküle Schritt für Schritt",
    "stabilizers": "Stabilisatoren", "mbqc": "Messbasiertes Rechnen", "surface-code": "Der Oberflächencode",
    "topological-qubits": "Topologische Qubits",
    "density-matrix": "Dichtematrizen", "channels": "Quantenkanäle", "entropy": "Entropie und Information",
    "error-correction": "Fehlerkorrigierende Codes", "fault-tolerance": "Fehlertoleranz",
    "oscillator": "Der harmonische Oszillator", "second-quantization": "Zweite Quantisierung", "fock-space": "Der Fock-Raum",
    "lattice-models": "Gittermodelle: Ising, Heisenberg, Hubbard", "free-field": "Das freie Skalarfeld",
    "lattice-gauge": "Eichfelder auf dem Gitter", "schwinger": "Das Schwinger-Modell auf Qubits",
    "qft-outlook": "Wohin die Quantenfeldtheorie geht",
}
# French titles, the same way
FR_MODULES = {0: "Histoire de la mécanique quantique", 1: "Algèbre linéaire", 2: "Physique quantique", 3: "L’ordinateur quantique",
              4: "Circuits et portes", 5: "Exemples de circuits", 6: "Algorithmes", 7: "Chimie quantique",
              8: "Calcul par mesures et topologique", 9: "Information quantique",
              10: "Des systèmes à plusieurs particules aux champs quantiques"}
FR_SECTIONS = {"Start": "Début", "Games": "Jeux", "BASIQ: program in quantum BASIC": "BASIQ : programmer en BASIC quantique"}
FR_TITLES = {
    "index": "Bienvenue", "progress": "Ma progression", "ibm": "Exécuter sur IBM Quantum",
    "games": "Tous les jeux", "game-teleport": "Téléportation", "game-die": "Dé quantique", "game-chsh": "Battre la limite classique",
    "basiq-language": "Ce qu’est BASIQ", "bq-first": "1. Votre premier programme", "bq-variables": "2. Variables et questions",
    "bq-decisions": "3. Décider avec IF", "bq-loops": "4. Boucles et hasard", "bq-qubit": "5. Le qubit",
    "bq-superposition": "6. La superposition et RUN", "bq-angles": "7. Angles et phases", "bq-entanglement": "8. L’intrication",
    "bq-algorithms": "9. Un jeu et une recherche", "bq-teleport": "10. La téléportation",
    "bq-ibm": "11. Sur un vrai ordinateur quantique", "bq-reference": "Référence BASIQ",
    "h-1900": "La physique en 1900", "h-planck": "Planck et le quantum d’action", "h-einstein": "Einstein et le quantum de lumière",
    "h-bohr": "L’atome de Bohr", "h-de-broglie": "Les ondes de matière", "h-1925": "Matrices et ondes : 1925 et 1926",
    "h-copenhagen": "L’incertitude, la règle de Born et Solvay 1927", "h-dirac": "Dirac : relativité, spin et antimatière",
    "h-epr-bell": "EPR, Bell et les expériences", "h-computing": "De Feynman aux ordinateurs quantiques",
    "complex-numbers": "Les nombres complexes", "vectors": "Vecteurs et kets", "inner-product": "Produits scalaires et bases",
    "matrices": "Matrices et opérateurs", "eigenvalues": "Valeurs propres", "unitary-hermitian": "Matrices unitaires et hermitiennes",
    "tensor-product": "Produits tensoriels",
    "experiments": "Les expériences", "postulates": "Les postulats", "superposition": "La superposition", "measurement": "La mesure",
    "uncertainty": "L’incertitude", "evolution": "L’évolution dans le temps", "spin": "Le spin", "no-cloning": "Le non-clonage",
    "qubit": "Le qubit", "bloch-sphere": "La sphère de Bloch", "quantum-computer": "Les types d’ordinateurs quantiques",
    "hardware": "Le matériel aujourd’hui", "noise": "Le bruit",
    "gates": "Portes à un qubit", "entanglement": "L’intrication", "multi-qubit-gates": "Portes à plusieurs qubits",
    "universality": "Ensembles de portes universels", "compiling": "Compiler pour un appareil",
    "bell": "Les états de Bell", "ghz": "Les états GHZ", "teleportation": "La téléportation", "superdense-coding": "Le codage superdense",
    "random-numbers": "Les nombres aléatoires", "chsh": "Le test CHSH",
    "deutsch-jozsa": "Deutsch-Jozsa", "bernstein-vazirani": "Bernstein-Vazirani", "grover": "La recherche de Grover",
    "fourier": "La transformée de Fourier quantique", "phase-estimation": "L’estimation de phase", "shor": "L’algorithme de Shor",
    "vqe": "VQE", "qaoa": "QAOA",
    "molecular-hamiltonian": "Le hamiltonien moléculaire", "hartree-fock": "Hartree-Fock",
    "fermion-mappings": "Les fermions sur des qubits", "uccsd": "UCCSD", "active-space": "Les espaces actifs",
    "molecules": "Les molécules pas à pas",
    "stabilizers": "Les stabilisateurs", "mbqc": "Le calcul par mesures", "surface-code": "Le code de surface",
    "topological-qubits": "Les qubits topologiques",
    "density-matrix": "Les matrices densité", "channels": "Les canaux quantiques", "entropy": "Entropie et information",
    "error-correction": "Les codes correcteurs d’erreurs", "fault-tolerance": "La tolérance aux fautes",
    "oscillator": "L’oscillateur harmonique", "second-quantization": "La seconde quantification", "fock-space": "L’espace de Fock",
    "lattice-models": "Modèles sur réseau : Ising, Heisenberg, Hubbard", "free-field": "Le champ scalaire libre",
    "lattice-gauge": "Les champs de jauge sur réseau", "schwinger": "Le modèle de Schwinger sur des qubits",
    "qft-outlook": "Où va la théorie quantique des champs",
}
ES_MODULES = {0: "Historia de la mecánica cuántica", 1: "Álgebra lineal", 2: "Física cuántica", 3: "El ordenador cuántico",
              4: "Circuitos y puertas", 5: "Ejemplos de circuitos", 6: "Algoritmos", 7: "Química cuántica",
              8: "Computación basada en mediciones y topológica", 9: "Información cuántica",
              10: "De los sistemas de muchas partículas a los campos cuánticos"}
ES_SECTIONS = {"Start": "Inicio", "Games": "Juegos", "BASIQ: program in quantum BASIC": "BASIQ: programar en BASIC cuántico"}
ES_TITLES = {
    "index": "Bienvenida", "progress": "Mi progreso", "ibm": "Ejecutar en IBM Quantum",
    "games": "Todos los juegos", "game-teleport": "Teletransportación", "game-die": "Dado cuántico", "game-chsh": "Superar el límite clásico",
    "basiq-language": "Qué es BASIQ", "bq-first": "1. Su primer programa", "bq-variables": "2. Variables y preguntas",
    "bq-decisions": "3. Decidir con IF", "bq-loops": "4. Bucles y azar", "bq-qubit": "5. El cúbit",
    "bq-superposition": "6. La superposición y RUN", "bq-angles": "7. Ángulos y fases", "bq-entanglement": "8. El entrelazamiento",
    "bq-algorithms": "9. Un juego y una búsqueda", "bq-teleport": "10. La teletransportación",
    "bq-ibm": "11. En un ordenador cuántico real", "bq-reference": "Referencia de BASIQ",
    "h-1900": "La física en 1900", "h-planck": "Planck y el cuanto de acción", "h-einstein": "Einstein y el cuanto de luz",
    "h-bohr": "El átomo de Bohr", "h-de-broglie": "Las ondas de materia", "h-1925": "Matrices y ondas: 1925 y 1926",
    "h-copenhagen": "La incertidumbre, la regla de Born y Solvay 1927", "h-dirac": "Dirac: relatividad, espín y antimateria",
    "h-epr-bell": "EPR, Bell y los experimentos", "h-computing": "De Feynman a los ordenadores cuánticos",
    "complex-numbers": "Los números complejos", "vectors": "Vectores y kets", "inner-product": "Productos escalares y bases",
    "matrices": "Matrices y operadores", "eigenvalues": "Valores propios", "unitary-hermitian": "Matrices unitarias y hermíticas",
    "tensor-product": "Productos tensoriales",
    "experiments": "Los experimentos", "postulates": "Los postulados", "superposition": "La superposición", "measurement": "La medición",
    "uncertainty": "La incertidumbre", "evolution": "La evolución en el tiempo", "spin": "El espín", "no-cloning": "La no clonación",
    "qubit": "El cúbit", "bloch-sphere": "La esfera de Bloch", "quantum-computer": "Tipos de ordenadores cuánticos",
    "hardware": "El hardware hoy", "noise": "El ruido",
    "gates": "Puertas de un cúbit", "entanglement": "El entrelazamiento", "multi-qubit-gates": "Puertas de varios cúbits",
    "universality": "Conjuntos universales de puertas", "compiling": "Compilar para un dispositivo",
    "bell": "Los estados de Bell", "ghz": "Los estados GHZ", "teleportation": "La teletransportación", "superdense-coding": "La codificación superdensa",
    "random-numbers": "Los números aleatorios", "chsh": "La prueba CHSH",
    "deutsch-jozsa": "Deutsch-Jozsa", "bernstein-vazirani": "Bernstein-Vazirani", "grover": "La búsqueda de Grover",
    "fourier": "La transformada cuántica de Fourier", "phase-estimation": "La estimación de fase", "shor": "El algoritmo de Shor",
    "vqe": "VQE", "qaoa": "QAOA",
    "molecular-hamiltonian": "El hamiltoniano molecular", "hartree-fock": "Hartree-Fock",
    "fermion-mappings": "Los fermiones en cúbits", "uccsd": "UCCSD", "active-space": "Los espacios activos",
    "molecules": "Las moléculas paso a paso",
    "stabilizers": "Los estabilizadores", "mbqc": "La computación basada en mediciones", "surface-code": "El código de superficie",
    "topological-qubits": "Los cúbits topológicos",
    "density-matrix": "Las matrices densidad", "channels": "Los canales cuánticos", "entropy": "Entropía e información",
    "error-correction": "Los códigos de corrección de errores", "fault-tolerance": "La tolerancia a fallos",
    "oscillator": "El oscilador armónico", "second-quantization": "La segunda cuantización", "fock-space": "El espacio de Fock",
    "lattice-models": "Modelos en red: Ising, Heisenberg, Hubbard", "free-field": "El campo escalar libre",
    "lattice-gauge": "Los campos gauge en red", "schwinger": "El modelo de Schwinger en cúbits",
    "qft-outlook": "Hacia dónde va la teoría cuántica de campos",
}
AR_MODULES = {0: "تاريخ ميكانيكا الكم", 1: "الجبر الخطي", 2: "الفيزياء الكمومية", 3: "الحاسوب الكمومي",
              4: "الدارات والبوابات", 5: "أمثلة على الدارات", 6: "الخوارزميات", 7: "الكيمياء الكمومية",
              8: "الحوسبة القائمة على القياس والطوبولوجية", 9: "المعلومات الكمومية",
              10: "من أنظمة الجسيمات الكثيرة إلى المجالات الكمومية"}
AR_SECTIONS = {"Start": "البداية", "Games": "الألعاب", "BASIQ: program in quantum BASIC": "BASIQ: البرمجة بلغة BASIC كمومية"}
AR_TITLES = {
    "index": "مرحبًا", "progress": "تقدّمي", "ibm": "التشغيل على IBM Quantum",
    "games": "كل الألعاب", "game-teleport": "النقل الآني", "game-die": "النرد الكمومي", "game-chsh": "تغلّب على الحد الكلاسيكي",
    "basiq-language": "ما BASIQ", "bq-first": "1. برنامجك الأول", "bq-variables": "2. المتغيرات والأسئلة",
    "bq-decisions": "3. القرارات بـ IF", "bq-loops": "4. الحلقات والصدفة", "bq-qubit": "5. الكيوبت",
    "bq-superposition": "6. التراكب وRUN", "bq-angles": "7. الزوايا والأطوار", "bq-entanglement": "8. التشابك",
    "bq-algorithms": "9. لعبة وبحث", "bq-teleport": "10. النقل الآني",
    "bq-ibm": "11. على حاسوب كمومي حقيقي", "bq-reference": "مرجع BASIQ",
    "h-1900": "الفيزياء عام 1900", "h-planck": "بلانك وكمّ الفعل", "h-einstein": "أينشتاين وكمّ الضوء",
    "h-bohr": "ذرة بور", "h-de-broglie": "أمواج المادة", "h-1925": "المصفوفات والأمواج: 1925 و1926",
    "h-copenhagen": "عدم اليقين وقاعدة بورن وسولفاي 1927", "h-dirac": "ديراك: النسبية والسبين والمادة المضادة",
    "h-epr-bell": "EPR وبِل والتجارب", "h-computing": "من فاينمان إلى الحواسيب الكمومية",
    "complex-numbers": "الأعداد المركّبة", "vectors": "المتجهات والكِتّات", "inner-product": "الضرب الداخلي والأسس",
    "matrices": "المصفوفات والمؤثرات", "eigenvalues": "القيم الذاتية", "unitary-hermitian": "المصفوفات الأحادية والهرميتية",
    "tensor-product": "الجداء الموتّري",
    "experiments": "التجارب", "postulates": "المسلّمات", "superposition": "التراكب", "measurement": "القياس",
    "uncertainty": "عدم اليقين", "evolution": "التطور الزمني", "spin": "السبين", "no-cloning": "عدم الاستنساخ",
    "qubit": "الكيوبت", "bloch-sphere": "كرة بلوخ", "quantum-computer": "أنواع الحواسيب الكمومية",
    "hardware": "العتاد اليوم", "noise": "الضجيج",
    "gates": "بوابات الكيوبت الواحد", "entanglement": "التشابك", "multi-qubit-gates": "بوابات الكيوبتات المتعددة",
    "universality": "المجموعات الشاملة من البوابات", "compiling": "الترجمة لجهاز",
    "bell": "حالات بِل", "ghz": "حالات GHZ", "teleportation": "النقل الآني", "superdense-coding": "الترميز فائق الكثافة",
    "random-numbers": "الأعداد العشوائية", "chsh": "اختبار CHSH",
    "deutsch-jozsa": "دويتش-جوزا", "bernstein-vazirani": "برنشتاين-فازيراني", "grover": "بحث غروفر",
    "fourier": "تحويل فورييه الكمومي", "phase-estimation": "تقدير الطور", "shor": "خوارزمية شور",
    "vqe": "VQE", "qaoa": "QAOA",
    "molecular-hamiltonian": "الهاملتوني الجزيئي", "hartree-fock": "هارتري-فوك",
    "fermion-mappings": "الفرميونات على الكيوبتات", "uccsd": "UCCSD", "active-space": "الفضاءات النشطة",
    "molecules": "الجزيئات خطوة خطوة",
    "stabilizers": "المثبِّتات", "mbqc": "الحوسبة القائمة على القياس", "surface-code": "الرمز السطحي",
    "topological-qubits": "الكيوبتات الطوبولوجية",
    "density-matrix": "مصفوفات الكثافة", "channels": "القنوات الكمومية", "entropy": "الإنتروبيا والمعلومات",
    "error-correction": "رموز تصحيح الأخطاء", "fault-tolerance": "تحمّل الأخطاء",
    "oscillator": "المذبذب التوافقي", "second-quantization": "التكمية الثانية", "fock-space": "فضاء فوك",
    "lattice-models": "النماذج الشبكية: إيزينغ وهايزنبرغ وهوبارد", "free-field": "المجال العددي الحر",
    "lattice-gauge": "مجالات المعايرة الشبكية", "schwinger": "نموذج شفينغر على الكيوبتات",
    "qft-outlook": "إلى أين تتجه نظرية المجال الكمومي",
}
TRANSLATIONS = tuple(t for t in ("uk", "de", "fr", "es", "ar") if (SRC / t / "pages").is_dir())   # built once src/<lang>/pages exists
MODULE_TR = {"uk": UK_MODULES, "de": DE_MODULES, "fr": FR_MODULES, "es": ES_MODULES, "ar": AR_MODULES}
SECTION_TR = {"uk": UK_SECTIONS, "de": DE_SECTIONS, "fr": FR_SECTIONS, "es": ES_SECTIONS, "ar": AR_SECTIONS}
TITLE_TR = {"uk": UK_TITLES, "de": DE_TITLES, "fr": FR_TITLES, "es": ES_TITLES, "ar": AR_TITLES}
LANG = "en"                                          # set by build()


def uk(en, ukr, de=None, fr=None, es=None, ar=None):
    """the text in the language being built"""
    return {"uk": ukr, "de": de, "fr": fr, "es": es, "ar": ar}.get(LANG) or en


def module_title(n, en):
    return MODULE_TR[LANG][n] if LANG in MODULE_TR else en


def chapter_title(p, en):
    return TITLE_TR[LANG][p] if LANG in TITLE_TR else en


def cells(text, sep):
    return [c.strip() for c in text.split(sep)]


def matrix(m):
    rows = [r.split() for r in cells(m.group(1), ";")]
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="mx"><tbody>{body}</tbody></table>'


def vector(m):
    body = "".join(f"<tr><td>{c}</td></tr>" for c in cells(m.group(1), ";"))
    return f'<table class="mx"><tbody>{body}</tbody></table>'


def figure(m):
    own = SRC / LANG / "figures" / f"{m.group(1)}.svg"
    svg = (own if LANG != "en" and own.exists() else SRC / "figures" / f"{m.group(1)}.svg").read_text(encoding="utf-8")
    return f'<figure class="fig">{svg}<figcaption>{m.group(2).strip()}</figcaption></figure>'


def baq(m):
    """<pre class="baq">program</pre>: the program in the BASIQ editor, live in the page (basiq/?embed#p=...)"""
    code = html.unescape(m.group(1)).strip("\n") + "\n"
    key = base64.urlsafe_b64encode(code.encode("utf-8")).decode().rstrip("=")
    height = 150 + 24 * min(code.count("\n"), 24)
    return (f'<div class="baq-live"><iframe src="basiq/?embed#p={key}" title="{uk("BASIQ program", "Програма BASIQ", "BASIQ-Programm", "Programme BASIQ", "Programa BASIQ", "برنامج BASIQ")}" loading="lazy" '
            f'style="height:{height}px"></iframe></div>')


def pages_dir():
    return SRC / LANG / "pages" if LANG != "en" else SRC / "pages"


def exists(name):
    return (SRC / "pages" / f"{name}.html").exists()     # the English book decides what is written


def load(name):
    text = (pages_dir() / f"{name}.html").read_text(encoding="utf-8")
    title, lead, body = text.split("\n", 2)
    assert title.startswith("title:") and lead.startswith("lead:"), name
    body = re.sub(r"\{\{fig:([a-z0-9-]+)\|(.+?)\}\}", figure, body, flags=re.S)
    body = re.sub(r"\[\[(.+?)\]\]", matrix, body, flags=re.S)
    body = re.sub(r"\(\((.+?)\)\)", vector, body, flags=re.S)
    body = re.sub(r'<pre class="baq">(.*?)</pre>', baq, body, flags=re.S)
    if LANG != "en":                                  # one folder down
        body = re.sub(r'((?:href|src)=")(assets/|basiq/)', r"\1../\2", body)
    ids = re.findall(r'<div class="quiz" data-id="([a-z0-9-]+)"', body)
    assert len(ids) == len(set(ids)), f"{name}: two questions with the same data-id"
    assert body.count('class="quiz"') == len(ids), f"{name}: a question without data-id"
    lead = lead[5:].strip()
    if LANG == "ar":      # right to left: formulas in the running text stay left to right
        body, lead = ltr_formulas(body), ltr_formulas(lead)
    return title[6:].strip(), lead, body, ids


def links(name, body, known, planned):
    """a link to a chapter not written yet becomes plain text; a link to a page that is not in the book fails the build"""
    def fix(m):
        target = m.group(2)
        if target in known:
            return m.group(0)
        assert target in planned, f"{name}: link to {target}.html, which is not in the book"
        return m.group(3)
    return re.sub(r'<a ([^>]*?)href="([a-z0-9-]+)\.html(?:#[^"]*)?"[^>]*>(.*?)</a>',
                  lambda m: fix(m) if 'href="' + m.group(2) in m.group(0) else m.group(0), body, flags=re.S)


def contents(pages, quizzes):
    """the table of contents on the home page"""
    out = ['<div class="modules">']
    for n, mtitle, book, chapters in MODULES:
        total = sum(len(quizzes.get(p, [])) for p, _ in chapters)
        out.append(f'<section class="module" data-module="{n}" data-total="{total}">'
                   f'<h3><span class="module__n">{n}</span> {html.escape(module_title(n, mtitle))}</h3><ol>')
        for p, ctitle in chapters:
            ctitle = chapter_title(p, ctitle)
            out.append(f'<li><a href="{p}.html">{html.escape(ctitle)}</a></li>' if p in pages
                       else f'<li class="soon">{html.escape(ctitle)}</li>')
        out.append("</ol>")
        if book:
            out.append(f'<p class="module__book"><a href="{BOOKS}/{book}" download>'
                       f'{uk("Excel textbook", "Підручник Excel (англійською)", "Excel-Lehrbuch (auf Englisch)",
                          "Manuel Excel (en anglais)", "Libro de texto en Excel (en inglés)", "كتاب Excel (بالإنجليزية)")}</a></p>')
        out.append('<p class="module__score" data-score></p></section>')
    out.append("</div>")
    return "\n".join(out)


EDU_PAGES = HERE.parent / "edu" / "src" / "pages"   # the lessons of edu.qnative.site
EDU_URL = "https://edu.qnative.site"


def same_as_edu(name, lang="en"):
    """A chapter still copied word for word from the edu lesson of the same name. Search engines index one of two
    equal pages, so the copy names the lesson as the original until the chapter is rewritten for the book."""
    edu, own = (EDU_PAGES.parent / lang / "pages", SRC / lang / "pages") if lang != "en" else (EDU_PAGES, SRC / "pages")
    lesson = edu / f"{name}.html"
    return name != "index" and lesson.exists() and lesson.read_text(encoding="utf-8") == (own / f"{name}.html").read_text(encoding="utf-8")


LIVE_LANGS = ("en", "uk", "de", "fr", "es", "ar")


def langswitch(path):
    """the language menu in the header: the current flag, opening a list of the languages the site has"""
    rel = "" if LANG == "en" else "../"
    page = path or "index.html"
    hrefs = {code: page if code == LANG else rel + ("" if code == "en" else f"{code}/") + page for code in LIVE_LANGS}
    return langmenu(LANG, hrefs, LIVE_LANGS)


def alternates(name):
    """hreflang links and the language switch"""
    path = "" if name == "index" else f"{name}.html"
    if same_as_edu(name):                             # the original is the edu lesson, which has its own links
        links = ""
    else:
        links = (f'\n  <link rel="alternate" hreflang="en" href="{SITE_URL}/{path}">'
                 + "".join(f'\n  <link rel="alternate" hreflang="{t}" href="{SITE_URL}/{t}/{path}">' for t in LIVE_LANGS if t != "en")
                 +                  f'\n  <link rel="alternate" hreflang="x-default" href="{SITE_URL}/{path}">')
    return links, langswitch(path)


def build():
    edu = HERE.parent / "edu" / "src" / "downloads"     # the textbooks are published by edu.qnative.site
    if edu.exists():
        for _, _, book, _ in MODULES:
            assert not book or (edu / book).exists(), f"{book} is not in edu/src/downloads"
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "basiq", OUT / "basiq")     # the BASIQ editor, built in quantag/basiq (web/build.py learn)
    editor = OUT / "basiq" / "index.html"             # one address for search engines: chapters embed it as basiq/?embed
    text = editor.read_text(encoding="utf-8")
    if 'rel="canonical"' not in text:
        text = text.replace("</title>\n", f'</title>\n<link rel="canonical" href="{SITE_URL}/basiq/">\n', 1)
        assert 'rel="canonical"' in text, "basiq/index.html: no <title> line to put the canonical link after"
        editor.write_text(text, encoding="utf-8")

    global LANG
    sections = [("Start", [("index", "Welcome")] + TOOLS), ("Games", GAMES), ("BASIQ: program in quantum BASIC", BASIQ)]
    sections += [(f"{n}. {t}", ch) for n, t, _, ch in MODULES]
    order = [p for _, items in sections for p, _ in items if exists(p)]
    english = {}
    for LANG in ("en",) + TRANSLATIONS:
        if LANG == "en" or (SRC / LANG / "pages").exists():
            english = build_lang(sections, order, english)
    LANG = "en"
    urls = ["" if p == "index" else f"{p}.html" for p in order if not same_as_edu(p)]
    urls += [f"{t}/" + u for t in LIVE_LANGS if t != "en" for u in urls] + ["basiq/"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / "CNAME").write_text("learn.qnative.site\n", encoding="utf-8")


def build_lang(sections, order, english):
    """writes the pages of one language; returns {page: question ids}"""
    out = OUT / LANG if LANG != "en" else OUT
    out.mkdir(exist_ok=True)
    base = SITE_URL + (f"/{LANG}" if LANG != "en" else "")
    module_of = {p: (n, book) for n, _, book, ch in MODULES for p, _ in ch}
    for p in order + EXTRA:
        assert (pages_dir() / f"{p}.html").exists(), f"{p}: no page in learn/src/{LANG}/pages"
    loaded = {p: load(p) for p in order + EXTRA}
    quizzes = {p: loaded[p][3] for p in loaded}
    for p, ids in english.items():
        assert quizzes[p] == ids, f"{p}: the {LANG} page must have the same questions as the English one"
    template = ((SRC / LANG if LANG != "en" else SRC) / "template.html").read_text(encoding="utf-8")
    for i, name in enumerate(order + EXTRA):
        title, lead, body, ids = loaded[name]
        body = body.replace("{{contents}}", contents(loaded, quizzes))
        body = links(name, body, set(loaded), {p for _, items in sections for p, _ in items})
        if name in module_of and module_of[name][1]:
            n, book = module_of[name]
            body += uk(f'\n<div class="run"><h3>Also in Excel</h3><p>This chapter is in the textbook '
                       f'<a href="{BOOKS}/{book}" download>Module {n} (Excel)</a>, with circuits that run as you change '
                       f'their gates and the exercises checked as you type.</p></div>\n',
                       f'\n<div class="run"><h3>Також в Excel</h3><p>Цей розділ є в підручнику '
                       f'<a href="{BOOKS}/{book}" download>Модуль {n} (Excel, англійською)</a>, зі схемами, що '
                       f'запускаються, щойно ви змінюєте гейти, і вправами, які перевіряються під час введення.</p></div>\n',
                       f'\n<div class="run"><h3>Auch in Excel</h3><p>Dieses Kapitel steht im Lehrbuch '
                       f'<a href="{BOOKS}/{book}" download>Modul {n} (Excel, auf Englisch)</a>, mit Schaltkreisen, die laufen, '
                       f'sobald du ihre Gatter änderst, und Übungen, die beim Tippen geprüft werden.</p></div>\n',
                       f'\n<div class="run"><h3>Aussi dans Excel</h3><p>Ce chapitre se trouve dans le manuel '
                       f'<a href="{BOOKS}/{book}" download>Module {n} (Excel, en anglais)</a>, avec des circuits qui s’exécutent '
                       f'dès que vous changez leurs portes et des exercices vérifiés pendant la saisie.</p></div>\n',
                       f'\n<div class="run"><h3>También en Excel</h3><p>Este capítulo está en el libro de texto '
                       f'<a href="{BOOKS}/{book}" download>Módulo {n} (Excel, en inglés)</a>, con circuitos que se ejecutan '
                       f'en cuanto cambia sus puertas y ejercicios que se comprueban mientras escribe.</p></div>\n',
                       f'\n<div class="run"><h3>أيضًا في Excel</h3><p>هذا الفصل موجود في الكتاب '
                       f'<a href="{BOOKS}/{book}" download>الوحدة {n} (Excel، بالإنجليزية)</a>، مع دارات تعمل '
                       f'بمجرد تغيير بواباتها وتمارين تُصحَّح أثناء الكتابة.</p></div>\n')
        if ids:
            body += f'\n<div class="score" data-page="{name}" data-total="{len(ids)}"></div>\n'
        nav = []
        for section, items in sections:
            if LANG != "en":
                n = section.split(".")[0]
                section = SECTION_TR[LANG][section] if section in SECTION_TR[LANG] else f"{n}. {MODULE_TR[LANG][int(n)]}"
            nav.append(f'<p class="side__title">{html.escape(section)}</p><ul>')
            for p, t in items:
                t = chapter_title(p, t)
                if p not in loaded:
                    nav.append(f'<li class="soon" title="{uk("Coming soon", "Незабаром", "Demnächst", "Bientôt", "Próximamente", "قريبًا")}">{html.escape(t)}</li>')
                    continue
                cur = ' class="current" aria-current="page"' if p == name else ""
                nav.append(f'<li><a{cur} href="{p}.html" data-page="{p}">{html.escape(t)}</a></li>')
            nav.append("</ul>")
        pager = []
        if 0 < i < len(order):
            pager.append(f'<a class="pager__prev" href="{order[i-1]}.html">&larr; {loaded[order[i-1]][0]}</a>')
        if i + 1 < len(order):
            pager.append(f'<a class="pager__next" href="{order[i+1]}.html">{loaded[order[i+1]][0]} &rarr;</a>')
        description = re.sub(r"<[^>]+>", "", lead)
        jsonld = ""
        if name == "index":
            course = {"@context": "https://schema.org", "@type": "Course", "name": "QNative Learn",
                      "description": html.unescape(description), "url": base + "/", "inLanguage": LANG,
                      "isAccessibleForFree": True,
                      "provider": {"@type": "Organization", "name": "Quantag IT Solutions GmbH",
                                   "url": "https://qnative.site/"}}
            jsonld = ('\n  <script type="application/ld+json">'
                      + json.dumps(course, ensure_ascii=False).replace("</", "<\\/") + "</script>")
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", f"{EDU_URL}{'/' + LANG if LANG != 'en' else ''}/{name}.html" if same_as_edu(name, LANG)
                         else base + "/" + ("" if name == "index" else f"{name}.html"))
                .replace("{{alternates}}", alternates(name)[0] if name in order else "")
                .replace("{{langswitch}}", alternates(name)[1])
                .replace("{{jsonld}}", jsonld)
                .replace("{{nav}}", "\n".join(nav)).replace("{{pager}}", "\n".join(pager))
                .replace("{{name}}", name).replace("{{body}}", body))
        (out / f"{name}.html").write_text(page, encoding="utf-8")
    # every question of the book, for the progress page: {page: [ids]}
    (OUT / "assets" / ("quizzes.js" if LANG == "en" else f"quizzes-{LANG}.js")).write_text(
        "window.LEARN_QUIZZES = " + json.dumps({p: q for p, q in quizzes.items() if q}) + ";\n"
        + "window.LEARN_MODULES = " + json.dumps([[n, module_title(n, t), [p for p, _ in ch]] for n, t, _, ch in MODULES],
                                                 ensure_ascii=False) + ";\n",
        encoding="utf-8")
    print(f"{len(order)} pages, {sum(len(q) for q in quizzes.values())} questions in {out}")
    return quizzes


if __name__ == "__main__":
    build()
