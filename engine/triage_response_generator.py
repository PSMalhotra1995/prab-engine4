import re
from typing import Tuple, List
from .rules_engine import RulesConfig

def _find_first(text: str, keys: List[str]) -> str:
    for k in keys:
        if k.lower() in text.lower():
            return k
    return ""

def _has(text: str, phrase: str) -> bool:
    return phrase.lower() in text.lower()

def parse_core_fields(raw: str, rules: RulesConfig) -> dict:
    d = {k["key"]: "" for k in rules.summary_framework["fields"]}
    # Age/Gender rough heuristic
    m = re.search(r"""\b(\d{1,3})\s*(?:year|yr)?\s*old\b|\b(\d{1,3})\s*[MF]\b""", raw, re.I)
    if m:
        num = [g for g in m.groups() if g]
        if num:
            d["age_gender"] = f"{num[0]}?"

    # Presenting complaint block
    pres = re.split(r"presenting\s*complaint[:\-]", raw, flags=re.I)
    if len(pres) > 1:
        d["presenting"] = pres[1].split("\n\n")[0].strip()

    # PMH
    pmh = re.split(r"past\s*medical\s*history[:\-]", raw, flags=re.I)
    if len(pmh) > 1:
        d["pmh"] = pmh[1].split("\n\n")[0].strip()

    # Meds (MH) — only pick relevant agents if present
    mh = re.split(r"drug\s*history.*?[:\-]|medications[:\-]", raw, flags=re.I)
    meds = mh[1].split("\n\n")[0].strip() if len(mh) > 1 else ""
    relevant = []
    if re.search(r"\b(aspirin|clopidogrel|warfarin|rivaroxaban|apixaban|edoxaban|dabigatran)\b", meds, re.I):
        antiplatelet = re.findall(r"\b(aspirin|clopidogrel)\b", meds, re.I)
        anticoag = re.findall(r"\b(warfarin|rivaroxaban|apixaban|edoxaban|dabigatran)\b", meds, re.I)
        parts = []
        if antiplatelet:
            parts.append("antiplatelet")
        if anticoag:
            parts.append("anticoagulant")
        relevant.append("/".join(parts))
    if re.search(r"\b(dex|dexamethasone|steroid|pred)\b", meds, re.I):
        relevant.append("steroids")
    if re.search(r"\b(levetiracetam|keppra|lamotrigine|sodium valproate|phenytoin)\b", meds, re.I):
        relevant.append("antiepileptic")
    d["mh"] = ", ".join(relevant) if relevant else "None relevant"

    # SH / baseline
    sh = re.split(r"social.*?history.*?[:\-]|functional\s*baseline[:\-]", raw, flags=re.I)
    if len(sh) > 1:
        d["sh"] = sh[1].split("\n\n")[0].strip()

    # Exam
    exam = re.split(r"examination.*?[:\-]|current\s*examination\s*findings[:\-]", raw, flags=re.I)
    if len(exam) > 1:
        d["exam"] = exam[1].split("\n\n")[0].strip()

    # Imaging
    imaging = re.split(r"imaging\s*report[:\-]|imaging\s*key\s*findings[:\-]|ct\s*head[:\-]|mri\s*head[:\-]|mri\s*spine[:\-]", raw, flags=re.I)
    if len(imaging) > 1:
        # last chunk may be too long; keep first paragraph
        blob = imaging[-1].strip()
        d["imaging"] = blob.split("\n\n")[0].strip()

    return d

def build_structured_summary(raw: str, rules: RulesConfig) -> str:
    fields = parse_core_fields(raw, rules)

    lines = []
    # Age/Gender line is optional label-less
    if fields.get("age_gender"):
        lines.append(f"{fields['age_gender']}" )
    # Presenting
    if fields.get("presenting"):
        lines.append(f"- {fields['presenting']}")
    # PMH/MH/SH
    if fields.get("pmh"): lines.append(f"- PMH- {fields['pmh']}")
    if fields.get("mh"):  lines.append(f"- MH- {fields['mh']}")
    if fields.get("sh"):  lines.append(f"- SH- {fields['sh']}")
    # Exam
    if fields.get("exam"): lines.append(f"- O/e- {fields['exam']}")
    # Imaging
    if fields.get("imaging"): lines.append(f"- Imaging- {fields['imaging']}")

    return "\n".join(lines).strip()

def needs_query_for_pvbs(raw: str) -> bool:
    # ask if CES-like words
    return bool(re.search(r"saddle|incontinence|urinary|retent|cauda\s*equina", raw, re.I)) and not re.search(r"post\s*void|pvbs|bladder\s*scan", raw, re.I)

