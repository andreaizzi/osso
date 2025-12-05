# Schema JSON per Osso

Questo documento descrive la struttura dati JSON utilizzata da Osso per rappresentare regole fiscali nel calcolo dello stipendio netto a partire dalla RAL. Lo schema è dichiarativo e interpretabile dal parser `osso.py`.

### 1.1 Struttura del JSON

Un file di definizione completo di un sistema fiscale è composto da:

1. **metadata**: versione, periodo di validità
2. **inputs**: variabili di input obbligatorie e opzionali con valori predefiniti
3. **rules**: lista ordinata di definizioni di tasse e detrazioni

---

## 2. Concetti fondamentali

### 2.1 Contesto delle variabili

Durante la valutazione, un oggetto **contesto** (interno al parser) mantiene tutte le variabili. Il contesto ha due proprietà principali:

- `input`: contiene i dati forniti dall'utente (RAL, tipo di lavoratore, giorni lavorati, ecc.)
- `computed`: contiene i valori calcolati durante l'elaborazione delle regole

Esempio di contesto:

```json
{
  "input": {
    "ral": 30000,
    "monthly_payments": 14,
    "worker": {
      "worker_type": "standard",
      "tempo_determinato": false,
      "days_worked": 365
    },
    "addizionale_regionale": 2.5,
    "addizionale_comunale": 0.8
  },
  "computed": {
    "contributi_inps": null,
    "imponibile_IRPEF": null,
    "irpef_lorda": null,
    "employment_deduction": null,
    "tax_wedge_deduction": null,
    "addizionale_regionale": null,
    "addizionale_comunale": null,
    "irpef_netta": null,
    "net_annual": null,
    "net_monthly": null
  }
}
```

Le variabili vengono referenziate tramite **dot notation** (notazione a punti). Ad esempio:

- `input.ral` accede al valore della RAL
- `input.worker.worker_type` accede al tipo di lavoratore
- `computed.irpef_lorda` accede all'IRPEF lorda calcolata

### 2.2 Ordine di valutazione

Le regole vengono valutate in ordine crescente in base al campo `priority` (valori più bassi vengono elaborati prima). Per ogni regola, il parser:

1. Verifica le condizioni (se presenti)
2. Seleziona il calcolo dalle varianti o dal calcolo base
3. Valuta l'espressione di calcolo
4. Applica il pro-rata se configurato
5. Salva il risultato nella variabile specificata da `result_variable`

---

## 3. Riferimento dello schema

### 3.1 Schema radice: tax_system

La struttura radice del file JSON:

```json
{
  "metadata": { ... },
  "inputs": { ... },
  "rules": [ ... ]
}
```

| Campo        | Tipo    | Obbligatorio | Descrizione                    |
| ------------ | ------- | ------------ | ------------------------------ |
| `metadata` | oggetto | Sì          | Metadati del sistema fiscale   |
| `inputs`   | oggetto | Sì          | Definizione dei campi di input |
| `rules`    | array   | Sì          | Lista delle regole fiscali     |

### 3.2 metadata

Contiene le informazioni identificative del sistema fiscale.

| Campo           | Tipo      | Obbligatorio | Descrizione                                             |
| --------------- | --------- | ------------ | ------------------------------------------------------- |
| `id`          | stringa   | Sì          | Identificativo univoco (es.`"2025-italy-net-salary"`) |
| `name`        | stringa   | Sì          | Nome leggibile                                          |
| `description` | stringa   | No           | Descrizione dettagliata                                 |
| `version`     | stringa   | Sì          | Versione semantica (es.`"1.0.0"`)                     |
| `from`        | data      | Sì          | Data di inizio validità (formato YYYY-MM-DD)           |
| `to`          | data/null | No           | Data di fine validità,`null` se ancora in vigore     |

Esempio:

```json
{
  "id": "2025-italy-net-salary",
  "name": "Tassazione Stipendio - Italia 2025",
  "description": "Regole fiscali complete per il calcolo dello stipendio netto dalla RAL in Italia per il 2025",
  "version": "1.0.0",
  "from": "2025-01-01",
  "to": "2025-12-31"
}
```

### 3.3 inputs

Definisce i campi di input accettati dal sistema fiscale.

