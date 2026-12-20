export const cameras = [
  {
    "name": "iWildCam",
    "setup": "Three fine-tuned networks, 800 capture events and 10 species. The test events came from familiar locations.",
    "lift": 10.73,
    "cost": 0.21,
    "detail": "The same models won in 52 of 60 paired decisions. A rule using only the location scored 82.50% on this sample."
  },
  {
    "name": "Snapshot Serengeti",
    "setup": "Six checkpoints from three networks. Each of 60 locations contributed all three species in equal numbers. We held out 30 locations for testing.",
    "lift": 24.81,
    "cost": 2.78,
    "detail": "Test accuracy averaged 68.98% after clean selection and 66.20% after exposed selection. One of the three initial seeds drove 90% of the gap. Three more seeds gave a signed cost of +3.15 points. All six seeds share one site split and a fixed tie order."
  }
] as const;
