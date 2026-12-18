// Every word the players read, in English and German. {0}, {1} ... are filled in by say().

export const LANGS = ["en", "de"];

/** @type {Record<string, Record<string, string>>} */
export const TEXT = {
  en: {
    "lang.title": "Quantum Dojo",
    "lang.body": "Choose your language.",
    "ok": "Let's go!",
    "next": "Next",

    "gate.title": "Welcome to Bitland",
    "gate.body":
      "Hi, I am Lumi!\n\n" +
      "In Bitland every lantern is either BLUE (we call it 0) or RED (we call it 1). Nothing in between.\n\n" +
      "But far down this road, in the Quantum Dojo, Sensei Ket teaches the old magic of qubits: lanterns that are blue AND red at the same time.\n\n" +
      "Beware of Count Decoherence! Whenever he peeks at a lantern, the magic breaks and the lantern has to pick one colour.\n\n" +
      "Walk the road, master the five stations, and win your Yellow Belt in a duel. I will fly with you.",
    "gate.walk": "Follow the road to the first station.",

    "flip.title": "Station 1: The X spell",
    "flip.body":
      "This is a qubit lantern. The column shows its colours. Now it is all blue: 0.\n\n" +
      "The X spell flips a lantern: blue becomes red, red becomes blue. Just like an ordinary bit.\n\n" +
      "Press the button X to make the lantern red.",
    "flip.goal": "Red! X flips 0 to 1 and 1 to 0. Nothing quantum yet: the magic starts at the next station.",
    "flip.q": "A lantern is red (1). You cast X two times. What colour is it now?",
    "flip.a1": "Red",
    "flip.a2": "Blue",
    "flip.a3": "Half blue, half red",

    "super.title": "Station 2: The H spell",
    "super.body":
      "The H spell puts a lantern into a SUPERPOSITION: blue and red at the same time. The column shows the chances: half and half.\n\n" +
      "Press H, then LOOK. LOOK calls Count Decoherence. He peeks, and the lantern has to pick one colour.\n\n" +
      "Do it 6 times: H, LOOK, H, LOOK ... and watch the score on the sign.",
    "super.goal": "The Count saw blue {0} times and red {1} times. Nobody can know in advance what he will see: only the chances.",
    "super.notHalf": "This lantern is not in superposition. Cast H first, then LOOK.",
    "super.q": "After H the Count peeks 100 times (casting H again each time). About how often does he see red?",
    "super.a1": "About 50 times",
    "super.a2": "Exactly 100 times",
    "super.a3": "Never",

    "wave.title": "Station 3: Magic waves",
    "wave.body":
      "Here is the strangest trick. Cast H two times: the lantern is BLUE again, for sure! The two ways to become red cancel each other, like waves.\n\n" +
      "The Z spell adds a hidden twist (called the phase). You cannot see it in the chances, but the sign under the lantern shows it.\n\n" +
      "Challenge: make the lantern RED FOR SURE. There is no X button here: use only H and Z.",
    "wave.goal": "H, Z, H: the twist turned the waves around. Now blue cancels and red stays. This is interference, the heart of every quantum algorithm.",
    "wave.q": "Which spells make a blue lantern red for sure?",
    "wave.a1": "H, then Z, then H",
    "wave.a2": "H, then H",
    "wave.a3": "Only Z",

    "twins.title": "Station 4: Entangled twins",
    "twins.body":
      "Two lanterns, A and B.\n\n" +
      "Cast H on A. Then press LINK: if A is red, B flips. Now A and B are ENTANGLED twins.\n\n" +
      "Press LOOK: the Count peeks at both. Each twin alone is a coin toss, but look what they show together.\n\n" +
      "Make twins and LOOK 4 times. Press RESET to start over.",
    "twins.goal": "Always the same colour! Each twin alone is random, but together they always agree. Einstein called this 'spooky'.",
    "twins.notTwins": "These lanterns are not twins yet. RESET, cast H on A, then LINK.",
    "twins.q": "The Count sees twin A red. What will twin B show?",
    "twins.a1": "Red",
    "twins.a2": "Blue",
    "twins.a3": "Red or blue, by chance",

    "tele.title": "Station 5: The teleport tower",
    "tele.body":
      "Alice's tower holds a SECRET lantern M. I enchanted it and nobody knows its colours. If the Count peeks at it, the secret is lost forever.\n\n" +
      "Teleport the secret to Bob's tower across the river!\n" +
      "1. TWINS: make twins A (Alice) and B (Bob).\n" +
      "2. SPELL: link M with A, then H on M.\n" +
      "3. LOOK: the Count peeks at M and A. He gets two ordinary bits.\n" +
      "4. I fly the two bits to Bob.\n" +
      "5. At Bob's tower: first bit 1, press Z. Second bit 1, press X.\n" +
      "6. CHECK.",
    "tele.newSecret": "Lumi enchanted a new secret lantern M. Now: TWINS.",
    "tele.needSecret": "First press SECRET: Lumi has to enchant the secret lantern.",
    "tele.needTwins": "First make the twins: press TWINS.",
    "tele.needSpell": "First cast the SPELL.",
    "tele.twinsDone": "Twins A and B are ready. Now: SPELL.",
    "tele.spellDone": "Spell cast. Now: LOOK.",
    "tele.flying": "The Count saw {0} and {1}. Lumi flies the two bits to Bob ...",
    "tele.arrived": "Bits at Bob's tower: {0} {1}. Fix Bob's lantern, then CHECK.",
    "tele.waitBits": "Bob has no bits yet. Finish Alice's part first.",
    "tele.wrong": "Not yet: Bob's lantern is not the secret. Look at the bits again: first bit 1 means Z, second bit 1 means X.",
    "tele.goal": "Bob's lantern now holds the secret! Alice's lanterns are plain bits. The secret did not fly: only two ordinary bits did, so nothing went faster than light.",
    "tele.q": "What travelled from Alice to Bob?",
    "tele.a1": "Two ordinary bits",
    "tele.a2": "The lantern itself",
    "tele.a3": "Nothing at all",

    "quiz.title": "Sensei Ket asks",
    "quiz.right": "Right! Station passed.",
    "quiz.wrong": "Not quite. Think again!",

    "dojo.title": "The Quantum Dojo",
    "dojo.body":
      "I am Sensei Ket. You passed {0} of 5 stations.\n\n" +
      "The duel: you and your opponent each have two lanterns and the same spells. I give a task. The first to make it and press DONE wins the round. Three rounds win the duel.\n\n" +
      "Fight Count Decoherence alone: use the BLUE side. A friend can take the RED side.\n\n" +
      "Press START in the middle.",
    "dojo.needStations": "Pass all five stations first, then the duel counts for your belt. You can still practise.",
    "duel.started": "Duel! {0} against {1}. First to 3 rounds.",
    "duel.you": "You",
    "duel.count": "Count Decoherence",
    "duel.blue": "Blue",
    "duel.red": "Red",
    "duel.round": "Round {0}: {1}",
    "duel.notYet": "Not yet! Wait 3 seconds.",
    "duel.roundWon": "{0} wins the round. {1} : {2}",
    "duel.won": "{0} wins the duel!",
    "duel.lost": "Count Decoherence wins this time. Press START to try again.",
    "duel.busy": "A duel is already running.",
    "duel.notRunning": "Press START first.",
    "duel.countMove": "The Count casts {0}.",
    "belt.won": "YELLOW BELT!",
    "belt.body": "You won the Yellow Belt of the Quantum Dojo. Next: the Green Belt at edu.qnative.site.",
    "belt.item": "Yellow Belt",
    "belt.lore": "Quantum Dojo",

    "task.red": "Make lantern A red for sure.",
    "task.half": "Make lantern A half blue, half red.",
    "task.redNoX": "Make lantern A red for sure, without X on A.",
    "task.same": "Make twins that always show the same colour.",
    "task.diff": "Make twins that always show different colours.",
    "task.bothRed": "Make both lanterns red for sure.",
    "task.halfTwist": "Make lantern A half and half, with the twist (phase -).",

    "sign.blue": "Blue",
    "sign.red": "Red",
    "sign.twist": "twist",
    "sign.none": "none",

    "look.one": "Count Decoherence peeks: {0}",
    "look.two": "Count Decoherence peeks: {0} and {1}",
    "count.side": "The red side is Count Decoherence's. You fight on the blue side.",
    "lumi.name": "Lumi",
    "sensei.name": "Sensei Ket",
    "count.name": "Count Decoherence",
    "move.HA": "H on A",
    "move.XA": "X on A",
    "move.ZA": "Z on A",
    "move.XB": "X on B",
    "move.LINK": "LINK",
  },

  de: {
    "lang.title": "Quanten-Dojo",
    "lang.body": "Wähle deine Sprache.",
    "ok": "Los geht's!",
    "next": "Weiter",

    "gate.title": "Willkommen in Bitland",
    "gate.body":
      "Hallo, ich bin Lumi!\n\n" +
      "In Bitland ist jede Laterne entweder BLAU (wir nennen das 0) oder ROT (wir nennen das 1). Nichts dazwischen.\n\n" +
      "Aber weit hinten auf diesem Weg, im Quanten-Dojo, lehrt Sensei Ket die alte Magie der Qubits: Laternen, die gleichzeitig blau UND rot sind.\n\n" +
      "Vorsicht vor Graf Dekohärenz! Immer wenn er auf eine Laterne schaut, bricht der Zauber und die Laterne muss sich für eine Farbe entscheiden.\n\n" +
      "Geh den Weg, meistere die fünf Stationen und gewinne im Duell deinen Gelben Gürtel. Ich fliege mit dir.",
    "gate.walk": "Folge dem Weg zur ersten Station.",

    "flip.title": "Station 1: Der X-Zauber",
    "flip.body":
      "Das ist eine Qubit-Laterne. Die Säule zeigt ihre Farben. Jetzt ist sie ganz blau: 0.\n\n" +
      "Der X-Zauber dreht eine Laterne um: aus Blau wird Rot, aus Rot wird Blau. Genau wie bei einem normalen Bit.\n\n" +
      "Drück den Knopf X, damit die Laterne rot wird.",
    "flip.goal": "Rot! X macht aus 0 eine 1 und aus 1 eine 0. Noch nichts Quantenhaftes: Die Magie beginnt an der nächsten Station.",
    "flip.q": "Eine Laterne ist rot (1). Du zauberst zweimal X. Welche Farbe hat sie jetzt?",
    "flip.a1": "Rot",
    "flip.a2": "Blau",
    "flip.a3": "Halb blau, halb rot",

    "super.title": "Station 2: Der H-Zauber",
    "super.body":
      "Der H-Zauber bringt eine Laterne in eine ÜBERLAGERUNG: gleichzeitig blau und rot. Die Säule zeigt die Chancen: halb und halb.\n\n" +
      "Drück H, dann SCHAU. SCHAU ruft Graf Dekohärenz. Er schaut hin, und die Laterne muss sich für eine Farbe entscheiden.\n\n" +
      "Mach das 6-mal: H, SCHAU, H, SCHAU ... und sieh dir den Spielstand auf dem Schild an.",
    "super.goal": "Der Graf hat {0}-mal Blau und {1}-mal Rot gesehen. Niemand kann vorher wissen, was er sieht: nur die Chancen.",
    "super.notHalf": "Diese Laterne ist nicht in Überlagerung. Erst H zaubern, dann SCHAU.",
    "super.q": "Nach H schaut der Graf 100-mal hin (jedes Mal wird H neu gezaubert). Wie oft sieht er ungefähr Rot?",
    "super.a1": "Ungefähr 50-mal",
    "super.a2": "Genau 100-mal",
    "super.a3": "Nie",

    "wave.title": "Station 3: Zauberwellen",
    "wave.body":
      "Hier kommt der seltsamste Trick. Zaubere zweimal H: Die Laterne ist wieder BLAU, ganz sicher! Die zwei Wege zu Rot löschen sich aus, wie Wellen.\n\n" +
      "Der Z-Zauber fügt einen versteckten Dreh hinzu (die Phase). In den Chancen siehst du ihn nicht, aber das Schild unter der Laterne zeigt ihn.\n\n" +
      "Aufgabe: Mach die Laterne GANZ SICHER ROT. Hier gibt es keinen X-Knopf: nur H und Z.",
    "wave.goal": "H, Z, H: Der Dreh hat die Wellen umgedreht. Jetzt löscht sich Blau aus und Rot bleibt. Das ist Interferenz, das Herz jedes Quantenalgorithmus.",
    "wave.q": "Welche Zauber machen eine blaue Laterne ganz sicher rot?",
    "wave.a1": "H, dann Z, dann H",
    "wave.a2": "H, dann H",
    "wave.a3": "Nur Z",

    "twins.title": "Station 4: Verschränkte Zwillinge",
    "twins.body":
      "Zwei Laternen, A und B.\n\n" +
      "Zaubere H auf A. Dann drück VERBIND: Wenn A rot ist, dreht sich B um. Jetzt sind A und B VERSCHRÄNKTE Zwillinge.\n\n" +
      "Drück SCHAU: Der Graf schaut auf beide. Jeder Zwilling allein ist ein Münzwurf, aber sieh, was sie zusammen zeigen.\n\n" +
      "Mach Zwillinge und SCHAU 4-mal. Mit NEU fängst du von vorn an.",
    "twins.goal": "Immer die gleiche Farbe! Jeder Zwilling allein ist zufällig, aber zusammen stimmen sie immer überein. Einstein nannte das 'spukhaft'.",
    "twins.notTwins": "Diese Laternen sind noch keine Zwillinge. NEU, H auf A, dann VERBIND.",
    "twins.q": "Der Graf sieht Zwilling A rot. Was zeigt Zwilling B?",
    "twins.a1": "Rot",
    "twins.a2": "Blau",
    "twins.a3": "Rot oder Blau, zufällig",

    "tele.title": "Station 5: Der Teleport-Turm",
    "tele.body":
      "Alices Turm hat eine GEHEIME Laterne M. Ich habe sie verzaubert, niemand kennt ihre Farben. Wenn der Graf auf sie schaut, ist das Geheimnis für immer verloren.\n\n" +
      "Teleportiere das Geheimnis zu Bobs Turm über den Fluss!\n" +
      "1. ZWILLINGE: Mach Zwillinge A (Alice) und B (Bob).\n" +
      "2. ZAUBER: Verbinde M mit A, dann H auf M.\n" +
      "3. SCHAU: Der Graf schaut auf M und A. Er bekommt zwei normale Bits.\n" +
      "4. Ich fliege die zwei Bits zu Bob.\n" +
      "5. An Bobs Turm: erstes Bit 1, drück Z. Zweites Bit 1, drück X.\n" +
      "6. PRÜF.",
    "tele.newSecret": "Lumi hat eine neue geheime Laterne M verzaubert. Jetzt: ZWILLINGE.",
    "tele.needSecret": "Drück zuerst GEHEIM: Lumi muss die geheime Laterne verzaubern.",
    "tele.needTwins": "Mach zuerst die Zwillinge: drück ZWILLINGE.",
    "tele.needSpell": "Sprich zuerst den ZAUBER.",
    "tele.twinsDone": "Die Zwillinge A und B sind bereit. Jetzt: ZAUBER.",
    "tele.spellDone": "Zauber gesprochen. Jetzt: SCHAU.",
    "tele.flying": "Der Graf hat {0} und {1} gesehen. Lumi fliegt die zwei Bits zu Bob ...",
    "tele.arrived": "Bits an Bobs Turm: {0} {1}. Repariere Bobs Laterne, dann PRÜF.",
    "tele.waitBits": "Bob hat noch keine Bits. Mach zuerst Alices Teil fertig.",
    "tele.wrong": "Noch nicht: Bobs Laterne ist nicht das Geheimnis. Sieh dir die Bits noch einmal an: erstes Bit 1 heißt Z, zweites Bit 1 heißt X.",
    "tele.goal": "Bobs Laterne hat jetzt das Geheimnis! Alices Laternen sind normale Bits. Das Geheimnis ist nicht geflogen: Nur zwei normale Bits sind geflogen, also war nichts schneller als das Licht.",
    "tele.q": "Was ist von Alice zu Bob gereist?",
    "tele.a1": "Zwei normale Bits",
    "tele.a2": "Die Laterne selbst",
    "tele.a3": "Gar nichts",

    "quiz.title": "Sensei Ket fragt",
    "quiz.right": "Richtig! Station bestanden.",
    "quiz.wrong": "Nicht ganz. Denk noch einmal nach!",

    "dojo.title": "Das Quanten-Dojo",
    "dojo.body":
      "Ich bin Sensei Ket. Du hast {0} von 5 Stationen bestanden.\n\n" +
      "Das Duell: Du und dein Gegner habt je zwei Laternen und die gleichen Zauber. Ich stelle eine Aufgabe. Wer sie zuerst schafft und FERTIG drückt, gewinnt die Runde. Drei Runden gewinnen das Duell.\n\n" +
      "Kämpfe allein gegen Graf Dekohärenz: nimm die BLAUE Seite. Ein Freund kann die ROTE Seite nehmen.\n\n" +
      "Drück START in der Mitte.",
    "dojo.needStations": "Bestehe zuerst alle fünf Stationen, dann zählt das Duell für deinen Gürtel. Üben kannst du trotzdem.",
    "duel.started": "Duell! {0} gegen {1}. Wer zuerst 3 Runden gewinnt.",
    "duel.you": "Du",
    "duel.count": "Graf Dekohärenz",
    "duel.blue": "Blau",
    "duel.red": "Rot",
    "duel.round": "Runde {0}: {1}",
    "duel.notYet": "Noch nicht! Warte 3 Sekunden.",
    "duel.roundWon": "{0} gewinnt die Runde. {1} : {2}",
    "duel.won": "{0} gewinnt das Duell!",
    "duel.lost": "Diesmal gewinnt Graf Dekohärenz. Drück START für einen neuen Versuch.",
    "duel.busy": "Es läuft schon ein Duell.",
    "duel.notRunning": "Drück zuerst START.",
    "duel.countMove": "Der Graf zaubert {0}.",
    "belt.won": "GELBER GÜRTEL!",
    "belt.body": "Du hast den Gelben Gürtel des Quanten-Dojos gewonnen. Weiter geht es mit dem Grünen Gürtel auf edu.qnative.site.",
    "belt.item": "Gelber Gürtel",
    "belt.lore": "Quanten-Dojo",

    "task.red": "Mach Laterne A ganz sicher rot.",
    "task.half": "Mach Laterne A halb blau, halb rot.",
    "task.redNoX": "Mach Laterne A ganz sicher rot, ohne X auf A.",
    "task.same": "Mach Zwillinge, die immer die gleiche Farbe zeigen.",
    "task.diff": "Mach Zwillinge, die immer verschiedene Farben zeigen.",
    "task.bothRed": "Mach beide Laternen ganz sicher rot.",
    "task.halfTwist": "Mach Laterne A halb und halb, mit Dreh (Phase -).",

    "sign.blue": "Blau",
    "sign.red": "Rot",
    "sign.twist": "Dreh",
    "sign.none": "keiner",

    "look.one": "Graf Dekohärenz schaut: {0}",
    "look.two": "Graf Dekohärenz schaut: {0} und {1}",
    "count.side": "Die rote Seite gehört Graf Dekohärenz. Du kämpfst auf der blauen Seite.",
    "lumi.name": "Lumi",
    "sensei.name": "Sensei Ket",
    "count.name": "Graf Dekohärenz",
    "move.HA": "H auf A",
    "move.XA": "X auf A",
    "move.ZA": "Z auf A",
    "move.XB": "X auf B",
    "move.LINK": "VERBIND",
  },
};

/**
 * @param {string} lang
 * @param {string} key
 * @param {...(string|number)} args
 * @returns {string}
 */
export function say(lang, key, ...args) {
  const table = TEXT[lang] || TEXT.en;
  let s = table[key];
  if (s === undefined) s = TEXT.en[key];
  if (s === undefined) return key;
  return s.replace(/\{(\d+)\}/g, (_, i) => String(args[Number(i)]));
}