```json
{
  "required": [ ... ],
  "optional": [ ... ]
}
```

| Campo        | Tipo  | Descrizione                                          |
| ------------ | ----- | ---------------------------------------------------- |
| `required` | array | Campi obbligatori                                    |
| `optional` | array | Campi opzionali (devono avere un valore `default`) |

Entrambi gli array contengono oggetti di tipo **input_field**.

### 3.4 input_field

Definisce un singolo campo di input.

| Campo           | Tipo      | Obbligatorio        | Descrizione                                                                                                                                                                       |
| --------------- | --------- | ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `name`        | stringa   | Sì                 | Nome leggibile del campo                                                                                                                                                          |
| `path`        | stringa   | Sì                 | Percorso in dot notation (es.`"input.worker.worker_type"`).<br />Nota: possiamo considerarlo come una sorta di ID.<br />Corrisponde al percorso dentro al context dello script. |
| `type`        | stringa   | Sì                 | Tipo di dato:`"number"`, `"string"`, `"boolean"`, `"enum"`                                                                                                                |
| `enum_values` | array     | Se type=enum        | Valori ammessi per il tipo enum                                                                                                                                                   |
| `default`     | qualsiasi | Per campi opzionali | Valore predefinito se non fornito                                                                                                                                                 |
| `description` | stringa   | No                  | Spiegazione del campo                                                                                                                                                             |
| `constraints` | oggetto   | No                  | Vincoli di validazione (`minimum`, `maximum`)                                                                                                                                 |

Esempio di campo enum:

```json
{
  "name": "Tipo di lavoratore",
  "path": "input.worker.worker_type",
  "type": "enum",
  "enum_values": ["standard", "dipendente_pubblico", "apprendistato"],
  "default": "standard",
  "description": "Tipo di lavoratore"
}
```

Esempio di campo numerico con vincoli:

```json
{
  "name": "RAL",
  "path": "input.ral",
  "type": "number",
  "description": "Retribuzione Annua Lorda",
  "default": 30000,
  "constraints": {
    "minimum": 0
  }
}
```

Esempio di campo booleano:

```json
{
  "name": "Tipo di contratto",
  "path": "input.worker.tempo_determinato",
  "type": "boolean",
  "default": false,
  "description": "Il tuo contratto è a tempo determinato?"
}
```

### 3.5 tax_rule

Definisce una singola regola fiscale (tassa, contributo, detrazione, ecc.).

