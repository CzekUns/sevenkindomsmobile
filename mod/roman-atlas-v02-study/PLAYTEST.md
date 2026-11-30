# Romano V02 — anteprima in gioco (NON approvazione artistica)

**Fonte:** PR #22, branch `study/roman-d3-f01-imagegen-20261130`.
La tavola usata è **solo** `atlas-v02-review.png`. `atlas-v01-transparency-rejected.png` e i tentativi F02 scartati NON sono impiegati.

## Apertura in gioco

Dopo la pubblicazione: `https://czekuns.github.io/sevenkindomsmobile/mod/?roman_v02=1`

Aprire la versione MOD, avviare una nuova partita scegliendo la civiltà romana e **selezionare un legionario romano presente sulla mappa**. Per la prova della nuova marcia procedere verso **sud-est**. Senza il parametro `roman_v02=1` il caricamento usa i file della MOD già esistente; il vecchio parametro `roman_test=1` rimane indipendente.

Il banner della schermata iniziale segnala inequivocabilmente **ROMANO V02 · ATLANTE SPERIMENTALE**.

## Stato dell'atlante

V02 è RGB 1254×1254 px, con fondo grigio, non PNG trasparente, non indicizzato e con **pose ripetute**. Le celle 16×16 non sono direttamente compatibili con le righe `SFRAME`: l'ordine desiderato descritto nel README della PR #22 NON è assunto come correttamente eseguito dall'AI.

L'adattatore `tools/curate_roman_v02_candidate.py`:
1. ritaglia celle selezionate esplicitamente;
2. rimuove il colore del fondo mediante segmentazione RGB a componenti connesse;
3. ricolora nella palette PAL_STD del fotogramma roman-D3-F01 approvato, limitando la rimappatura di fazione agli indici E0–E7;
4. mantiene pixel di trasparenza nativa con indice 255.

## Mapping esplicito, non automatico (25 frame su 238)

- **S**, otto pose da fermo: R1C1..R1C8, verificata la corrispondenza visiva con le otto direzioni cardinali/diagonali.
- **M, D3 sud-est (sei frame):**
  - F01: `roman-D3-F01-indexed-candidate.png`, **unico fotogramma esteticamente approvato nella PR #22**;
  - F02: V02 R2C12;
  - F03: V02 R3C4;
  - F04: V02 R3C12;
  - F05: V02 R4C4;
  - F06: V02 R4C12.
- **G, D3 sud-est (cinque frame):** V02 R11C4, R11C12, R12C4, R12C12, R13C4.
- **GM, D3 sud-est (sei frame):** V02 R14C4, R14C12, R15C4, R15C12, R16C4, R16C12.

Altre 213 voci ROMAN, tutte le altre civiltà e divinità: **identiche alle originali della MOD**. Sono mantenute le azioni A1/A2, morte, e tutte le altre camminate che non hanno celle affidabili.

Questo mapping è deliberatamente limitato e verificabile. **Ripetizioni, passo innaturale o piccole differenze d'armatura possono ancora esserci.** Per questo il collegamento è un playtest, non la versione finale.

## Compatibilità

`tools/build_roman_v02_playtest.py` rigenera i soli `ROMAN.SPR` e `STD.SET` della prova, preservando palette, rimappatura E0–E7 e tabella delle azioni. Aggiorna i crop e gli offset dei 25 frame sostituiti per mantenere l'allineamento al terreno; le altre SFRAME non cambiano, salvo i puntatori interni all'archivio romano a causa del repack.

La MOD con `?roman_v02=1` carica questi due file prima di `Module.callMain`, mantenendo gli altri 15 archivi identici. Il loader non modifica `/mod/` ordinario, la vecchia preview, o il codice WASM. L'iniezione è verificata dal test Playwright con SHA-256 integrale di tutte le 17 risorse e avvio della partita.

## Gate di approvazione

Non affermare che le sei fasi SE o le altre pose siano tutte valide. Confermare in partita: proporzioni 1×1 tile, prospettiva del busto, scudo, gamba esterna davanti all'interna, piedi non scollegati, ombre, rimappatura colore, selezione del legionario, movimento SE, guardia e passaggio da fermo a movimento. La PR #22 resta draft. Se il design non convince, rimuovere `roman_v02=1` per tornare alla MOD precedente.
