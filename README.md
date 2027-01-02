# App portatili per PC

Raccolta di app e programmi portatili per Windows (nessuna installazione:
si aprono con un doppio clic), con interfaccia grafica in italiano.
Sono nate per uso personale: menu chiari, scelte sempre dell'utente, analisi
prima di ogni azione e conferma prima di cancellare, installare o modificare.

## Scarica tutto con un clic

**[⬇️ Scarica il pacchetto completo (ZIP)](https://github.com/nik8501/Programmini-PC/archive/refs/heads/main.zip)**

Scarica lo ZIP, estrailo in una cartella e apri il programma che ti serve
con un doppio clic. In alternativa, da GitHub: pulsante verde **Code** →
**Download ZIP**.

## Cosa serve per farli funzionare

- **Windows 10 o 11**
- **Python 3.9 o superiore** da [python.org](https://www.python.org/downloads/),
  installato spuntando **"Add python.exe to PATH"**.
  `tkinter`, usato per le finestre, è incluso nella distribuzione standard.
- Nessuna libreria esterna da installare: tutti i programmi usano solo la
  libreria standard di Python.
- Avvio: **doppio clic** sul file `.pyw` (o `.py`). Se il file si apre come
  testo, tasto destro → Apri con → Python.
- Alcune operazioni (pulizia di sistema, riparazioni, driver) chiedono i
  **privilegi di amministratore**: ogni programma lo dice chiaramente e ha un
  pulsante per riavviarsi come amministratore. Non serve avviarli sempre così.

## I programmi

### 🎮 Gestore Processi Gaming — `gestore-processi-gaming/`
Riconosce i launcher gaming (Steam, Battle.net, Epic Games, EA App, Ubisoft
Connect, GOG Galaxy, Riot, Xbox, Rockstar) e i giochi in esecuzione su
qualsiasi PC e qualsiasi disco: legge le librerie reali di Steam ed Epic
Games installate sul computer, riconosce le cartelle giochi in più lingue
(GIOCHI, Games, Spiele, Jeux...), i nomi dei giochi conosciuti e i giochi
standalone o modificati che vanno a schermo intero usando la grafica 3D
(DirectX/Vulkan). Programmi di lavoro, grafica e audio a schermo intero non
vengono scambiati per giochi. Con il pulsante "Aggiungi gioco..." si può
aggiungere a mano qualsiasi eseguibile. Imposta la priorità del processo su
**Alta** (mai Tempo reale, che può bloccare Windows). Modalità Automatico,
avvio con Windows in background vicino all'orologio con icona dedicata, clic
per aprire e tasto destro per chiuderlo. Non tocca i processi di sistema e
alla chiusura ripristina la priorità normale.

### 🚀 Boost Gaming — `boost-gaming/`
Quando parte un gioco (riconosciuto come sopra, su qualsiasi PC e disco),
attiva in automatico: timer di sistema a **0,50 ms**, piano energetico da
Bilanciato a **Prestazioni elevate** e pausa ai soli programmi in background
scelti dall'utente con le spunte (mai Steam e launcher, mai processi o
servizi di Windows). Quando il gioco si chiude, tutto torna come prima:
timer rilasciato, piano precedente ripristinato e programmi in pausa ripresi
da dove erano. Icona dedicata vicino all'orologio, avvio con Windows in
background, consumo minimo di CPU e memoria. La priorità Alta la fa il
Gestore Processi Gaming, così le due app lavorano insieme senza doppioni.

### 🖥️ Test Schermo — `test-schermo/`
Prove visive a tutto schermo per valutare lo schermo: scie e ghosting di un
quadrato in movimento, leggibilità del testo in movimento, fluidità e
fotogrammi al secondo reali, colori e pixel morti, gradini di grigio e neri.
Mostra risoluzione e Hz rilevati. Non modifica nessuna impostazione.
Nota: il vero tempo di risposta in millisecondi si misura solo con un sensore
ottico; queste prove mostrano ghosting e fluidità, che è ciò che conta giocando.

### 🧹 PC Cleaner Sicuro — `pc-fisso/` e `pc-portatile/`
Pulizia prudente: prima analizza e mostra quanto spazio si può liberare
(file temporanei vecchi, rapporti di errore, cache DirectX e shader,
cache icone, cestino), poi pulisce solo le voci spuntate, con conferma e
doppia conferma per il cestino. Niente Prefetch, niente pulizia del registro,
documenti, foto, download e browser mai toccati. La versione portatile usa le
cache AMD Radeon, quella per PC fisso le cache NVIDIA.

### 🛠️ PC Repair Sicuro — `pc-fisso/` e `pc-portatile/`
Riparazioni Windows una alla volta, ognuna spiegata e confermata: punto di
ripristino, DISM (controllo e riparazione separati), SFC, cache icone con
riavvio di Explorer, reset sicuro di Windows Update e dello Store, rete.
Prima delle operazioni delicate propone il punto di ripristino.

### 🔄 PC Update Driver Suite — `pc-fisso/` e `pc-portatile/`
Prima elenca l'hardware presente e i driver installati (versione e data),
poi cerca i driver proposti da Windows Update mostrando versione installata e
proposta con entrambe le date, senza campi vuoti e senza proporre come nuovi
i file di riconoscimento chipset con data fittizia 1968. Aggiornamenti dei
programmi installati tramite winget, scelti e confermati uno alla volta.
Con **«Ignora aggiornamento selezionato»** puoi non farti più proporre un
aggiornamento che non vuoi (per esempio un software vecchio che deve restare
così per un dispositivo datato, o un doppione segnalato da winget): la scelta
è salvata nel file `pc-update-driver-suite-ignorati.json` accanto all'app,
non disinstalla niente e non blocca gli aggiornamenti manuali fuori dall'app.
Dal pulsante **«Aggiornamenti ignorati»** vedi l'elenco e ripristini uno o
tutti gli aggiornamenti quando vuoi.
La versione per PC fisso include la scheda GPU NVIDIA e il pulsante per la
pagina ufficiale della scheda madre ASUS ROG; quella portatile la scheda GPU
AMD e la pagina ufficiale AMD.

### 🎨 Icone per i collegamenti PC fisso — `pc-fisso/Crea_Icone_PC_Fisso.pyw`
PC Cleaner Sicuro, PC Repair Sicuro e PC Update Driver Suite hanno ora
un'icona dedicata nella finestra e nella barra applicazioni. Per mettere la
stessa icona anche ai collegamenti sul Desktop: scarica il pacchetto
completo ZIP, estrailo, apri `pc-fisso/Crea_Icone_PC_Fisso.pyw` e premi
**«Crea le 3 icone in questa cartella»**. Vengono creati
`icona-pc-cleaner.ico`, `icona-pc-repair.ico` e
`icona-pc-update-driver-suite.ico` accanto al file, senza installazione.
Poi, per ogni collegamento: tasto destro → **Proprietà** → **Cambia
icona…** → **Sfoglia** e scegli il file `.ico` dell'app. Tieni le icone
nella stessa cartella delle app, così i collegamenti non le perdono.

### 🧺 Pulizia PC Portatile — `pulizia-portatile/`
Prima versione della pulizia per portatile: analisi con righe grandi
selezionabili una per voce, pulizia solo delle voci spuntate, controllo dei
programmi all'avvio con consigli (mai disattivati in automatico) e sezione
"Potenzia il PC" con extra sicuri e reversibili.

### 🌐 Network Optimizer — `network-optimizer/`
Ottimizzazione rete per gaming multiplayer su Windows 11, con profili
separati per tipo di linea: **Fibra FTTH 1 Gbps Ethernet**, **Fibra FTTH
2,5 Gbps Ethernet**, **FTTC/VDSL Ethernet**, **Wi-Fi Gaming** (per
portatile) e **Default Windows 11**. Obiettivo: latenza bassa, jitter e
perdita pacchetti minimi, pacchetti piccoli immediati; niente tweak solo
banda che aumentano il bufferbloat, niente disattivazione di sicurezza,
IPv6 o MTU a caso.

Chi usa quale profilo: fibra fino a 1 Gbps via cavo → Fibra 1 Gbps;
fibra 2,5 Gbps con scheda Ethernet 2.5GbE → Fibra 2,5 Gbps; linea rame
FTTC/VDSL via cavo → FTTC; portatile senza cavo → Wi-Fi Gaming;
valori standard Microsoft → Default. Scegli sempre il profilo giusto per
la tua linea: per il multiplayer il cavo Ethernet resta preferito al Wi-Fi.

Prima di applicare un profilo l'app crea un **backup del registro**
(file `.reg` + valori precedenti in `backup-rete/`) e chiede conferma;
log onesto con successi ed errori veri. Il pulsante **«Verifica tweak
applicati»** controlla in sola lettura i valori reali di Windows e mostra
atteso/trovato per ogni voce: se non ci sono tweak diversi, il profilo è
completo per i controlli verificabili e non serve riapplicarlo. Ping live
con media, jitter, massimo e pacchetti persi verso DNS e server gaming EU.

Requisiti: Windows 11, Python 3.9+, **privilegi di amministratore** e
**riavvio del PC** dopo l'applicazione di un profilo. Icona dedicata
nella finestra; per il collegamento sul Desktop apri
`network-optimizer/Crea_Icona_Network_Optimizer.pyw` e premi
**«Crea icona in questa cartella»**, poi tasto destro sul collegamento →
Proprietà → Cambia icona… → Sfoglia e scegli
`icona-network-optimizer.ico`.

### 🔁 Riavvio / Spegnimento PC — `riavvio-spegnimento-pc/`
Riavvio e spegnimento moderni con **conto alla rovescia grande al centro
dello schermo**: apri `Riavvio_PC.bat` o `Spegnimento_PC.bat`, scegli
3/5/10/30/60 secondi e conferma. Durante il countdown vedi numero enorme,
anello e barra di avanzamento, con pulsanti **ANNULLA** ed **Esegui ora**
(Esc annulla). Aprire l'app o un `.bat` non fa nulla da solo: nessuna
azione senza la tua conferma.

⚠️ **Salva sempre il lavoro prima**: l'opzione «Chiudi forzatamente le
app» è attiva di default e chiude i programmi aperti senza chiedere di
salvare. Se la togli, un programma con lavoro non salvato può bloccare
riavvio o spegnimento.

Requisiti: Windows 10/11 e **Python 3.9+** da
[python.org](https://www.python.org/downloads/) spuntando «Add python.exe
to PATH»; nessuna libreria esterna e nessun privilegio di amministratore.
Tieni `.bat` e app `.pyw` nella stessa cartella. Per i collegamenti
sul Desktop con icona dedicata esegui una volta
`Crea_Collegamenti_Riavvio_Spegnimento.pyw`: le icone sono incorporate
nel file e vengono create automaticamente accanto all'app, senza file
`.ico` separati da scaricare.

### ⏱️ TimerResolution Gaming
Il programmino che imposta la risoluzione del timer di sistema Windows a
0,50 ms per il gaming, con icona nell'area di notifica, vive nel suo
repository dedicato: [nik8501/TimerResolution-Gaming](https://github.com/nik8501/TimerResolution-Gaming).
Per quello servono in più le librerie `pystray` e `Pillow`
(`pip install -r requirements.txt` nel suo repository).

## Donazioni

Queste app sono nate per risolvere problemi veri sul mio PC, e li
condivido gratis con chiunque ne abbia bisogno, senza obbligo per nessuno.

Se li hai provati e ti sono serviti davvero, se il tuo PC ora va meglio, se
un gioco gira più fluido o una pulizia ti ha tolto un pensiero, e vuoi
lasciare un piccolo segno di ringraziamento, puoi farlo con una donazione
libera, dell'importo che vuoi tu:
[paypal.me/NikkGamers](https://www.paypal.me/NikkGamers)

Ogni donazione, anche piccola, aiuta a continuare a migliorare questi
programmi e a crearne di nuovi. Grazie di cuore a chi lo farà, e grazie
anche solo per averli provati!

## Sicurezza

- Analisi e anteprima prima di ogni azione; niente viene cancellato,
  installato o disattivato in automatico.
- Solo fonti ufficiali per driver e aggiornamenti (Windows Update, NVIDIA,
  AMD, ASUS, winget).
- Nessun dato viene inviato a nessuno: i programmi lavorano solo sul PC.
- Usali a tuo rischio: prima delle operazioni delicate crea un punto di
  ripristino, come i programmi stessi propongono.

## Diritti

© 2026 nik8501. Tutti i diritti riservati.
Puoi scaricare e usare questi programmi per uso personale.
Non è consentito modificarli, ridistribuirli o pubblicarli altrove senza
il permesso scritto dell'autore.

## Novità

### Riavvio / Spegnimento PC v1.0.0 — 2 gennaio 2027
- Nuova app **Riavvio / Spegnimento PC** in `riavvio-spegnimento-pc/`:
  conto alla rovescia grande al centro dello schermo (3/5/10/30/60
  secondi), conferma iniziale, **ANNULLA** ed **Esegui ora**, Esc per
  annullare.
- `Riavvio_PC.bat` e `Spegnimento_PC.bat` aprono direttamente la
  schermata giusta; icone dedicate incorporate in
  `Crea_Collegamenti_Riavvio_Spegnimento.pyw`, che le crea accanto
  all'app prima dei collegamenti Desktop, senza `.ico` separati.
- Avviso ben visibile: salvare il lavoro prima, perché la chiusura
  forzata delle app è attiva di default. Richiede Python 3.9+, nessun
  privilegio di amministratore.

### Network Optimizer v1.3.3 — 2 gennaio 2027
- Nuova app **Network Optimizer** in `network-optimizer/`: profili Fibra
  FTTH 1 Gbps, Fibra FTTH 2,5 Gbps, FTTC/VDSL, Wi-Fi Gaming e Default
  Windows 11 per gaming multiplayer fluido.
- Backup registro `.reg` + valori precedenti prima di ogni profilo,
  conferma, log onesto e **verifica tweak in sola lettura** con
  atteso/trovato: 0 tweak diversi = profilo completo per i controlli
  verificabili, senza suggerire riapplicazioni inutili.
- Ping live con jitter e pacchetti persi, adapter reali selezionabili,
  icona dedicata e `Crea_Icona_Network_Optimizer.pyw` per il collegamento
  Desktop. Richiede amministratore e riavvio dopo l'applicazione.

### Icone PC fisso e Suite v2.1.1 — 2 gennaio 2027
- **PC Cleaner Sicuro v1.0.1, PC Repair Sicuro v1.0.1 e PC Update Driver
  Suite v2.1.1 (PC fisso)**: icona dedicata incorporata nella finestra e
  nella barra applicazioni, senza file esterni e senza cambiare le
  funzioni delle app.
- Nuova app portatile **`Crea_Icone_PC_Fisso.pyw`** nella cartella
  `pc-fisso/`: con un pulsante crea le 3 icone `.ico` per i collegamenti
  Windows nella stessa cartella, così sono incluse nel pacchetto completo
  ZIP senza installazione.

### v2.1.0 — 2 gennaio 2027
- **PC Update Driver Suite (PC fisso)**: nuova funzione **«Ignora
  aggiornamento»** nella scheda Programmi. Seleziona un aggiornamento winget
  che non vuoi e non ti verrà più proposto in questa app finché non lo
  ripristini; la scelta è salvata in
  `pc-update-driver-suite-ignorati.json` accanto all'app. Pulsante
  «Aggiornamenti ignorati» con elenco, conteggio e ripristino di uno o tutti.
  Nessuna installazione automatica e nessun programma viene ignorato per
  tutti: decide sempre l'utente.

### v2.0.0 — 27 dicembre 2026
- **Boost Gaming** aggiunto alla raccolta: timer 0,50 ms, piano Prestazioni
  elevate e pausa ai programmi scelti quando parte un gioco, con ripristino
  completo a fine gioco. Non chiude processi o servizi di Windows.
- **Gestore Processi Gaming e Boost Gaming**: riconoscimento universale dei
  giochi su qualsiasi PC e disco (librerie Steam/Epic lette dal computer,
  cartelle giochi multilingua, nomi conosciuti, giochi standalone o modificati
  a schermo intero con grafica 3D) e pulsante "Aggiungi gioco..." per
  aggiungere a mano qualsiasi eseguibile.
- Icone dedicate vicino all'orologio per entrambe le app.