| Campo               | Tipo    | Obbligatorio | Descrizione                                                                                                                                 |
| ------------------- | ------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`              | stringa | Sì          | Identificativo univoco della regola                                                                                                         |
| `name`            | stringa | Sì          | Nome leggibile                                                                                                                              |
| `description`     | stringa | No           | Spiegazione della regola                                                                                                                    |
| `category`        | stringa | Sì          | Categoria della regola (vedi sotto)                                                                                                         |
| `effect`          | stringa | Sì          | Effetto sul risultato (vedi sotto)                                                                                                          |
| `priority`        | intero  | Sì          | Ordine di valutazione (valori più bassi = prima)                                                                                           |
| `result_variable` | stringa | Sì          | Percorso dove salvare il risultato (es.`"computed.irpef_lorda"`) all'interno del contesto dello script.<br />è scritto in dot notation. |
| `conditions`      | oggetto | No           | Gruppo di condizioni che devono essere verificate per applicare la regola                                                                   |
| `calculation`     | oggetto | No           | Calcolo base (usato se nessuna variante corrisponde)                                                                                        |
| `variants`        | array   | No           | Varianti condizionali del calcolo                                                                                                           |
| `pro_rata`        | oggetto | No           | Configurazione per calcolo proporzionale in base ai giorni                                                                                  |

Una regola deve avere almeno uno tra `calculation` e `variants` (o entrambi).

**Valori ammessi per `category`:**

| Valore           | Descrizione                 |
| ---------------- | --------------------------- |
| `contribution` | Contributi (es. INPS)      |
| `tax`          | Imposte (es. IRPEF)         |
| `deduction`    | Detrazioni fiscali          |
| `intermediate` | Valori intermedi di calcolo |
| `output`       | Risultati finali            |

Nota. Questi valori NON influenzano il calcolo, ma il modo in cui le informazioni sono mostrate in output.

**Valori ammessi per `effect`:**

| Valore       | Descrizione                                         |
| ------------ | --------------------------------------------------- |
| `subtract` | Il valore viene sottratto (tassa, contributo)       |
| `add`      | Il valore viene aggiunto (detrazione, bonus)        |
| `none`     | Nessun effetto diretto (valore intermedio o output) |

Nota. Questi valori NON influenzano il calcolo, ma il modo in cui le informazioni sono mostrate in output.

### 3.6 rule_variant

Definisce una variante condizionale di una regola. Le varianti permettono di applicare calcoli diversi in base a condizioni specifiche (es. aliquote INPS diverse per tipo di lavoratore).

| Campo           | Tipo    | Obbligatorio | Descrizione                                                           |
| --------------- | ------- | ------------ | --------------------------------------------------------------------- |
| `id`          | stringa | Sì          | Identificativo della variante                                         |
| `name`        | stringa | Sì          | Nome leggibile                                                        |
| `description` | stringa | No           | Spiegazione                                                           |
| `conditions`  | oggetto | Sì          | Gruppo di condizioni che devono verificarsi per applicare la variante |
| `calculation` | oggetto | Sì          | Calcolo da usare                                                      |

Le varianti vengono valutate in ordine: viene applicata la prima variante le cui condizioni sono soddisfatte. Se nessuna variante corrisponde, viene usato il calcolo base della regola.

Esempio di regola con varianti (contributi INPS):

```json
{
  "id": "contributi_inps",
  "name": "Contributi INPS",
  "category": "contribution",
  "effect": "subtract",
  "priority": 100,
  "result_variable": "computed.contributi_inps",
  "variants": [
    {
      "id": "inps_standard",
      "name": "Aliquota standard 9,19%",
      "conditions": {
        "logic": "all",
        "rules": [
          {
            "field": "input.worker.worker_type",
            "operator": "eq",
            "value": "standard"
          }
        ]
      },
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 9.19,
            "of": { "ref": "input.ral" }
          }
        }
      }
    },
    {
      "id": "inps_apprendistato",
      "name": "Aliquota apprendistato",
      "conditions": {
        "logic": "all",
        "rules": [
          {
            "field": "input.worker.worker_type",
            "operator": "eq",
            "value": "apprendistato"
          }
        ]
      },
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 5.84,
            "of": { "ref": "input.ral" }
          }
        }
      }
    }
  ]
}
```

### 3.7 pro_rata

Configurazione per il calcolo proporzionale in base ai giorni lavorati.

| Campo             | Tipo     | Obbligatorio | Descrizione                                                                                                                                         |
| ----------------- | -------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `enabled`       | booleano | Sì          | Se il pro-rata è attivo                                                                                                                            |
| `days_variable` | stringa  | Sì          | Percorso alla variabile con i giorni lavorati.<br />Solitamente corrisponde a una variabile tra gli inputsdddd (es.`"input.worker.days_worked"`) |
| `total_days`    | intero   | Sì          | Giorni totali nel periodo (tipicamente 365)                                                                                                         |

Il pro-rata viene applicato dopo il calcolo: `risultato = risultato * (giorni / giorni_totali)`

Esempio:

```json
{
  "enabled": true,
  "days_variable": "input.worker.days_worked",
  "total_days": 365
}
```

---

## 4. Linguaggio delle espressioni

Tutti i calcoli utilizzano una sintassi basata su JSON. Le espressioni vengono valutate e restituiscono sempre un valore numerico.

### 4.1 Tipi di espressione

Un'espressione può essere:

| Tipo         | Formato                          | Descrizione                              |
| ------------ | -------------------------------- | ---------------------------------------- |
| Numero       | `1000`                         | Valore numerico letterale                |
| Booleano     | `true`/`false`               | Viene convertito in 1.0/0.0              |
| Riferimento  | `{"ref": "..."}`               | Riferimento a una variabile nel contesto |
| Percentuale  | `{"percentage": {...}}`        | Calcolo percentuale                      |
| Condizionale | `{"if": {...}}`                | Espressione condizionale                 |
| Operatore    | `{"op": "...", "args": [...]}` | Operazione con argomenti                 |

### 4.2 Espressione di riferimento (ref)

Permette di accedere a una variabile nel contesto.

```json
{ "ref": "input.ral" }
{ "ref": "computed.imponibile_IRPEF" }
{ "ref": "_range_amount" }
```

**Nota sulle variabili temporanee:** I riferimenti che iniziano con `_` sono variabili temporanee. Ad esempio, `_range_amount` contiene la porzione di reddito all'interno della fascia corrente durante i calcoli progressivi.

### 4.3 Espressione percentuale (percentage)

Calcola una percentuale di un valore base.

```json
{
  "percentage": {
    "rate": 9.19,
    "of": { "ref": "input.ral" }
  }
}
```

Formula: `of * (rate / 100)`

Nell'esempio sopra: `RAL * 0.0919`

Il campo `rate` può essere:

- Un valore numerico fisso
- Un riferimento a una variabile (utile per addizionali variabili)

Esempio con aliquota variabile:

```json
{
  "percentage": {
    "rate": { "ref": "input.addizionale_regionale" },
    "of": { "ref": "computed.imponibile_IRPEF" }
  }
}
```

### 4.4 Espressione condizionale (if)

Permette di scegliere tra due valori in base a una condizione.

```json
{
  "if": {
    "condition": { "op": "eq", "args": [{ "ref": "input.worker.tempo_determinato" }, true] },
    "then": 1380,
    "else": 690
  }
}
```

| Campo         | Descrizione                                                                     |
| ------------- | ------------------------------------------------------------------------------- |
| `condition` | Espressione che restituisce un valore numerico (0 = falso, diverso da 0 = vero) |
| `then`      | Espressione da valutare se la condizione è vera                                |
| `else`      | Espressione da valutare se la condizione è falsa                               |

### 4.5 Espressione con operatore (op)

Esegue operazioni matematiche o di confronto.

```json
{
  "op": "add",
  "args": [ ... ]
}
```

**Operatori aritmetici:**

| Operatore | Descrizione                                  |
| --------- | -------------------------------------------- |
| `add`   | Somma di tutti gli argomenti                 |
| `sub`   | arg1 - arg2                                  |
| `mul`   | Prodotto di tutti gli argomenti              |
| `div`   | arg1 / arg2 (restituisce 0 se divisore è 0) |
| `mod`   | arg1 % arg2 (resto della divisione)          |
| `pow`   | arg1 ^ arg2 (potenza)                        |
| `neg`   | -arg1 (negazione)                            |

**Funzioni aggregate:**

| Operatore | Descrizione                            |
| --------- | -------------------------------------- |
| `min`   | Valore minimo tra tutti gli argomenti  |
| `max`   | Valore massimo tra tutti gli argomenti |
| `sum`   | Somma di tutti gli argomenti           |
| `avg`   | Media aritmetica                       |
| `abs`   | Valore assoluto                        |
| `round` | Arrotondamento all'intero più vicino  |
| `floor` | Arrotondamento per difetto             |

**Operatori di confronto** (restituiscono 1.0 per vero, 0.0 per falso):

| Operatore | Descrizione       |
| --------- | ----------------- |
| `eq`    | Uguale            |
| `ne`    | Diverso           |
| `gt`    | Maggiore          |
| `gte`   | Maggiore o uguale |
| `lt`    | Minore            |
| `lte`   | Minore o uguale   |

Esempio di espressione complessa (formula per detrazione lavoro dipendente):

```json
{
  "op": "add",
  "args": [
    1910,
    {
      "op": "mul",
      "args": [
        1190,
        {
          "op": "div",
          "args": [
            {
              "op": "sub",
              "args": [28000, { "ref": "computed.imponibile_IRPEF" }]
            },
            13000
          ]
        }
      ]
    }
  ]
}
```

Questa espressione calcola: `1910 + 1190 * ((28000 - imponibile) / 13000)`

---

## 5. Sistema delle condizioni

Le condizioni determinano quando una regola o una variante si applica.

### 5.1 condition_group

Un gruppo di condizioni con logica di combinazione.

```json
{
  "logic": "all",
  "rules": [ ... ]
}
```

| Campo     | Tipo    | Descrizione                                   |
| --------- | ------- | --------------------------------------------- |
| `logic` | stringa | Operatore logico per combinare le regole      |
| `rules` | array   | Lista di condizioni singole o gruppi annidati |

**Valori ammessi per `logic`:**

| Valore   | Descrizione                                     |
| -------- | ----------------------------------------------- |
| `all`  | Tutte le regole devono essere vere (AND logico) |
| `any`  | Almeno una regola deve essere vera (OR logico)  |
| `none` | Nessuna regola può essere vera (NOR logico)    |

I gruppi possono essere annidati per creare condizioni complesse:

```json
{
  "logic": "any",
  "rules": [
    {
      "logic": "all",
      "rules": [
        { "field": "input.worker.worker_type", "operator": "eq", "value": "standard" },
        { "field": "input.ral", "operator": "gt", "value": 50000 }
      ]
    },
    {
      "field": "input.worker.worker_type",
      "operator": "eq",
      "value": "dipendente_pubblico"
    }
  ]
}
```

Questa condizione è vera se:

- (il lavoratore è standard E la RAL è maggiore di 50000) OPPURE
- (il lavoratore è dipendente pubblico)

### 5.2 condition

Una singola condizione di confronto.

| Campo        | Tipo      | Descrizione                                     |
| ------------ | --------- | ----------------------------------------------- |
| `field`    | stringa   | Percorso in dot notation al campo da verificare |
| `operator` | stringa   | Operatore di confronto                          |
| `value`    | qualsiasi | Valore o valori con cui confrontare             |

**Operatori disponibili:**

| Operatore      | Tipo valore | Descrizione                                   |
| -------------- | ----------- | --------------------------------------------- |
| `eq`         | qualsiasi   | Il campo è uguale al valore                  |
| `ne`         | qualsiasi   | Il campo è diverso dal valore                |
| `gt`         | numero      | Il campo è maggiore del valore               |
| `gte`        | numero      | Il campo è maggiore o uguale al valore       |
| `lt`         | numero      | Il campo è minore del valore                 |
| `lte`        | numero      | Il campo è minore o uguale al valore         |
| `in`         | array       | Il campo è contenuto nell'array              |
| `not_in`     | array       | Il campo non è contenuto nell'array          |
| `between`    | [min, max]  | Il campo è compreso tra min e max (inclusi)  |
| `exists`     | (nessuno)   | Il campo non è null                          |
| `not_exists` | (nessuno)   | Il campo è null                              |
| `matches`    | stringa     | Il campo corrisponde all'espressione regolare |

Esempi:

```json
{
  "field": "input.worker.worker_type",
  "operator": "eq",
  "value": "standard"
}
```

```json
{
  "field": "input.ral",
  "operator": "between",
  "value": [15000, 28000]
}
```

```json
{
  "field": "input.worker.worker_type",
  "operator": "in",
  "value": ["standard", "dipendente_pubblico"]
}
```

---

## 6. Tipi di calcolo

Il parser supporta tre tipi di calcolo: `formula`, `ranged` e `compound`.

### 6.1 formula

Il tipo più comune. Valuta direttamente un'espressione.

```json
{
  "type": "formula",
  "value": <espressione>
}
```

Esempi:

**Valore fisso:**

```json
{
  "type": "formula",
  "value": 1000
}
```

**Percentuale:**

```json
{
  "type": "formula",
  "value": {
    "percentage": {
      "rate": 9.19,
      "of": { "ref": "input.ral" }
    }
  }
}
```

**Formula complessa:**

```json
{
  "type": "formula",
  "value": {
    "op": "sub",
    "args": [
      { "ref": "input.ral" },
      { "ref": "computed.contributi_inps" }
    ]
  }
}
```

### 6.2 ranged

Per calcoli basati su fasce (progressivi o a scaglioni).

```json
{
  "type": "ranged",
  "mode": "progressive" | "tiered",
  "base": <espressione>,
  "ranges": [ <range>, ... ]
}
```

| Campo      | Tipo        | Descrizione                                |
| ---------- | ----------- | ------------------------------------------ |
| `type`   | stringa     | Deve essere `"ranged"`                   |
| `mode`   | stringa     | Modalità:`"progressive"` o `"tiered"` |
| `base`   | espressione | Valore su cui applicare le fasce           |
| `ranges` | array       | Lista delle fasce                          |

### 6.3 range

Definisce una singola fascia di calcolo.

| Campo           | Tipo        | Obbligatorio | Descrizione                                         |
| --------------- | ----------- | ------------ | --------------------------------------------------- |
| `id`          | stringa     | No           | Identificativo della fascia                         |
| `from`        | numero      | Sì          | Limite inferiore (incluso)                          |
| `to`          | numero/null | Sì          | Limite superiore (incluso),`null` = nessun limite |
| `calculation` | oggetto     | Sì          | Calcolo da applicare per questa fascia              |
| `description` | stringa     | No           | Spiegazione leggibile                               |
| `comment`     | stringa     | No           | Note implementative                                 |

### 6.4 Modalità progressive

Ogni fascia si applica solo alla porzione di reddito che ricade al suo interno. I risultati vengono sommati.

Il parser fornisce la variabile temporanea `_range_amount` che contiene l'importo all'interno della fascia corrente.

Esempio (IRPEF con aliquote progressive):

```json
{
  "type": "ranged",
  "mode": "progressive",
  "base": { "ref": "computed.imponibile_IRPEF" },
  "ranges": [
    {
      "id": "irpef_range_1",
      "from": 0,
      "to": 28000,
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 23,
            "of": { "ref": "_range_amount" }
          }
        }
      },
      "description": "Primo scaglione: 23% sui redditi fino a 28.000 euro"
    },
    {
      "id": "irpef_range_2",
      "from": 28000,
      "to": 50000,
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 35,
            "of": { "ref": "_range_amount" }
          }
        }
      },
      "description": "Secondo scaglione: 35% sui redditi da 28.001 euro a 50.000 euro"
    },
    {
      "id": "irpef_range_3",
      "from": 50000,
      "to": null,
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 43,
            "of": { "ref": "_range_amount" }
          }
        }
      },
      "description": "Terzo scaglione: 43% sui redditi oltre 50.000 euro"
    }
  ]
}
```

Come funziona per un reddito di 60.000 euro:

1. Fascia 1 (0-28.000): 28.000 * 23% = 6.440 euro
2. Fascia 2 (28.000-50.000): 22.000 * 35% = 7.700 euro
3. Fascia 3 (50.000+): 10.000 * 43% = 4.300 euro
4. Totale IRPEF: 18.440 euro

### 6.5 Modalità tiered

Solo una fascia si applica, quella in cui ricade il valore base. Non viene usata la variabile `_range_amount`.

Esempio (detrazione per lavoro dipendente):

```json
{
  "type": "ranged",
  "mode": "tiered",
  "base": { "ref": "computed.imponibile_IRPEF" },
  "ranges": [
    {
      "id": "tier_1",
      "from": 0,
      "to": 15000,
      "calculation": {
        "type": "formula",
        "value": {
          "op": "max",
          "args": [
            {
              "op": "mul",
              "args": [
                1955,
                {
                  "op": "div",
                  "args": [
                    { "ref": "input.worker.days_worked" },
                    365
                  ]
                }
              ]
            },
            {
              "if": {
                "condition": {
                  "op": "eq",
                  "args": [{ "ref": "input.worker.tempo_determinato" }, true]
                },
                "then": 1380,
                "else": 690
              }
            }
          ]
        }
      },
      "description": "Per redditi fino a 15.000 euro: 1.955 euro (minimo 690 euro, o 1.380 euro per contratti a tempo determinato)"
    },
    {
      "id": "tier_2",
      "from": 15001,
      "to": 28000,
      "calculation": { "..." },
      "description": "Per redditi 15.001 euro - 28.000 euro"
    },
    {
      "id": "tier_3",
      "from": 28001,
      "to": 50000,
      "calculation": { "..." },
      "description": "Per redditi 28.001 euro - 50.000 euro"
    },
    {
      "id": "tier_4",
      "from": 50001,
      "to": null,
      "calculation": {
        "type": "formula",
        "value": 0
      },
      "description": "Per redditi oltre 50.000 euro: nessuna detrazione"
    }
  ]
}
```

### 6.6  compound

Per calcoli che richiedono passaggi intermedi.

```json
{
  "type": "compound",
  "steps": [
    {
      "variable": "_step1",
      "calculation": { "type": "formula", "value": ... }
    },
    {
      "variable": "_step2",
      "calculation": { "type": "formula", "value": ... }
    }
  ],
  "result": <espressione>
}
```

| Campo      | Tipo        | Descrizione                                 |
| ---------- | ----------- | ------------------------------------------- |
| `type`   | stringa     | Deve essere `"compound"`                  |
| `steps`  | array       | Lista di passaggi intermedi                 |
| `result` | espressione | Espressione finale che produce il risultato |

Ogni step ha:

| Campo           | Tipo    | Descrizione                                               |
| --------------- | ------- | --------------------------------------------------------- |
| `variable`    | stringa | Nome della variabile temporanea (deve iniziare con `_`) |
| `calculation` | oggetto | Calcolo da eseguire                                       |

Le variabili temporanee (che iniziano con `_`) vengono eliminate alla fine della valutazione della regola.

Esempio di calcolo compound:

```json
{
  "type": "compound",
  "steps": [
    {
      "variable": "_irpef_base",
      "calculation": {
        "type": "formula",
        "value": { "ref": "computed.irpef_lorda" }
      }
    },
    {
      "variable": "_detrazioni_totali",
      "calculation": {
        "type": "formula",
        "value": {
          "op": "add",
          "args": [
            { "ref": "computed.employment_deduction" },
            { "ref": "computed.tax_wedge_deduction" }
          ]
        }
      }
    }
  ],
  "result": {
    "op": "max",
    "args": [
      0,
      {
        "op": "sub",
        "args": [
          { "ref": "_irpef_base" },
          { "ref": "_detrazioni_totali" }
        ]
      }
    ]
  }
}
```

---

## Struttura di un JSON

```
tax_system
├── metadata
├── inputs
│   └── input_field[]
└── tax_rule[]
    ├── condition_group
    │   └── condition | condition_group (ricorsivo)
    ├── calculation
    │   ├── formula_calculation (type: "formula")
    │   ├── ranged_calculation (type: "ranged")
    │   │   └── range[]
    │   │       └── calculation (ricorsivo)
    │   └── compound_calculation (type: "compound")
    │       ├── calculation_step[]
    │       │   └── calculation (ricorsivo)
    │       └── expression
    ├── pro_rata
    └── rule_variant[]
        ├── condition_group
        └── calculation

