# Osso

**L'INPS ha mangiato la polpa.**

Osso è un calcolatore di stipendio netto progettato per essere flessibile, estensibile e indipendente dalle regole fiscali specifiche di un paese o di un anno. A differenza dei classici calcolatori con logica hardcoded, Osso separa completamente il motore di calcolo dalla definizione delle regole fiscali.

## L'idea

Calcolare lo stipendio netto in Italia è complesso: aliquote progressive IRPEF, contributi INPS variabili per tipo di contratto, detrazioni che cambiano in base al reddito, addizionali regionali e comunali diverse per ogni territorio.

La soluzione più semplice sarebbe stata scrivere uno script con tutte queste condizioni hardcoded. Ma ogni anno le regole cambiano, e replicare la stessa logica per altri paesi richiederebbe riscrivere tutto da zero.

**Osso adotta un approccio diverso** : le regole fiscali sono dichiarate in un file JSON strutturato, e un parser generico le interpreta per eseguire i calcoli. Questo significa che:

* Aggiungere le regole fiscali del 2026 richiede solo un nuovo file JSON
* Supportare altri sistemi fiscali (ad esempio di altri paesi) non richiede modifiche al codice
* Ogni regola è documentata e leggibile direttamente nel file di configurazione

## Come funziona

### Schema JSON

Il cuore del progetto è uno schema JSON che permette di descrivere qualsiasi sistema fiscale in modo dichiarativo. Ogni file contiene:

* **Metadata** : identificativo, nome, periodo di validità
* **Inputs** : campi richiesti e opzionali con valori di default
* **Rules** : lista ordinata di regole fiscali

Ogni regola può definire:

* **Condizioni** per determinare se si applica (tipo di lavoratore, fascia di reddito, ecc.)
* **Varianti** per gestire casi diversi con calcoli diversi
* **Calcoli** di vario tipo: formule, aliquote progressive, fasce a scaglioni
* **Effetto** sul risultato: sottrarre (tasse), aggiungere (detrazioni), o neutro (valori intermedi)

### Parser (osso.py)

Il parser legge il file JSON e, dato un set di input (RAL, tipo di contratto, giorni lavorati, ecc.), esegue tutte le regole nell'ordine di priorità definito. Supporta:

* Espressioni matematiche in formato strutturato (simile al formato MathJSON)
* Percentuali e riferimenti a variabili calcolate
* Calcoli progressivi (ogni fascia si applica alla porzione di reddito corrispondente)
* Calcoli a scaglioni (si applica solo la fascia in cui ricade il valore)
* Calcoli composti con step intermedi
* Condizioni logiche annidate (all, any, none)
* Pro-rata per periodi parziali

### Webapp (app.py)

Una webapp Flask minimale che:

* Carica dinamicamente i file di regole disponibili
* Genera i campi di input in base allo schema selezionato
* Esegue il calcolo e mostra i risultati con breakdown dettagliato
* Usa HTMX per aggiornamenti reattivi senza JavaScript custom

## Struttura del progetto

```
osso/
├── osso.py                 # parser e motore di calcolo
├── app.py                  # webapp Flask
├── rules/
│   └── 2025-italy-net-salary.json   # regole fiscali Italia 2025
└── templates/
    ├── base.html           # layout principale
    ├── index.html          # pagina di calcolo
    └── components/
        ├── inputs.html     # form dinamico
        └── results.html    # visualizzazione risultati
```

## Utilizzo

### Da linea di comando

```bash
python osso.py rules/2025-italy-net-salary.json worker_data.json
```

Dove `worker_data.json` contiene i dati del lavoratore:

```json
{
  "ral": 35000,
  "monthly_payments": 13,
  "worker": {
    "worker_type": "standard",
    "tempo_determinato": false,
    "days_worked": 365
  }
}
```

### Via web

```bash
pip install flask
python app.py
```

L'applicazione sarà disponibile su `http://localhost:5000`.

## Estendibilità

Per aggiungere un nuovo sistema fiscale, basta creare un file `.json` nella cartella `rules/` seguendo lo schema. Il parser e la webapp lo riconosceranno automaticamente.

La documentazione completa dello schema JSON si trova in [schema-documentation.md](schema-documentation.md). .
