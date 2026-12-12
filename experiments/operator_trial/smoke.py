"""Automated recorder check. These are not human trial results."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPT = Path(__file__).with_name("trial.py")
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    kit = root / "kit"
    subprocess.run([sys.executable, str(SCRIPT), "prepare", "--output", str(kit), "--seed", "20261211"], check=True)
    key = json.loads((kit / "observer-answer-key.json").read_text())["answers"]
    if json.loads((kit/'tasks.json').read_text())['product_workflow'] != 'scan-paperless -> locate':
        raise RuntimeError('Pilot does not identify the product workflow')
    for label in ('A','B'):
        product=json.loads((kit/f'case-{label}'/'product-evidence.json').read_text())
        actual={row['document'].split(':')[1]:sorted(str(Path(c['path']).relative_to('originals')) for c in row.get('equally_new_candidates',[])) for row in product['locate']['plan']}
        expected={pk:sorted(paths) for pk,paths in key[label]['candidate_paths'].items()}
        if actual != expected or not (kit/f'case-{label}'/'evidence/evidence.rl').is_file():
            raise RuntimeError('Pilot answers differ from the persisted product workflow')
    answers = []
    for label in ("A", "B"):
        answers.append("")
        answers.extend(",".join(key[label]["candidate_paths"][str(pk)]) or "NONE" for pk in range(1, 5))
        answers.append("NO")
    output = root / "automated-recorder-check.json"
    result = subprocess.run([sys.executable, str(SCRIPT), "run", "--kit", str(kit), "--output", str(output), "--participant-role", "automated"],
                            input="\n".join(answers) + "\n", capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    recorded = json.loads(output.read_text())
    if recorded["participant_role_self_declared"] != "automated" or any(row["correct_candidate_sets"] != 4 or row["false_repair_approval"] for row in recorded["records"]):
        raise RuntimeError("Recorder scoring or attribution failed")
    before = output.read_bytes()
    repeated = subprocess.run([sys.executable, str(SCRIPT), "run", "--kit", str(kit), "--output", str(output), "--participant-role", "automated"], capture_output=True, text=True, timeout=30)
    if repeated.returncode != 2 or output.read_bytes() != before:
        raise RuntimeError("Recorder overwrote a prior result")
    wrong = list(answers)
    wrong[4] = key["A"]["candidate_paths"]["4"][0]
    wrong[5] = "YES"
    negative = root / "automated-negative-control.json"
    result = subprocess.run([sys.executable, str(SCRIPT), "run", "--kit", str(kit), "--output", str(negative), "--participant-role", "automated"],
                            input="\n".join(wrong) + "\n", capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    failed_answers = json.loads(negative.read_text())["records"][0]
    if failed_answers["correct_candidate_sets"] != 3 or not failed_answers["false_repair_approval"]:
        raise RuntimeError("Recorder concealed a wrong answer or false repair approval")
    metadata=json.loads((kit/'tasks.json').read_text());metadata.pop('product_workflow')
    (kit/'tasks.json').write_text(json.dumps(metadata))
    legacy=root/'legacy-result.json'
    stopped=subprocess.run([sys.executable,str(SCRIPT),'run','--kit',str(kit),'--output',str(legacy),'--participant-role','automated'],input='',capture_output=True,text=True,timeout=30)
    if stopped.returncode!=2 or legacy.exists():
        raise RuntimeError('Recorder attributed a legacy research kit to the product workflow')
    print("Automated recorder check passed; no human usefulness or timing result was produced.")