def needs_neuro_exam_detail(raw: str) -> bool:
    return bool(re.search(r"spine|radicul|weakness|numbness|myelopathy|foot\s*drop|cauda\s*equina", raw, re.I)) and not re.search(r"power|myotome|dermatome", raw, re.I)

def needs_wound_query(raw: str) -> bool:
    return bool(re.search(r"craniotomy|decompress|burr\s*hole|post\s*op|foramen\s*magnum|VP\s*shunt|craniectomy|surgery", raw, re.I))

def needs_labs_for_possible_op(raw: str) -> bool:
    return bool(re.search(r"subdural|evacuation|decompress|craniectomy|evac|ICH|haemorrhage|hematoma", raw, re.I))

def has_radiology_report(raw: str) -> bool:
    return bool(re.search(r"imaging\s*report|conclusion|impression|report\s*:\s*|ct\s*head|mri", raw, re.I))

def build_plan(raw: str, rules: RulesConfig) -> str:
    # Determine concise queries first
    queries = []
    if not has_radiology_report(raw):
        queries.append(rules.queries["link_imaging"])
    if needs_neuro_exam_detail(raw):
        queries.append(rules.queries["neuro_exam"])
    if needs_query_for_pvbs(raw):
        queries.append(rules.queries["pvbs"])
    if needs_wound_query(raw):
        queries.append(rules.queries["wound_infection"])
    if needs_labs_for_possible_op(raw):
        queries.append(rules.queries["basic_labs"])

    # Build actionable plan skeleton depending on patterns
    plan_lines = []
    # Add any queries first
    plan_lines.extend(queries)

    # High-level routing/actions (examples; minimal & neutral)
    text = raw.lower()
    img = raw.lower()

    # Head injury small SDH without mass effect -> local management
    if re.search(r"subdural|sdh", img) and re.search(r"\b(3\s*mm|4\s*mm|5\s*mm|6\s*mm)\b", img) and not re.search(r"midline\s*shift|mass\s*effect|15\s*mm|25\s*mm|1\.5\s*cm", img):
        plan_lines.append(rules.plan_blocks["local_manage"])
        plan_lines.append(rules.plan_blocks["no_nsgy"])
        # Antithrombotics neutral hold line if anticoag keywords in text
        if re.search(r"aspirin|clopidogrel|warfarin|rivaroxaban|apixaban|edoxaban|dabigatran", text):
            plan_lines.append(rules.plan_blocks["hold_antithrombotics"])

    # Possible tumour / mass → neuro-oncology MDT
    if re.search(r"mass\s*lesion|ring\s*enhancing|metastatic|glioma|meningioma|tumour|tumor", img):
        plan_lines.append(rules.plan_blocks["refer_neuro_oncology_mdt"])

    # Aneurysm → neurovascular MDT
    if re.search(r"aneurysm|aneurysmal|mca\s*bifurcation|basilar", img):
        plan_lines.append(rules.plan_blocks["refer_neurovascular_mdt"])

    # Spine radiculopathy without CES evidence → local MSK + neurology if exam/imaging mismatch
    if re.search(r"lumbar|radicul|disc\s*protrusion|foraminal", img) and not re.search(r"cauda\s*equina|severe\s*stenosis|retention|saddle", text):
        plan_lines.append("Local MSK pathway")
        # If mismatch implied
        if re.search(r"reduced\s*sensation\s*all\s*dermatomes|non\-dermatomal", text):
            plan_lines.append("Please seek local neurology input")

    # CES suspected but no compressive imaging
    if re.search(r"cauda\s*equina", text) and not re.search(r"compression|compressive", img):
        plan_lines.append(rules.plan_blocks["mri_whole_spine"])

    # MSCC default
    if re.search(r"metastatic\s*spinal\s*cord\s*compression|mscc", text):
        plan_lines.append(rules.plan_blocks["refer_mscc"])

    # Ensure no forbidden phrases
    forbid = set(rules.language["forbid"])
    cleaned = []
    for line in plan_lines:
        bad = any(f.lower() in line.lower() for f in forbid)
        if not bad and line.strip():
            cleaned.append(line.strip())

    # Deduplicate while keeping order
    final = []
    seen = set()
    for ln in cleaned:
        if ln not in seen:
            seen.add(ln)
            final.append(ln)

    if not final:
        # Always return something
        final.append("Please upload the formal radiology report (and ensure images are linked)."
        )

    return "\n".join(final)
