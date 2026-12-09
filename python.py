from flask import Flask,render_template,request,redirect,url_for
app=Flask(__name__)
#appliancedictionary
APPLIANCES={
    "Split AC (1.5 Ton)": 500,
    "Water Geyser": 200,
    "Refrigerator": 200,
    "Ceiling Fan": 75,
    "Washing Machine": 400,
    "LED TV": 100,
}
# Initial sample appliances
home_items = [
    {"name": "Split AC (1.5 Ton)", "watts": 500, "hours": 6.0, "qty": 1},
    {"name": "Water Geyser", "watts": 200, "hours": 1.0, "qty": 1},
    {"name": "Refrigerator", "watts": 200, "hours": 24.0, "qty": 1},
    {"name": "Ceiling Fan", "watts": 75, "hours": 8.0, "qty": 3},
]
# Sidebar & Header states controlled by Python
form_state = {"selected": "Split AC (1.5 Ton)", "hours": 6.0, "qty": 1}
settings = {"tariff": "HESCOM", "actual_bill": ""}

# Tiered Slab Calculation in Python (if-elif-else)
def calculate_slab_bill(units,tariff):
    if tariff=="HESCOM":
        if units<=50:
            return units * 4.15
        elif units <= 100:
            return (50 * 4.15) + ((units - 50) * 5.60)
        elif units <= 200:
            return (50 * 4.15) + (50 * 5.60) + ((units - 100) * 7.15)
        else:
            return (50 * 4.15) + (50 * 5.60) + (100 * 7.15) + ((units - 200) * 8.20)
    elif tariff == "HIGH":
        return units * 8.00
    else:
        return units * 4.75

@app.route("/",methods=["GET","POST"])
def index():
    if request.method=="POST":
        action=request.form.get("action")
        if "tariff" in request.form:
            settings["tariff"]=request.form.get("tariff")
        if "actual_bill" in request.form:
            settings["actual_bill"]=request.form.get("actual_bill","").strip()
        if "appliance" in request.form:
            form_state["selected"] = request.form.get("appliance")
        if request.form.get("hours"):
            form_state["hours"] = float(request.form.get("hours"))

        if action == "qty_minus":
            form_state["qty"] = max(1, form_state["qty"] - 1)
        elif action == "qty_plus":
            form_state["qty"] = min(20, form_state["qty"] + 1)
        elif action == "add":
            selected = request.form.get("appliance")
            hours = float(request.form.get("hours", 1))
            qty = int(request.form.get("qty", 1))
            form_state.update({"selected": selected, "hours": hours, "qty": qty})

            if selected == "Custom":
                name = request.form.get("custom_name", "").strip() or "Custom Appliance"
                watts = int(request.form.get("custom_watts") or 100)
            else:
                name = selected
                watts = APPLIANCES[selected]

            home_items.append({
                "name": name,
                "watts": watts,
                "hours": hours,
                "qty": qty
            })

        elif action and action.startswith("delete_"):
            idx = int(action.split("_")[1])
            if 0 <= idx < len(home_items):
                home_items.pop(idx)
        elif action=="clear":
            home_items.clear()

        return redirect(url_for("index"))

    # Compute kWh, slab bill, and bar chart widths
    total_units=0.0
    computed=[]
    for idx,item in enumerate(home_items):
        units = (item["watts"] * item["hours"] * item["qty"] * 30) / 1000
        total_units += units
        computed.append({
            "idx": idx,
            "label": f"{item['qty']}x {item['name']}" if item["qty"] > 1 else item["name"],
            "short_name": item["name"].split(" (")[0],
            "watts": item["watts"],
            "hours": item["hours"],
            "units": round(units, 1),
        })
    total_bill=calculate_slab_bill(total_units,settings["tariff"])

    for row in computed:
            share = (row["units"] / total_units) if total_units > 0 else 0
            row["cost"] = round(total_bill * share)

    computed.sort(key=lambda x: x["cost"], reverse=True)
    max_cost = computed[0]["cost"] if computed else 1
    for row in computed:
        row["bar_pct"] = max(6, round((row["cost"] / max_cost) * 100)) if max_cost > 0 else 0

    top_consumer = "—"
    tip_text = "Add appliances on the left to identify your biggest energy consumer."
    if computed and total_bill > 0:
        top = computed[0]
        share_pct = round((top["cost"] / total_bill) * 100)
        top_consumer= f"{top['short_name']} ({share_pct}%)"
        save_1hr = round((top["watts"] * 30 / 1000) * 7.15)
        tip_text = f"{top['short_name']} drives {share_pct}% of your bill. Cutting usage by 1 hr/day saves ~Rs{save_1hr}/month."

    bill_diff_msg = "Enter actual bill above to compare"
    bill_diff_color = "#94a3b8"
    if settings["actual_bill"].isdigit() and int(settings["actual_bill"]) > 0:
        diff = int(settings["actual_bill"]) - round(total_bill)
        if diff > 0:
            bill_diff_msg = f"▲ ₹{diff:,} higher than estimate"
            bill_diff_color = "#f87171"
        elif diff < 0:
            bill_diff_msg = f"▼ ₹{abs(diff):,} lower than estimate"
            bill_diff_color = "#34d399"
        else:
            bill_diff_msg = "✓ Matches your estimate!"
            bill_diff_color = "#38bdf8"


    return render_template(
            "index.html",
            appliances=APPLIANCES,
            form_state=form_state,
            settings=settings,
            items=computed,
            total_bill=round(total_bill),
            total_units=round(total_units, 1),
            top_consumer=top_consumer,
            tip_text=tip_text,
            bill_diff_msg=bill_diff_msg,
            bill_diff_color=bill_diff_color,
        )


if __name__ == "__main__":
    app.run(debug=True,port=5001)