expression (unione di tipi)
├── number (letterale)
├── boolean
├── reference_expression { ref }
├── percentage_expression { percentage: { rate, of } }
├── conditional_expression { if: { condition, then, else } }
└── operator_expression { op, args }
```

---

## Esempio di struttura minima di un JSON

```json
{
  "metadata": {
    "id": "esempio-sistema-fiscale",
    "name": "Sistema fiscale di esempio",
    "version": "1.0.0",
    "from": "2025-01-01",
    "to": "2025-12-31"
  },
  "inputs": {
    "required": [
      {
        "name": "Reddito lordo",
        "path": "input.reddito_lordo",
        "type": "number",
        "default": 30000,
        "constraints": { "minimum": 0 }
      }
    ],
    "optional": [
      {
        "name": "Giorni lavorati",
        "path": "input.giorni_lavorati",
        "type": "number",
        "default": 365
      }
    ]
  },
  "rules": [
    {
      "id": "imposta_base",
      "name": "Imposta sul reddito",
      "category": "tax",
      "effect": "subtract",
      "priority": 100,
      "result_variable": "computed.imposta",
      "calculation": {
        "type": "formula",
        "value": {
          "percentage": {
            "rate": 20,
            "of": { "ref": "input.reddito_lordo" }
          }
        }
      }
    },
    {
      "id": "reddito_netto",
      "name": "Reddito netto",
      "category": "output",
      "effect": "none",
      "priority": 200,
      "result_variable": "computed.reddito_netto",
      "calculation": {
        "type": "formula",
        "value": {
          "op": "sub",
          "args": [
            { "ref": "input.reddito_lordo" },
            { "ref": "computed.imposta" }
          ]
        }
      }
    }
  ]
}
```
