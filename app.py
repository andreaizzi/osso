import os
from flask import Flask, render_template, request
from osso import evaluate_tax_system, load_json_file, set_nested

app = Flask(__name__)

RULES_FOLDER = "rules"

def get_available_rules():
    rules = []
    if not os.path.exists(RULES_FOLDER):
        return []
    
    # ordino i file in ordine decrescente per avere i più recenti in alto
    for filename in sorted(os.listdir(RULES_FOLDER), reverse=True):
        if filename.endswith(".json"):
            filepath = os.path.join(RULES_FOLDER, filename)
            try:
                data = load_json_file(filepath)
                name = data.get("metadata", {}).get("name", filename)
                rules.append({"filename": filename, "name": name}) # dict rules contiene filename e nome leggibile da passare a frontend
            except Exception:
                continue
    return rules

def get_system_inputs(filename):
    try:
        filepath = os.path.join(RULES_FOLDER, filename)
        tax_system = load_json_file(filepath)
        inputs_dict = tax_system.get("inputs", {})
        print("Loaded inputs for", filename, ":", inputs_dict)
        return inputs_dict.get("required", []) + inputs_dict.get("optional", []) # lista di tutti i campi di input per il file selezionato
    except Exception:
        return []

@app.template_filter("currency")
def currency_filter(value):
    try:
        return f"€ {float(value):,.2f}"
    except (ValueError, TypeError):
        return "€ 0.00"

@app.template_filter("remove_prefix")
def remove_prefix_filter(value, prefix):
    if value.startswith(prefix):
        return value[len(prefix) :]
    return value

@app.route("/")
def index():
    available_rules = get_available_rules()
    
    # seleziona il JSON come default
    selected_filename = request.args.get('rule_file')
    if not selected_filename and available_rules:
        selected_filename = available_rules[0]['filename']
    
    inputs = get_system_inputs(selected_filename)

    return render_template(
        "index.html", 
        rules_files=available_rules, 
        selected_file=selected_filename, 
        inputs=inputs
    )

@app.route("/get-inputs")
def get_inputs():
    """endpoint per aggiornare gli input quando si cambia il file delle tax rules."""
    filename = request.args.get('rule_file')
    inputs = get_system_inputs(filename)
    return render_template("components/inputs.html", inputs=inputs)

@app.route("/calculate", methods=["POST"])
def calculate():
    filename = request.form.get("rule_file")
    if not filename:
        return "<div class='text-red-500'>Error: No tax rules file selected.</div>"

    filepath = os.path.join(RULES_FOLDER, filename)
    
    try:
        tax_system = load_json_file(filepath)
    except FileNotFoundError:
        return f"<div class='text-red-500'>Error: Rules file {filename} not found.</div>"

    print("Form raw:", request.form)
    
    try:
        worker_data = {} 
        inputs_dict = tax_system.get("inputs", {})
        inputs = inputs_dict.get("required", []) + inputs_dict.get("optional", [])

        for field in inputs:
            path = field["path"] # es. "input.worker.contract_type"
            form_key = path # il nome del campo nel form HTML corrisponde al path

            # valore raw dal form
            raw_value = request.form.get(form_key)

            # tipo del campo
            field_type = field.get("type")
            parsed_value = None

            if field_type == "boolean":
                # il valroe del checkbox è "on" se è selezionato
                parsed_value = raw_value == "on"
            elif field_type == "number":
                if raw_value: # se c'è un numero
                    parsed_value = float(raw_value)
                else:
                    # altrimenti uso il default (oppure 0)
                    parsed_value = field.get("default", 0)
            else:
                # stringhe e altri tipi
                parsed_value = raw_value
                if not parsed_value and "default" in field:
                    parsed_value = field["default"]

            # attualmente il path è nel formato "input.x.y"
            # dato che evaluate_tax_system si aspetta solo "x.y", rimuoviamo il prefisso "input."
            internal_path = path.replace("input.", "", 1)
            set_nested(worker_data, internal_path, parsed_value) # uso set_nested per popolare worker_data tramite dot notation

        computed_results = evaluate_tax_system(tax_system, worker_data)
        rules = tax_system.get("rules", [])

        return render_template(
            "components/results.html",
            results=computed_results,
            input=worker_data,
            rules=rules,
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"<div class='p-4 bg-red-100 text-red-700 rounded'>Calculation Error: {str(e)}</div>"

if __name__ == "__main__":
    app.run(debug=True, port=5000)