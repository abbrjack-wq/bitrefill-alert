# Alert prezzo Bitrefill

## Configurazione (circa 10 minuti)
1. **Notifiche sull'iPhone**: installa l'app *ntfy* dall'App Store, tocca "+" e iscriviti
   a un topic con un nome lungo e difficile da indovinare (es. `bitrefill-amazon-x7k2q9m4`).
2. **GitHub**: crea un account, poi un nuovo repository **pubblico** (le Actions sono gratis)
   e carica questi file mantenendo la struttura (`.github/workflows/check.yml` incluso).
3. Nel repository: *Settings > Secrets and variables > Actions*
   - scheda **Secrets** > New repository secret: `NTFY_TOPIC` = il nome del topic scelto
   - scheda **Variables** > New repository variable: `THRESHOLD` = `205` (soglia in euro)
   - (facoltativo, per la mail) secrets `SMTP_USER` (tuo Gmail), `SMTP_PASS`
     (password per le app di Google), `MAIL_TO`
4. *Settings > Actions > General > Workflow permissions* = **Read and write permissions**.
5. Scheda **Actions** > "Controlla prezzo Bitrefill" > *Run workflow*, spunta
   "Invia notifica di prova". Se arriva la notifica, e' tutto a posto.

## Note
- Gira ogni 15 minuti; GitHub puo' ritardare gli avvii di qualche minuto.
- Se il prezzo non viene trovato il job fallisce e GitHub ti manda una mail di errore;
  il log mostra l'inizio della pagina per capire cosa e' cambiato.
- Per cambiare soglia basta modificare la variabile `THRESHOLD`.
- Il topic ntfy e' pubblico: chi lo conosce puo' leggere le notifiche, quindi usa un nome lungo.
