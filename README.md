# P.R.A.B. — Predictive Referral Analysis for Brain & Spine

A minimal Streamlit web app that turns pasted neurosurgical referrals into registrar-style triage outputs using
the PRAB rules you defined.

## What it does
- Redacts direct personal identifiers from pasted referrals (best-effort).
- Generates a concise **structured summary** (your mandated framework).
- Detects **missing critical information** and asks for **short, pointed clarifications** only.
- Produces a registrar-style **Plan** with **actionable steps only** — no explanations, no “if/then”, no safety-netting, no escalation boilerplate.
- Applies DGH/CUH **pathways**, **local spine coverage**, and CUH **MDTs** (Neuro-oncology, Spine, Skull base, Pituitary, Neurovascular).
- Avoids advice on anticoagulation beyond your neutral line when relevant.
- Honors your ruleset consistently and allows **post-deployment rule updates** via `config/rules.yaml`.

## Run locally
1. Create a virtual env (optional) and install requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. (Optional) Set your OpenAI API key if you want LLM-refinement on top of the deterministic rules:
   ```bash
   export OPENAI_API_KEY="sk-..."
   ```
3. Start the app:
   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Cloud
- Push this folder to a public GitHub repo.
- Create a new Streamlit app pointing to `app.py`.
- Add your `OPENAI_API_KEY` in Streamlit **Secrets** (Settings → Secrets).

## Updating rules after deployment
- Edit `config/rules.yaml` in GitHub (or in the app using the Rules editor if exposed later).
- Reload the app. The engine hot-reloads the rules on each run.

---

Designed by **Mr Malhotra**.
