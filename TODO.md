# TODO GioOver2.5

## SofaScore: campionati aggiuntivi e copertura

- [ ] Estendere progressivamente l'acquisizione SofaScore oltre la Kolmonen.
- [ ] Individuare i campionati presenti su SofaScore ma non su Diretta e valutare quali valga la pena aggiungere al progetto, in base alla disponibilità e alla qualità dei dati.
- [ ] Creare e mantenere una mappa verificata tra identificativi SofaScore e LeagueId di GioOver25, comprese stagioni e gironi; aggiornare il registry solo per i campionati selezionati.
- [ ] Verificare per ogni campionato il recupero di calendari, risultati e dati storici necessari agli engine, la copertura temporale e il comportamento con stagioni senza partite future.
- [ ] Gestire nomi delle squadre, alias, duplicati e abbinamenti incerti senza attribuire partite a un campionato sbagliato.
- [ ] Integrare e testare GetMatches e GetResults con SofaScore come fonte aggiuntiva, segnalando dati incompleti o provider indisponibile.

**Stato della verifica:** la richiesta della stagione Kolmonen ha restituito partite storiche; la richiesta delle gare future ha restituito HTTP 404. Il calendario generale provato ha restituito HTTP 403. Non è ancora dimostrato che le altre leghe o le gare future siano recuperabili automaticamente.
