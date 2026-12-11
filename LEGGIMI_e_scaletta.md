# Alan Turing: presentazione ZoomDown

Aprire **Alan_Turing_ZoomDown.md** in ZoomDown. Questo è l’unico sorgente da modificare.
La cartella assets contiene le immagini effettivamente usate. Il progetto non richiede
PDF, file TypeScript, archivi ZIP o programmi da compilare.

## Percorso della conferenza

La copertina presenta il titolo, Alberto Casagrande e Alberto Policriti, con il ritratto young.jpg.
Il primo zoom entra nella mappa con quattro sezioni. Le miniature sono i lucidi reali,
collocati nello spazio. Lo zoom entra nella sezione, poi nel lucido e, quando previsto,
nella mappa dell’approfondimento. Si può procedere con le frecce o selezionare una
miniatura. Il collegamento Mappa nei lucidi torna alla rispettiva vista d’insieme.

| Sezione | Percorso | Approfondimento finale |
| --- | --- | --- |
| I Prima della leggenda | Infanzia, Cambridge, Princeton e l’idea del 1936 | Macchine di Turing e limiti del calcolo |
| II La guerra | Enigma, Bletchley Park, Bombe, ACE e Manchester | Macchine pensanti e gioco dell’imitazione |
| III Idee che restano | Prestazione, comprensione, Searle e Davis | Morfogenesi e reazione-diffusione |
| IV Un finale tragico | Persecuzione, morte e memoria pubblica | Hodges, teatro, cinema e congedo |

I contenuti di Hodges e delle rappresentazioni artistiche sono conservati nella
sezione IV, nel racconto della memoria dopo la morte. La bibliografia precede il
congedo finale. La presentazione contiene 62 lucidi. Le soste sulle mappe di ritorno
si aggiungono ai lucidi nel contatore del lettore.

## Come modificare il Markdown

- Ogni lucido inizia con `::: slide {#identificatore ...}` e termina con `:::`.
- Testi ed elenchi si modificano direttamente. Le formule sono in LaTeX fra `$`.
- Le tabelle sono scritte con la normale sintassi Markdown.
- Le proprietà fra parentesi graffe controllano posizione, larghezza, font e colore.
- Le immagini sono riferimenti relativi: `![descrizione](assets/nome.png)`.
- I blocchi `::: notes` sono le note del relatore.
- Le righe `[[include: #identificatore ...]]` collocano i lucidi nelle mappe.
  `preview=true` mostra l’anteprima. `return_to_parent` controlla il ritorno alla mappa.
- Conservare gli identificatori se non si vuole cambiare la struttura dei collegamenti.

Salvare dopo una modifica: ZoomDown ricarica il sorgente. Print nell’app produce un PDF
aggiornato, se serve una copia da distribuire.

## Schemi e fonti

Gli approfondimenti riprendono il fondo crema, il blu scuro, il rosso e la tipografia
della presentazione Macchine, menti e forme. Il nastro, la testina, la tabella di
transizione, la macchina universale, H e D e il gioco dell’imitazione sono schemi
modificabili. Le equazioni di reazione-diffusione restano formule modificabili.

La formulazione del problema dell’arresto considera una coppia macchina–input (M, x).
La contraddizione usa D(D). Il verso del riporto binario è da destra a sinistra.

Le tre fotografie nella pagina sul mistero della forma e il fotogramma Gray–Scott
sono estratti dal PDF fornito. Le altre fotografie provengono dagli asset originali.
Il fotogramma della simulazione rimane statico. Crediti e fonti sono nel file
**CREDITI_E_FONTI.txt** e nelle didascalie dei lucidi.

## Indice dei lucidi

- Copertina: Alan Turing, Alberto Casagrande e Alberto Policriti (`s00`)
- Alan Turing: mappa delle quattro sezioni (`s01`)
  - I Prima della leggenda (`s02`)
    - Prima del mito: un percorso fino alla guerra (`s03`)
    - Un’infanzia di curiosità (`s04`)
    - Cambridge: la matematica come vocazione (`s05`)
    - Princeton: un maestro, due concezioni del calcolo (`s06`)
    - 1936: l’idea che precede la guerra (`s07`)
    - Che cosa si può calcolare? (`s18`)
      - Che cosa significa «calcolare»? (`s17`)
      - Il sogno di Hilbert (`s19`)
      - Nel 1936 il «computer» era una persona (`s20`)
      - La macchina di Turing (`s21`)
      - Un esempio: aggiungere 1 a un numero (`s22`)
      - La macchina in azione (`s23`)
      - La tesi di Church–Turing (`s24`)
      - La macchina universale (`s25`)
      - Il problema dell’arresto (`s26`)
      - La contraddizione diagonale (`s27`)
      - La risposta a Hilbert è «no» (`s28`)
      - Una questione filosofica: i limiti del calcolo (`s29`)
  - II La guerra (`s13`)
    - Enigma: la sfida dei messaggi cifrati (`s08`)
    - Bletchley Park, una comunità segreta (`s09`)
    - La Bombe: un aiuto decisivo (`s10`)
    - Non un eroe solitario (`s11`)
    - ACE: il progetto di un computer (`s30`)
    - Manchester e il futuro del software (`s31`)
    - Le macchine possono pensare? (`s33`)
      - «Possono pensare le macchine?» (`s32`)
      - 1948: le macchine possono imparare (`s34`)
      - Le macchine possono pensare? (`s35`)
      - Il gioco dell’imitazione (`s36`)
      - Turing risponde ai suoi critici (`s37`)
      - Una previsione per l’anno 2000 (`s38`)
      - Il gioco dell’imitazione alla prova (`s39`)
      - Non programmare un adulto, educare un bambino (`s40`)
      - Il test di Turing oggi (`s41`)
  - III Idee che restano (`s16`)
    - Un criterio funzionale, non una definizione di mente (`s42`)
    - Searle (1980): la stanza cinese (`s43`)
    - Martin Davis: chi sta davvero pensando? (`s44`)
    - Tre posizioni, una domanda aperta (`s45`)
    - Come nascono le forme? (`s47`)
      - 1952: la base chimica della morfogenesi (`s46`)
      - Il mistero della forma (`s48`)
      - Due sostanze che si inseguono (`s49`)
      - Uno sguardo alle equazioni (`s50`)
      - Il disegno emerge da solo (`s51`)
      - Dalla teoria alle prove (`s52`)
      - Dalla logica alla natura (`s53`)
      - Un pensiero aperto: dai simboli alle forme (`s54`)
  - IV Un finale tragico (`s55`)
    - La persecuzione e l’ingiustizia (`s56`)
    - La morte e le domande rimaste (`s57`)
    - Dopo il 1945: il silenzio e il racconto (`s12`)
    - Andrew Hodges: l’uomo dietro l’enigma (`s14`)
    - Una biografia, molti linguaggi (`s15`)
    - Un uomo riservato, tante immagini di Turing (`s58`)
    - Gli scritti di Turing e il contesto (`s60`)
    - Dopo Turing e per approfondire (`s61`)
    - 7 giugno 1954 (`s59`)

## Tipografia

Titoli in Baskerville Old Face; testi e didascalie in Aptos, scelti per riprodurre visivamente il PDF di riferimento (rasterizzato, senza nomi dei font originali). Il font dei titoli e le quattro varianti di Aptos sono inclusi nella cartella `fonts`, da conservare insieme al Markdown. L’HTML esportato incorpora anche i font.
