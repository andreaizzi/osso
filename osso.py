#!/usr/bin/env python3
"""
Osso è un parser generico per definizioni di regole fiscali basate su JSON.
Calcola il salario netto a partire dal salario lordo (RAL) in base a regole fiscali dichiarative.

python osso.py <tax_rules.json> <worker_data.json>
"""

import json
import re
import sys
from typing import Any, Optional


def get_nested(data: dict, path: str) -> Any:
    parts = path.split(".")  # path è una stringa in dot notation
    current = data

    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]  # entro nella chiave successiva
        else:
            return None

    return current


def set_nested(data: dict, path: str, value: Any) -> None:
    parts = path.split(".")
    current = data

    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        current = current[part]

    current[parts[-1]] = value


# crea una copia profonda di un dict o di una lista
def deep_copy(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: deep_copy(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [deep_copy(item) for item in obj]
    return obj


class Context:
    # classe che mantiene il contesto di valutazione
    # supporta accesso tramite dot notation (es. 'input.worker.contract_type')

    def __init__(self, input_data: dict):
        self._data = {"input": input_data, "computed": {}}
        self._temp = {}  # variabili temporanee per calcoli intermedi

    def get(self, path: str) -> Any:
        if path.startswith("_"):  # var temporanee
            return self._temp.get(path)
        return get_nested(self._data, path)

    def set(self, path: str, value: Any) -> None:
        if path.startswith("_"):
            self._temp[path] = value
        else:
            set_nested(self._data, path, value)

    # pulisce variabili temporanee
    def clear_temp(self) -> None:
        self._temp.clear()

    # restituisce tutte le variabili calcolate
    def get_computed(self) -> dict:
        return self._data.get("computed", {})


def evaluate_expression(expr: Any, ctx: Context) -> float:

    # numero semplice
    if isinstance(expr, (int, float)):
        return float(expr)

    # booleano
    if isinstance(expr, bool):
        return 1.0 if expr else 0.0

    # gli unici tipi validi sono dict, numeri e booleani
    if not isinstance(expr, dict):
        raise ValueError(f"Tipo di espressione non valido: {type(expr)}")

    # Reference (variabile) es: {"ref": "input.ral"}
    if "ref" in expr:
        value = ctx.get(expr["ref"])  # prendo il valore della variabile dal contesto
        if value is None:
            print(f"Reference '{expr['ref']}' not found, defaulting to 0")
            return 0.0
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        return float(value)

    # percentuale: {"percentage": {"rate": 9.19, "of": {...}}}
    if "percentage" in expr:
        rate = evaluate_expression(expr["percentage"]["rate"], ctx)
        base = evaluate_expression(expr["percentage"]["of"], ctx)
        return base * (rate / 100.0)

    # condizioni: {"if": {"condition": ..., "then": ..., "else": ...}}
    if "if" in expr:
        condition = evaluate_expression(expr["if"]["condition"], ctx)
        if condition != 0:  # true
            return evaluate_expression(expr["if"]["then"], ctx)
        else:
            return evaluate_expression(expr["if"]["else"], ctx)

    # quando abbiamo un'operazione abbiamo: {"op": "add", "args": [...]}
    # args è una lista di espressioni da valutare in base a "op"
    if "op" in expr:
        return _evaluate_operator(expr["op"], expr.get("args", []), ctx)

    raise ValueError(f": {expr}")


def _evaluate_operator(op: str, args: list, ctx: Context) -> float:

    # valuta tutti gli argomenti ricorsivamente
    evaluated = [evaluate_expression(arg, ctx) for arg in args]

    # operatori aritmetici (simile a MathJSON)
    if op == "add":
        return sum(evaluated)
    if op == "sub":
        return evaluated[0] - evaluated[1]
    if op == "mul":
        result = 1.0
        for v in evaluated:
            result *= v
        return result
    if op == "div":
        if evaluated[1] == 0:
            return 0.0
        return evaluated[0] / evaluated[1]
    if op == "mod":
        return evaluated[0] % evaluated[1]
    if op == "pow":
        return evaluated[0] ** evaluated[1]
    if op == "neg":
        return -evaluated[0]

    # Funzioni aggregate
    if op == "min":
        return min(evaluated)
    if op == "max":
        return max(evaluated)
    if op == "sum":
        return sum(evaluated)
    if op == "avg":
        return sum(evaluated) / len(evaluated) if evaluated else 0.0
    if op == "abs":
        return abs(evaluated[0])
    if op == "round":
        return round(evaluated[0])
    if op == "floor":
        return float(int(evaluated[0]))

    # opewratori per il confronto (ritorna 1.0 per true, 0.0 per false)
    if op == "eq":
        return 1.0 if evaluated[0] == evaluated[1] else 0.0
    if op == "ne":
        return 1.0 if evaluated[0] != evaluated[1] else 0.0
    if op == "gt":
        return 1.0 if evaluated[0] > evaluated[1] else 0.0
    if op == "gte":
        return 1.0 if evaluated[0] >= evaluated[1] else 0.0
    if op == "lt":
        return 1.0 if evaluated[0] < evaluated[1] else 0.0
    if op == "lte":
        return 1.0 if evaluated[0] <= evaluated[1] else 0.0

    raise ValueError(f"Operatore non valido: {op}")


def evaluate_conditions(condition_group: dict, ctx: Context) -> bool:
    # condition_group: dict con 'logic' e 'rules'

    logic = condition_group.get("logic", "all")
    rules = condition_group.get("rules", [])

    results = []
    for rule in rules:
        if "rules" in rule:  # gruppo di condizioni dentro un altro
            results.append(evaluate_conditions(rule, ctx))
        else:  # singola condizione
            results.append(_evaluate_single_condition(rule, ctx))

    if logic == "all":
        return all(results)
    elif logic == "any":
        return any(results)
    elif logic == "none":
        return not any(results)

    raise ValueError(f"operatore non valido: {logic}")


def _evaluate_single_condition(condition: dict, ctx: Context) -> bool:
    field = condition["field"]
    operator = condition["operator"]
    value = condition.get("value")

    field_value = ctx.get(field)

    if operator == "eq":
        return field_value == value
    if operator == "ne":
        return field_value != value
    if operator == "gt":
        return field_value is not None and field_value > value
    if operator == "gte":
        return field_value is not None and field_value >= value
    if operator == "lt":
        return field_value is not None and field_value < value
    if operator == "lte":
        return field_value is not None and field_value <= value
    if operator == "in":
        return field_value in value
    if operator == "not_in":
        return field_value not in value
    if operator == "between":
        return field_value is not None and value[0] <= field_value <= value[1]
    if operator == "exists":
        return field_value is not None
    if operator == "not_exists":
        return field_value is None
    if operator == "matches":
        return field_value is not None and re.match(value, str(field_value)) is not None

    raise ValueError(f"operatore non valido: {operator}")


def evaluate_calculation(calc: dict, ctx: Context) -> float:
    calc_type = calc.get("type")

    if calc_type == "formula":
        return evaluate_expression(calc["value"], ctx)

    if calc_type == "ranged":
        return _evaluate_ranges(calc, ctx)

    if calc_type == "compound":
        return _evaluate_compound(calc, ctx)

    raise ValueError(f"calc_type non valido: {calc_type}")


def _evaluate_ranges(calc: dict, ctx: Context) -> float:
    mode = calc["mode"]
    base_value = evaluate_expression(calc["base"], ctx)
    ranges = calc["ranges"]

    # un range può essere "progressive" o "tiered"
    # - progressive: ogni fascia si applica alla porzione di reddito che rientra in quella fascia
    # - tiered: si applica solo una fascia, cioè quella in cui base_value

    if mode == "progressive":
        return _evaluate_progressive(ranges, base_value, ctx)
    elif mode == "tiered":
        return _evaluate_tiered(ranges, base_value, ctx)

    raise ValueError(f"range mode non valido: {mode}")


def _evaluate_progressive(ranges: list, value: float, ctx: Context) -> float:
    # progressive: ogni fascia si applica alla porzione di reddito che rientra in quella fascia

    total = 0.0
    remaining = value
    for range in ranges:
        range_from = range["from"]
        range_to = range["to"] if range["to"] is not None else float("inf")
        range_size = range_to - range_from

        value_in_range = min(
            remaining, range_size
        )  # calcolo la quantità di reddito che rientra in questa fascia

        if value_in_range <= 0:  # se non c'è più reddito, esco
            break

        # _range_amount è una var temporanea nel contesto che contiene il valore nella fascia corrente
        ctx.set("_range_amount", value_in_range)
        range_result = evaluate_calculation(
            range["calculation"], ctx
        )  # userà _range_amount (esempio: irpef_lorda)
        total += range_result

        remaining -= value_in_range
        print(
            f"  Range {range.get('id', '?')}: {value_in_range:.2f} -> {range_result:.2f}"
        )

    return total


def _evaluate_tiered(ranges: list, value: float, ctx: Context) -> float:
    # tiered: solo una fascia si applica
    for range in ranges:
        range_from = range["from"]
        range_to = range["to"] if range["to"] is not None else float("inf")

        if range_from <= value <= range_to:
            print(f"  Range {range.get('id', '?')}: {range_from}-{range_to}")
            return evaluate_calculation(range["calculation"], ctx)

    print(f"Nessun range per {value}")
    return 0.0


def _evaluate_compound(calc: dict, ctx: Context) -> float:
    # compound: esegue una serie di step e alla fine valuta un'espressione di risultato

    for step in calc["steps"]:
        var_name = step["variable"]
        value = evaluate_calculation(step["calculation"], ctx)
        ctx.set(
            var_name, value
        )  # salvo valore intermedio nella variabile var_name del contesto
        print(f"  Step {var_name} = {value:.2f}")

    # Evaluate and return the final result expression
    return evaluate_expression(calc["result"], ctx)


# calcola il risultato di una regola
def evaluate_rule(rule: dict, ctx: Context) -> Optional[float]:
    rule_id = rule["id"]

    # se ci sono condizioni
    if "conditions" in rule:
        if not evaluate_conditions(rule["conditions"], ctx):
            print(f"Regola '{rule_id}' saltata: condizioni non soddisfatte")
            return None

    calculation = None  # calculation contiene cosa devo calcolare

    # controllo varianti
    if "variants" in rule:
        for variant in rule["variants"]:
            if evaluate_conditions(variant["conditions"], ctx):
                print(f"Selezionata variante: {variant['id']}")
                calculation = variant["calculation"]
                break

    # se non ci sono varianti o nessuna variante corrisponde
    if calculation is None:
        calculation = rule.get("calculation")  # prendo il calcolo standard della regola

    if calculation is None:
        print(f"nessun calcolo da fare.")
        return None

    ctx.clear_temp()

    # Evaluate the calculation
    result = evaluate_calculation(calculation, ctx)

    # applico pro-rata se definito
    if "pro_rata" in rule and rule["pro_rata"].get("enabled", False):
        pro_rata = rule["pro_rata"]
        days = ctx.get(pro_rata["days_variable"]) # days_variable contiene il path nel contesto della variabile con i giorni lavorati
        total_days = pro_rata["total_days"]
        ratio = days / total_days
        result = result * ratio
        print(f"  Pro-rata: {days}/{total_days} = {ratio:.4f}")

    return result


def evaluate_tax_system(tax_system: dict, input_data: dict) -> dict:
    # calcolo valori di input con valori di default
    input_data = _apply_defaults(tax_system.get("inputs", {}), input_data)

    # inizializza il contesto
    ctx = Context(input_data)

    # ordina le regole per priorità
    rules = sorted(tax_system["rules"], key=lambda r: r.get("priority", 0))

    for rule in rules:
        rule_id = rule["id"]
        rule_name = rule.get("name", rule_id)

        print(f"Regola: {rule_name}")

        result = evaluate_rule(rule, ctx)

        if result is not None:
            # aggiorna context
            result_var = rule["result_variable"]
            ctx.set(result_var, result)

            effect = rule.get("effect", "none")
            effect_symbol = {"subtract": "(-)", "add": "(+)", "none": "   "}.get(
                effect, "   "
            )
            print(f"  {effect_symbol} Result: €{result:,.2f}")
        else:
            # Store 0 for skipped rules to avoid None in subsequent calculations
            result_var = rule.get("result_variable")
            if result_var:
                ctx.set(result_var, 0.0)

    return ctx.get_computed()


def _apply_defaults(input_defs: dict, input_data: dict) -> dict:
    result = deep_copy(
        input_data
    )  # deep copy per evitare modifiche all'input originale

    for field in input_defs.get("optional", []): 
        path = field["path"]
        # tolgo prefisso "input."
        raw_path = path[6:] if path.startswith("input.") else path
        default = field.get("default")

        if default is not None and get_nested(result, raw_path) is None:
            set_nested(result, raw_path, default)
            print(f"Applied default: {path} = {default}")

    return result


def print_results(tax_system: dict, computed: dict, input_data: dict) -> None:
    print("RISULTATI DEL CALCOLO")
    print("-" * 60)
    print(f"\nInput:")
    if tax_system:
        inputs = tax_system.get("inputs", {})
        all_inputs = inputs.get("required", []) + inputs.get("optional", []) # lista di tutti i campi di input
        for field in all_inputs:
            name = field.get("name")
            path = field.get("path")

            # path è del tipo "input.x.y", ma input_data è {x: {y: ...}}
            # Quindi tolgo "input." per trovare il valore
            data_path = path.replace("input.", "", 1)
            value = get_nested(input_data, data_path)

            if value is not None:
                # formatto output in base al tipo
                if isinstance(value, (int, float)) and "ral" in path.lower():
                    print(f"  {name:<24} €{value:>12,.2f}")
                elif isinstance(value, bool):
                    print(f"  {name:<24} {'Yes' if value else 'No'}")
                else:
                    print(f"  {name:<24} {value:>12,.2f}")
    print(f"Calcolo:")

    rules = sorted(tax_system.get("rules", []), key=lambda r: r.get("priority", 0))

    # If we have rules, we print them in order. If not, we just dump the computed dict.
    for rule in rules:
        # le regole con category = "output" sono solo per output finale
        if rule.get("category") == "output":
            continue

        result_var = rule["result_variable"]
        key = result_var.replace("computed.", "", 1)
        value = computed.get(key, 0)

        # salto le regole con valore 0 tranne se sono "intermediate"
        if value == 0 and rule.get("category") != "intermediate":
            continue

        # Determine label and symbol
        name = rule.get("name", rule["id"])
        effect = rule.get("effect", "none")

        symbol = " "
        if effect == "subtract":
            symbol = "-"
        elif effect == "add":
            symbol = "+"
        elif effect == "none":
            symbol = "="

        print(f"  {symbol} {name:<24} €{value:>12,.2f}")

    print(f"\n" + "-" * 60)

    for rule in rules:
        if rule.get("category") == "output":
            name = rule.get("name", rule["id"]).upper()
            result_var = rule["result_variable"]
            key = result_var.replace("computed.", "", 1)
            value = computed.get(key, 0)
            print(f"  {name:<24} €{value:>12,.2f}")

    print("-" * 60)
    print("")


def load_json_file(filepath: str) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    if len(sys.argv) != 3:
        print("Usage: python tax_calculator.py <tax_rules.json> <worker_data.json>")
        sys.exit(1)

    tax_rules_path = sys.argv[1]
    worker_data_path = sys.argv[2]

    try:
        print("JSON Regole tasse: " + tax_rules_path)
        tax_system = load_json_file(tax_rules_path)

        print("JSON Dati lavoratore: " + worker_data_path)
        worker_data = load_json_file(worker_data_path)

        computed = evaluate_tax_system(tax_system, worker_data)

        print_results(tax_system, computed, worker_data)

    except FileNotFoundError as e:
        print(f"File non trovato: {e.filename}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"JSON non valido: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Errore di calcolo: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()