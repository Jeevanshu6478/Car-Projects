from flask import Flask, render_template, request, url_for
import pandas as pd
import os

app = Flask(__name__)

BASE = os.path.dirname(__file__)
CARS_CSV = os.path.join(BASE, "cars.csv")
FACTS_CSV = os.path.join(BASE, "brand_facts.csv")
IMAGES_DIR = os.path.join(BASE, "static", "images")

# load CSVs
if not os.path.exists(CARS_CSV):
    raise FileNotFoundError("cars.csv missing in project folder.")
cars_df = pd.read_csv(CARS_CSV, dtype=str).fillna("")
cars_df.columns = cars_df.columns.str.strip().str.lower()

req = {"brand", "model", "year", "fuel", "e20"}
if not req.issubset(set(cars_df.columns)):
    raise ValueError(f"cars.csv must include columns: {req}. Found: {list(cars_df.columns)}")

cars_df["brand_norm"] = cars_df["brand"].str.strip().str.lower()
cars_df["model_norm"] = cars_df["model"].str.strip().str.lower()
cars_df["fuel_norm"] = cars_df["fuel"].str.strip().str.lower()

def safe_int(v):
    try: 
        return int(str(v).strip())
    except: 
        return None
cars_df["year_int"] = cars_df["year"].map(safe_int)

cars_df["e20_flag"] = cars_df["e20"].str.strip().str.lower().isin({"yes","y","true","1"})

# brand facts
brand_facts = {}
if os.path.exists(FACTS_CSV):
    facts_df = pd.read_csv(FACTS_CSV, dtype=str).fillna("")
    facts_df.columns = facts_df.columns.str.strip().str.lower()
    fact_col = "facts" if "facts" in facts_df.columns else ("fact" if "fact" in facts_df.columns else None)
    if fact_col:
        for _, r in facts_df.iterrows():
            b = str(r.get("brand","")).strip().lower()
            f = str(r.get(fact_col,"")).strip()
            if b: brand_facts[b] = f

# models by brand
models_by_brand = {}
for b in sorted(cars_df["brand_norm"].unique()):
    rows = cars_df[cars_df["brand_norm"] == b]
    models = []
    for v in rows["model"].tolist():
        if v not in models:
            models.append(v)
    models_by_brand[b] = models

unique_years = sorted({y for y in cars_df["year_int"].unique() if y is not None})

@app.route("/", methods=["GET"])
def index():
    brands = [b for b in sorted(set(cars_df["brand"].tolist()))]
    models_by_brand_client = {k: models_by_brand[k] for k in models_by_brand}
    return render_template(
        "index.html",
        brands=brands,
        models_by_brand=models_by_brand_client,
        fuels=["Petrol", "Hybrid", "Diesel"],   # 🔥 hardcoded clean list
        years=sorted(unique_years)
    )

@app.route("/check", methods=["POST"])
def check():
    name = request.form.get("name","").strip()
    brand = request.form.get("brand","").strip()
    model = request.form.get("model","").strip()
    year_raw = request.form.get("year","").strip()
    fuel = request.form.get("fuel","").strip()
    transmission = request.form.get("transmission","").strip()

    b_norm, m_norm, f_norm = brand.lower(), model.lower(), fuel.lower()
    try: 
        year_int = int(year_raw)
    except: 
        year_int = None

    errors = []
    if not brand: errors.append("Brand required.")
    if not model: errors.append("Model required.")
    if year_int is None: errors.append("Valid year required.")
    if not fuel: errors.append("Fuel required.")

    if errors:
        return render_template("result.html",
                               status="error", title="Validation error",
                               message=" • ".join(errors),
                               name=name, brand=brand, model=model, year=year_raw, fuel=fuel, transmission=transmission,
                               e20_status=None, brand_fact=None, brand_image=None, awareness_image=None, highlight=None)

    # Diesel rule: all diesel cars are not compliant
    if f_norm == "diesel":
        brand_fact = brand_facts.get(b_norm)
        brand_image = f"{brand.lower()}.png" if os.path.exists(os.path.join(IMAGES_DIR, f"{brand.lower()}.png")) else None
        return render_template("result.html",
                               status="fail", title="Not E20 compliant",
                               message="Diesel vehicles are not E20 compliant as E20 fuel is a petrol-ethanol blend.",
                               name=name, brand=brand, model=model, year=year_int, fuel=fuel, transmission=transmission,
                               e20_status="No", brand_fact=brand_fact, brand_image=brand_image, awareness_image=None, highlight=None)

    # Check in CSV
    subset = cars_df[
        (cars_df["brand_norm"] == b_norm) &
        (cars_df["model_norm"] == m_norm) &
        (cars_df["year_int"] == year_int) &
        (cars_df["fuel_norm"] == f_norm)
    ]

    brand_fact = brand_facts.get(b_norm)
    brand_image = f"{brand.lower()}.png" if os.path.exists(os.path.join(IMAGES_DIR, f"{brand.lower()}.png")) else None
    awareness_image = None
    highlight = None

    if not subset.empty:
        row = subset.iloc[0]
        compliant = bool(row["e20_flag"])
        e20_status = "Yes" if compliant else "No"
        status = "pass" if compliant else "fail"
        title = "E20 Compliant ✅" if compliant else "Not E20 Compliant ❌"
        message = f"Your {row['brand']} {row['model']} ({year_int}, {row['fuel']}) is {('E20 compliant' if compliant else 'not E20 compliant')}."

        # special rules
        if b_norm == "skoda" and compliant:
            awareness_image = "facts_skoda.jpg"
            awareness_title = "According to Skoda India, this is the information for E20 compatibility:"
        if b_norm == "honda":
            highlight = "✨ Honda has been producing E20-compliant cars since 2009 — leading the way in ethanol-ready vehicles!"

        return render_template("result.html",
                               status=status, title=title, message=message,
                               name=name, brand=row['brand'], model=row['model'], year=year_int, fuel=row['fuel'], transmission=transmission,
                               e20_status=e20_status, brand_fact=brand_fact, brand_image=brand_image, awareness_image=awareness_image, highlight=highlight)

    # Not found => fail
    return render_template("result.html",
                           status="fail", title="Not E20 compliant",
                           message="Your car is not E20 compliant.",
                           name=name, brand=brand, model=model, year=year_int, fuel=fuel, transmission=transmission,
                           e20_status="No", brand_fact=brand_fact, brand_image=brand_image, awareness_image=None, highlight=None)

if __name__ == "__main__":
    app.run(debug=True)
