# Guided MATTopo pilot

Work from the lab root with the [Phase 2 environment](../phase2/README.md), including the native Release homology and intersection checkers. To recover inputs on a fresh checkout, extract the nine specimen archives and `inputs.zip` from `benchmarks/phase2/archives` at the repository root, preserving member paths. The case records reference the versioned Phase 0 OBJ files and the archived smooth and ridged plates.

```powershell
python experiments/guided/run.py --jobs 4
python experiments/guided/score.py --jobs 4
python experiments/guided/run.py --jobs 3 --output runs/guided-pilot-v1-repeat
python experiments/guided/evidence.py --repeat runs/guided-pilot-v1-repeat
python experiments/guided/figures.py
python experiments/guided/publish_trial.py
python experiments/guided/publish_report.py
```

The result records retain each validation attempt and the achieved vertex count. Local locks can stop contractions above budget. The guard verifies endpoint triangles, abstract topology and the required ring and pelvis openings. Run `python experiments/guided/evidence.py` to verify the portable archive independently. The [paired measurements](../../benchmarks/guided-pilot/results.json) include simulated mark origins, input fingerprints, both fidelity grids and timing.

The click uses a local cotangent bi-Laplacian solve with fixed exterior and inward-only displacement along original normals. This implementation uses the existing SciPy operators. For the underlying approach, see the [CGAL documentation on surface fairing](https://doc.cgal.org/latest/PMP_Remeshing/index.html).

## Blind operator trial

Open the [local trial](http://127.0.0.1:63371/guided-input/). To serve a fresh atlas, run `python -m http.server 63371 --bind 127.0.0.1 --directory runs/phase1-web-site/dist` from the repository root after publishing. Only raised geometry is exposed by the trial. Select Inspect to rotate and Mark to click the bump or trace the ridge. Accept or choose **Cannot identify**. Download the nine decisions before closing the trial. The timer measures visible time for each decision.

Use a fresh output directory per operator. Copy the automatic controls from the measured batch, then run and score the session.

```powershell
$trialRoot = 'runs/guided-operator-01'
Copy-Item runs/guided-pilot-v1 $trialRoot -Recurse
python experiments/guided/run.py --operator "$env:USERPROFILE/Downloads/guided-marks.json" --output $trialRoot
python experiments/guided/score.py --root $trialRoot --arm operator
```

The session’s `operator-scores.json` includes skips and active seconds. Browser smoke-test timings are excluded from operator measurements. [Illustrated results](../../docs/guided-pilot.md)
