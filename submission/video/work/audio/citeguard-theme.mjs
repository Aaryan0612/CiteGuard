// "Clarity in Records" — Original composition in D major (4/4) for CiteGuard
// Uses take-one code music engine (Apache-2.0, Copyright 2026 Alex Greenshpun).
// Restrained academic-tech piano & strings bed suited cleanly under narration.
import { line } from "/Users/aaryan_kuchekar/.gemini/config/skills/take-one/scripts/music/plan.mjs";

const BPB = 4;
const mel = (t, s, v = 0.65) => line(t, s, { role: "melody", v, bpb: BPB });
const acc = (t, s, v = 0.56) => line(t, s, { role: "accomp", v, bpb: BPB, roll: 0.025 });
const bas = (t, s, v = 0.60) => line(t, s, { role: "bass", v, bpb: BPB, roll: 0.02 });
const pad = (t, s, v = 0.36) => line(t, s, { role: "inner", v, bpb: BPB, roll: 0.02 });
const H = (xs) => xs.map(([t, name]) => ({ t, name }));

const citeguardTheme = () => {
  const melody = [
    // Intro: 2 bars (beats 0..8) — quiet pulse on Dadd9 -> A/C#
    ...mel(0, "r:2 F#4:1 A4:1 | E4:2 A4:1 F#4:1", 0.54),
    // Theme: 8 bars (beats 8..40) — D -> A/C# -> Bm7 -> Gmaj7 -> D/F# -> Em7 -> A7 -> D
    ...mel(8, [
      "A4:1.5 B4:.5 A4:1 F#4:1",
      "E4:1.5 F#4:.5 A4:2",
      "D5:1.5 B4:.5 F#4:1 A4:1",
      "B4:2 G4:1 B4:1",
      "A4:1.5 F#4:.5 D4:1 A4:1",
      "G4:1.5 E4:.5 B4:2",
      "A4:1 F#4:1 E4:1 A4:1",
      "D5:2.5 A4:1.5",
    ].join(" | "), 0.62),
    // Lift / Resolve: 4 bars (beats 40..56) — G -> D/F# -> Em7 -> A7sus4
    ...mel(40, [
      "B4:1.5 D5:.5 F#5:1 D5:1",
      "A4:2 F#4:1 A4:1",
      "G4:1.5 B4:.5 E5:1 B4:1",
      "A4:3 r:1",
    ].join(" | "), 0.60),
    // Coda: 4 bars (beats 56..72) — Bm -> Gmaj7 -> A7 -> D
    ...mel(56, [
      "F#4:2 D5:1 B4:1",
      "B4:2 G4:2",
      "E4:1.5 F#4:.5 G4:1 E4:1",
      "F#4:4",
    ].join(" | "), 0.55),
  ];

  const bassNotes = bas(0, [
    "D2:4", "C#2:4",
    "D2:4", "C#2:4", "B1:4", "G1:4", "F#1:4", "E1:4", "A1:4", "D2:4",
    "G1:4", "F#1:4", "E1:4", "A1:4",
    "B1:4", "G1:4", "A1:4", "[D1 D2 A2 F#3]:4",
  ].join(" | "), 0.56);

  const accompNotes = acc(0, [
    "r:1 A2:1 D3:1 A2:1", "r:1 A2:1 E3:1 A2:1",
    "r:.5 A2:.5 D3:.5 F#3:.5 A3:.5 F#3:.5 D3:.5 A2:.5",
    "r:.5 A2:.5 C#3:.5 E3:.5 A3:.5 E3:.5 C#3:.5 A2:.5",
    "r:.5 B2:.5 D3:.5 F#3:.5 B3:.5 F#3:.5 D3:.5 B2:.5",
    "r:.5 G2:.5 B2:.5 D3:.5 G3:.5 D3:.5 B2:.5 G2:.5",
    "r:.5 F#2:.5 A2:.5 D3:.5 A3:.5 D3:.5 A2:.5 F#2:.5",
    "r:.5 E2:.5 G2:.5 B2:.5 E3:.5 B2:.5 G2:.5 E2:.5",
    "r:.5 A2:.5 C#3:.5 E3:.5 G3:.5 E3:.5 C#3:.5 A2:.5",
    "r:.5 A2:.5 D3:.5 F#3:.5 A3:.5 F#3:.5 D3:.5 r:.5",
    "r:1 B2:1 D3:1 G3:1", "r:1 A2:1 D3:1 F#3:1", "r:1 G2:1 B2:1 E3:1", "r:1 A2:1 D3:1 E3:1",
    "r:2 F#3:1 D3:1", "r:2 G3:1 D3:1", "r:2 E3:1 C#3:1", "r:4",
  ].join(" | "), 0.52);

  const stringNotes = pad(8, [
    "[D3 A3]:4", "[E3 A3]:4", "[D3 F#3]:4", "[D3 G3]:4",
    "[D3 F#3 A3]:4", "[E3 G3 B3]:4", "[C#3 G3 A3]:4", "[D3 F#3 A3]:4",
    "[D3 G3 B3]:4", "[D3 F#3 A3]:4", "[E3 G3 B3]:4", "[E3 A3]:4",
    "[D3 F#3 B3]:4", "[D3 G3 B3]:4", "[E3 G3 A3]:4", "[D3 F#3 A3]:4",
  ].join(" | "), 0.34);

  const harmony = H([
    [0, "D"], [4, "A/C#"],
    [8, "D"], [12, "A/C#"], [16, "Bm7"], [20, "Gmaj7"],
    [24, "D/F#"], [28, "Em7"], [32, "A7"], [36, "D"],
    [40, "G"], [44, "D/F#"], [48, "Em7"], [52, "A7sus4"],
    [56, "Bm"], [60, "Gmaj7"], [64, "A7"], [68, "D"],
  ]);

  return {
    title: "Clarity in Records (CiteGuard Theme in D)",
    seed: 3307,
    tail: 2.0,
    harmony,
    shortForm: citeguardTeaserScore,
    plan: {
      style: "nocturne",
      tempo: 68,
      meter: "4/4",
      phraseBars: 4,
      sections: [
        { id: "intro", bars: 2, mood: "tender", key: "D", mode: "major", melody: ["stepwise"], dyn: [0.30, 0.36], optional: true },
        { id: "theme", bars: 8, mood: "tender", key: "D", mode: "major", melody: ["hook", "stepwise"], dyn: [0.38, 0.52], repeatable: true, variations: ["octaveDouble", "thin"] },
        { id: "lift", bars: 4, mood: "hopeful", key: "D", mode: "major", melody: ["hook", "sequence"], dyn: [0.46, 0.62], repeatable: true },
        { id: "coda", bars: 4, mood: "tender", key: "D", mode: "major", melody: ["themeTransformation"], dyn: [0.38, 0.24], ending: "tail" },
      ],
    },
    parts: [
      { id: "rh", inst: "piano", role: "melody", notes: melody },
      { id: "lh", inst: "piano", role: "accomp", notes: [...bassNotes, ...accompNotes] },
      { id: "str", inst: "strings", role: "inner", notes: stringNotes, gainDb: -11, opts: { attack: 0.9, release: 1.4, bright: 0.5, width: 0.6 }, send: 1.1 },
    ],
  };
};

const citeguardTeaserScore = () => {
  const full = citeguardTheme();
  const END = 24;
  const parts = full.parts.map((pt) => ({ ...pt, notes: pt.notes.filter((n) => n.t < END && !(n.role === "melody" && n.t >= 20)) }));
  parts[0].notes.push(...line(20, "D5:3 r:1", { role: "melody", v: 0.68, bpb: BPB }));
  parts[1].notes = parts[1].notes.filter((n) => !(n.role === "bass" && n.t >= 20)).concat(bas(20, "[D2 A2 D3 F#3]:4", 0.64));
  const sections = [
    { id: "intro", bars: 2, mood: "tender", key: "D", mode: "major", melody: ["stepwise"], dyn: [0.34, 0.42] },
    { id: "theme", bars: 4, mood: "hopeful", key: "D", mode: "major", melody: ["hook"], dyn: [0.48, 0.70], ending: "tail" },
  ];
  return {
    ...full,
    title: "CiteGuard Teaser Bed",
    shortForm: undefined,
    parts,
    harmony: full.harmony.filter((c) => c.t < END),
    plan: { ...full.plan, tempo: 66, ritard: 0.8, sections },
  };
};

export default citeguardTheme;
export { citeguardTeaserScore };
